# Control mapping (illustrative: validate with your own assessors)

| Control | Pattern feature | Where |
|---|---|---|
| NIST 800-53 SC-28, FedRAMP SC-28, PCI 3.5 (encryption at rest) | CMK, rotation on | `aws/products/secure-s3.yaml` Key, BucketEncryption |
| NIST AC-3 (access enforcement) | Public access block, TLS-only policy, BucketOwnerEnforced | same |
| NIST AU-2 (audit events) | Access logging to central bucket; Postgres log exports | same / `private-rds-postgres.yaml` |
| NIST SC-7 (boundary protection) | DB private subnets, ingress from app SG only | `private-rds-postgres.yaml` |
| NIST CP-9 (backup) | Multi-AZ, BackupRetentionPeriod 7-35 days, Snapshot on delete | same |
| SOX ITGC change mgmt | Immutable versions, CI gate, change-board environment approval | `.github/workflows/ci.yml` |
| SOX ITGC access | Launch constraint: users never hold resource-creation rights | `aws/terraform/main.tf` |
