# Approved-Pattern Service Catalog

**Make the secure way the only easy way.** A working reference implementation of an enterprise approved-pattern catalog for regulated organizations (banks, federal agencies, parastatals, Fortune 100): AWS Service Catalog, Azure Template Specs and GCP Service Catalog behind one governed manifest, with a policy engine, request-desk portal, CI gates, cloud-native enforcement backstops and a tamper-evident audit ledger.

```mermaid
flowchart LR
  T[Team requests pattern] --> P{Policy engine}
  P -->|ALLOW| D[Compliant infra in minutes]
  P -->|NEEDS_APPROVAL| H[Delegated approver] --> D
  P -->|DENY| X[Instant reason]
  D & H & X --> L[(Hash-chained ledger)] --> A[Auditor]
```
More diagrams: [`docs/architecture.md`](docs/architecture.md) | Executive brief: [`docs/executive-brief.md`](docs/executive-brief.md)

## Run it in 60 seconds (no cloud account needed)
```bash
pip install pyyaml
python -m engine.cli lint        # validate manifest + artifacts + control mapping
python -m engine.cli demo        # 6 realistic requests: allow, deny, needs-approval
python portal/server.py          # open http://localhost:8080 : live policy decisions
python -m engine.cli verify      # prove the ledger is intact
python -m engine.cli report      # auditor summary
pip install pytest && pytest     # 11 tests incl. ledger tamper detection
```
**Tamper demo:** edit any field in `evidence/ledger.jsonl`, run `verify`, and it reports the exact entry that was altered.

## Deploy to real clouds
| Cloud | Command | What it creates |
|---|---|---|
| AWS | `cd aws/terraform && terraform apply -var org_id=o-xxx -var template_bucket=...` | Portfolio, products, TagOptions, **launch constraint**, org-wide share, **SCP denying direct create** |
| Azure | `azure/publish.sh 2.3.0` + deploy `azure/policy/deny-direct-storage.bicep` | Versioned Template Spec + policy denying non-catalog storage |
| GCP | publish `gcp/modules/secure-bucket` as a Service Catalog Terraform solution; apply `gcp/org-policy` | Secure bucket solution + org policies |

## Layout
```
catalog/catalog.yaml     single source of truth (products, params, controls, owners)
engine/                  evaluate(), lint(), hash-chained ledger, CLI, demo
portal/                  request desk UI + API (stdlib server)
aws/ azure/ gcp/         real IaC per cloud
policy/rego/             OPA/Conftest rules + tests for CI
.github/workflows/       lint, test, OPA, cfn-lint, terraform validate, Trivy, gated publish (OIDC)
docs/                    6 Mermaid diagrams, exec brief, control map, 90-day plan, ADR
```

## Honest status
Verified here: engine, lint, portal API, demo, 11 tests. IaC and Rego are written to current provider syntax and wired into CI (`cfn-lint`, `terraform validate`, `opa test`) but were not applied to live accounts from this environment; run CI before first deploy. Control mappings are illustrative and need your assessor's review. The ledger is file-based; production should replicate hashes to immutable storage.
