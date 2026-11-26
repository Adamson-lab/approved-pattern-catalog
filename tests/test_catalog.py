import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import core

CAT = core.load()
TAGS = {"cost-center": "CC-1", "data-classification": "internal", "owner-email": "a@b.com", "app-id": "A1"}
def req(**kw):
    base = {"product": "secure-object-storage", "cloud": "aws", "tags": TAGS,
            "parameters": {"name": "my-bucket", "region": "us-east-1", "data_classification": "internal"}}
    base.update(kw); return base

def test_lint_clean(): assert core.lint(CAT) == []
def test_happy_path(): assert core.evaluate(CAT, req())["decision"] == "ALLOW"
def test_public_denied():
    r = req(); r["parameters"]["public_access"] = True
    assert core.evaluate(CAT, r)["decision"] == "DENY"
def test_bad_region_denied():
    r = req(); r["parameters"]["region"] = "ap-southeast-1"
    assert core.evaluate(CAT, r)["decision"] == "DENY"
def test_missing_tags_denied(): assert core.evaluate(CAT, req(tags={}))["decision"] == "DENY"
def test_unknown_param_denied():
    r = req(); r["parameters"]["backdoor"] = 1
    assert core.evaluate(CAT, r)["decision"] == "DENY"
def test_retired_denied(): assert core.evaluate(CAT, {"product": "legacy-open-bucket", "cloud": "aws", "tags": TAGS, "parameters": {"name": "x"}})["decision"] == "DENY"
def test_restricted_needs_approval():
    r = req(tags={**TAGS, "data-classification": "restricted"}); r["parameters"]["data_classification"] = "restricted"
    assert core.evaluate(CAT, r)["decision"] == "NEEDS_APPROVAL"
def test_confidential_requires_cmk():
    r = req(tags={**TAGS, "data-classification": "confidential"}); r["parameters"].update(data_classification="confidential", encryption="aws-managed-only")
    assert core.evaluate(CAT, r)["decision"] == "DENY"
def test_denied_evidences_no_controls():
    assert core.evaluate(CAT, req(tags={}))["controls"] == []

def test_ledger_chain_and_tamper(tmp_path):
    led = tmp_path / "l.jsonl"
    for i in range(3): core.record(req(requester=f"u{i}"), core.evaluate(CAT, req()), led)
    assert core.verify_ledger(led)[0]
    lines = led.read_text().splitlines(); e = json.loads(lines[1]); e["decision"] = "ALLOW-FORGED"
    lines[1] = json.dumps(e); led.write_text("\n".join(lines) + "\n")
    ok, msg = core.verify_ledger(led); assert not ok and "entry 2" in msg
