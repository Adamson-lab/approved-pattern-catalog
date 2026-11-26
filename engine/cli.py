"""python -m engine.cli lint | request <file.json> | verify | report | publish-plan <cloud> | demo"""
import json, sys
from pathlib import Path
from . import core

def main(argv):
    cat = core.load()
    cmd = argv[1] if len(argv) > 1 else "help"
    if cmd == "lint":
        errs = core.lint(cat)
        print("\n".join(errs) if errs else "catalog OK")
        return 1 if errs else 0
    if cmd == "request":
        req = json.loads(Path(argv[2]).read_text())
        res = core.evaluate(cat, req); core.record(req, res)
        print(json.dumps(res, indent=2)); return 0 if res["decision"] == "ALLOW" else 2
    if cmd == "verify":
        ok, msg = core.verify_ledger(); print(msg); return 0 if ok else 1
    if cmd == "report":
        print(json.dumps(core.audit_report(), indent=2)); return 0
    if cmd == "publish-plan":
        cloud = argv[2]
        for p in cat["products"]:
            c = p["clouds"].get(cloud)
            if c and p["lifecycle"] == "GA":
                print(f"[{cloud}] publish {p['id']} v{p['version']}  <- {c['artifact']}  via {c['service']}")
        return 0
    if cmd == "demo":
        from .demo import run; return run()
    print(__doc__); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
