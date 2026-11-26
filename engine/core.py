"""Catalog engine: load manifest, lint it, evaluate provisioning requests against
guardrails, and write a tamper-evident (hash-chained) evidence ledger for auditors.
Stdlib + PyYAML only, so it runs on a locked-down jump host."""
from __future__ import annotations
import hashlib, json, os, re, time
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "catalog" / "catalog.yaml"
LEDGER_PATH = Path(os.environ.get("CATALOG_LEDGER", ROOT / "evidence" / "ledger.jsonl"))


def load(path: Path = CATALOG_PATH) -> dict:
    return yaml.safe_load(Path(path).read_text())


# ---------------------------------------------------------------- lint (CI gate)
def lint(cat: dict, root: Path = ROOT) -> list[str]:
    errs: list[str] = []
    seen = set()
    for p in cat["products"]:
        pid = p["id"]
        if pid in seen:
            errs.append(f"{pid}: duplicate id")
        seen.add(pid)
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(p["version"])):
            errs.append(f"{pid}: version must be semver")
        if p["lifecycle"] not in ("draft", "GA", "deprecated", "retired"):
            errs.append(f"{pid}: bad lifecycle")
        if p["lifecycle"] == "GA" and not p.get("controls"):
            errs.append(f"{pid}: GA product must map to at least one control")
        if p["lifecycle"] == "GA" and not p.get("owner"):
            errs.append(f"{pid}: GA product needs an owner")
        for cloud, c in (p.get("clouds") or {}).items():
            if not (root / c["artifact"]).exists():
                errs.append(f"{pid}/{cloud}: artifact missing: {c['artifact']}")
        # every product exposing public_access must forbid it by default
        pa = p["parameters"].get("public_access")
        if pa and pa.get("default", False) is not False:
            errs.append(f"{pid}: public_access default must be false")
    return errs


# ---------------------------------------------------------------- request evaluation
def _check_param(name: str, spec: dict, val, errs: list[str]):
    t = spec["type"]
    if t == "string":
        if not isinstance(val, str):
            errs.append(f"{name}: must be string"); return
        if "pattern" in spec and not re.fullmatch(spec["pattern"], val):
            errs.append(f"{name}: '{val}' violates naming standard {spec['pattern']}")
    elif t == "bool":
        if not isinstance(val, bool): errs.append(f"{name}: must be true/false")
    elif t == "int":
        if not isinstance(val, int) or isinstance(val, bool):
            errs.append(f"{name}: must be integer"); return
        if "min" in spec and val < spec["min"]: errs.append(f"{name}: {val} below minimum {spec['min']}")
        if "max" in spec and val > spec["max"]: errs.append(f"{name}: {val} above maximum {spec['max']}")
    elif t == "enum":
        if val not in spec["values"]: errs.append(f"{name}: '{val}' not in {spec['values']}")


def evaluate(cat: dict, req: dict) -> dict:
    """Return {decision: ALLOW|DENY|NEEDS_APPROVAL, violations:[...], resolved:{...}, controls:[...]}"""
    g = cat["guardrails"]
    errs: list[str] = []
    approvals: list[str] = []
    prod = next((p for p in cat["products"] if p["id"] == req.get("product")), None)
    if not prod:
        return _result("DENY", ["product: not in the approved catalog"], {}, [])
    if prod["lifecycle"] in ("retired", "draft"):
        errs.append(f"product: lifecycle is '{prod['lifecycle']}' and cannot be provisioned")
    if prod["lifecycle"] == "deprecated":
        approvals.append("product is deprecated: needs architecture board exception")

    cloud = req.get("cloud")
    if prod["clouds"] and cloud not in prod["clouds"]:
        errs.append(f"cloud: '{cloud}' has no approved implementation (available: {list(prod['clouds'])})")

    # resolve parameters with defaults
    params = {}
    for name, spec in prod["parameters"].items():
        if name in req.get("parameters", {}):
            params[name] = req["parameters"][name]
        elif "default" in spec:
            params[name] = spec["default"]
        elif spec.get("required"):
            errs.append(f"{name}: required")
    for name in req.get("parameters", {}):
        if name not in prod["parameters"]:
            errs.append(f"{name}: unknown parameter (catalog products are closed schemas)")
    for name, val in params.items():
        _check_param(name, prod["parameters"][name], val, errs)

    # global guardrails
    if "region" in prod["parameters"] and cloud in g["allowed_regions"] \
            and params.get("region") not in g["allowed_regions"][cloud]:
        errs.append(f"region: '{params.get('region')}' not approved for {cloud} {g['allowed_regions'][cloud]}")
    for field, bad in g["forbidden_values"].items():
        if field in params and params[field] in bad:
            errs.append(f"{field}: value '{params[field]}' is forbidden by enterprise policy")
    tags = req.get("tags", {})
    missing = [t for t in g["required_tags"] if not tags.get(t)]
    if missing:
        errs.append(f"tags: missing required {missing}")
    if tags.get("data-classification") and params.get("data_classification") \
            and tags["data-classification"] != params["data_classification"]:
        errs.append("tags: data-classification tag must equal data_classification parameter")
    if params.get("data_classification") in ("confidential", "restricted") \
            and params.get("encryption") not in ("customer-managed-kms", None):
        errs.append("encryption: confidential/restricted data requires customer-managed-kms")
    if prod["est_monthly_cost_usd"] > g["max_monthly_cost_usd_without_approval"]:
        approvals.append("cost exceeds delegated authority: FinOps approval required")
    if params.get("data_classification") == "restricted":
        approvals.append("restricted data: CISO delegate approval required")

    if errs: prod = {**prod, "controls": []}   # a denied request evidences no control
    decision = "DENY" if errs else ("NEEDS_APPROVAL" if approvals else "ALLOW")
    return _result(decision, errs + approvals, params, prod.get("controls", []),
                   product_version=prod["version"])


def _result(decision, violations, resolved, controls, product_version=None):
    return {"decision": decision, "violations": violations, "resolved": resolved,
            "controls": controls, "product_version": product_version}


# ---------------------------------------------------------------- evidence ledger
def _hash(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True)).encode()).hexdigest()


def record(req: dict, result: dict, ledger: Path = LEDGER_PATH) -> dict:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    prev = "0" * 64
    if ledger.exists() and ledger.stat().st_size:
        prev = json.loads(ledger.read_text().strip().splitlines()[-1])["hash"]
    body = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "requester": req.get("requester", "unknown"), "product": req.get("product"),
            "cloud": req.get("cloud"), "decision": result["decision"],
            "violations": result["violations"], "controls": result["controls"],
            "product_version": result["product_version"]}
    entry = {**body, "prev": prev, "hash": _hash(prev, body)}
    with ledger.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def verify_ledger(ledger: Path = LEDGER_PATH) -> tuple[bool, str]:
    if not ledger.exists():
        return True, "ledger empty"
    prev = "0" * 64
    for i, line in enumerate(ledger.read_text().strip().splitlines(), 1):
        e = json.loads(line)
        body = {k: v for k, v in e.items() if k not in ("prev", "hash")}
        if e["prev"] != prev or e["hash"] != _hash(prev, body):
            return False, f"TAMPERING DETECTED at entry {i}"
        prev = e["hash"]
    return True, f"{i} entries verified, chain intact"


def audit_report(ledger: Path = LEDGER_PATH) -> dict:
    """Auditor view: counts by decision, by control exercised, denial reasons."""
    out = {"total": 0, "by_decision": {}, "controls_exercised": {}, "top_denials": {}}
    if not ledger.exists():
        return out
    for line in ledger.read_text().strip().splitlines():
        e = json.loads(line)
        out["total"] += 1
        out["by_decision"][e["decision"]] = out["by_decision"].get(e["decision"], 0) + 1
        if e["decision"] == "ALLOW":
            for c in e["controls"]:
                out["controls_exercised"][c] = out["controls_exercised"].get(c, 0) + 1
        if e["decision"] == "DENY":
            for v in e["violations"]:
                k = v.split(":")[0]
                out["top_denials"][k] = out["top_denials"].get(k, 0) + 1
    return out
