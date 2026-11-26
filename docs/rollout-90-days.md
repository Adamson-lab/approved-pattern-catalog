# 90-day rollout

```mermaid
gantt
  title Rollout
  dateFormat  YYYY-MM-DD
  section Foundation
  Name owners, pick top 5 patterns      :a1, 2026-01-05, 14d
  Publish 2 patterns + portfolio share  :a2, after a1, 21d
  section Enforce
  SCP / Azure Policy in AUDIT mode      :b1, after a2, 21d
  Measure bypass, fix missing patterns  :b2, after b1, 14d
  SCP / Policy to DENY (pilot OUs)      :b3, after b2, 14d
  section Scale
  Add Azure + GCP implementations       :c1, after a2, 35d
  Quarterly exec scorecard              :c2, after b3, 7d
```
