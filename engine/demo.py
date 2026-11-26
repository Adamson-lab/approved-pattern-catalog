"""Scripted scenario an executive can watch in 60 seconds: good, bad, ugly requests."""
from . import core

TAGS = {"cost-center": "CC-4411", "data-classification": "confidential",
        "owner-email": "jane.doe@example.com", "app-id": "APP-0192"}
SCENARIOS = [
 ("1. Compliant bucket in approved region",
  {"requester": "jane.doe", "product": "secure-object-storage", "cloud": "aws", "tags": TAGS,
   "parameters": {"name": "claims-archive-01", "region": "us-east-1", "data_classification": "confidential"}}),
 ("2. Engineer tries to make data public",
  {"requester": "bob.dev", "product": "secure-object-storage", "cloud": "aws", "tags": TAGS,
   "parameters": {"name": "quick-share", "region": "us-east-1", "data_classification": "confidential", "public_access": True}}),
 ("3. Unapproved region + missing tags",
  {"requester": "bob.dev", "product": "secure-object-storage", "cloud": "aws", "tags": {},
   "parameters": {"name": "overseas-data", "region": "ap-southeast-1", "data_classification": "internal"}}),
 ("4. Restricted database (needs CISO delegate)",
  {"requester": "amy.arch", "product": "private-postgres", "cloud": "aws",
   "tags": {**TAGS, "data-classification": "restricted"},
   "parameters": {"name": "payments-core", "region": "us-east-1", "data_classification": "restricted", "instance_class": "db.r6g.2xlarge"}}),
 ("5. Request for retired legacy pattern",
  {"requester": "old.team", "product": "legacy-open-bucket", "cloud": "aws", "tags": TAGS, "parameters": {"name": "x"}}),
 ("6. Postgres on Azure (no approved pattern yet)",
  {"requester": "amy.arch", "product": "private-postgres", "cloud": "azure", "tags": {**TAGS, "data-classification": "internal"},
   "parameters": {"name": "azdb", "region": "eastus", "data_classification": "internal"}}),
]

def run():
    cat = core.load()
    for title, req in SCENARIOS:
        res = core.evaluate(cat, req); e = core.record(req, res)
        icon = {"ALLOW": "[ALLOW]         ", "DENY": "[DENY]          ", "NEEDS_APPROVAL": "[NEEDS APPROVAL]"}[res["decision"]]
        print(f"\n{title}\n  {icon} controls evidenced: {len(res['controls'])}  ledger#{e['hash'][:10]}")
        for v in res["violations"]:
            print(f"     - {v}")
    ok, msg = core.verify_ledger(); print(f"\nLedger integrity: {msg}")
    r = core.audit_report(); print(f"Auditor summary: {r['by_decision']}  top denial causes: {r['top_denials']}")
    return 0
