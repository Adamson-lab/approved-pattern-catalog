# Architecture (all diagrams render natively on GitHub)

## 1. The core idea: remove the choice, keep the speed

```mermaid
flowchart LR
  subgraph BEFORE["Before: review-based governance"]
    A1[Team designs own infra] --> A2[Security ticket, 3-6 week queue] --> A3[Manual review] --> A4[Deploy] --> A5[Audit finds drift 11 months later]
  end
  subgraph AFTER["After: pattern-based governance"]
    B1[Team picks approved pattern] --> B2{Policy engine\nin seconds} -->|ALLOW| B3[Deploy in minutes]
    B2 -->|NEEDS_APPROVAL| B4[Delegated approver] --> B3
    B2 -->|DENY| B5[Instant reason + fix]
    B3 --> B6[(Hash-chained evidence ledger)]
  end
```

## 2. System architecture

```mermaid
flowchart TB
  M[(catalog/catalog.yaml\nSingle source of truth)]
  M -->|lint + tests| CI[GitHub Actions CI\nlint, pytest, OPA, cfn-lint, terraform validate, Trivy]
  CI -->|change-board gate\nOIDC, no stored keys| PUB[Publish]
  PUB --> AWS[AWS Service Catalog\nportfolio + launch constraint + org share]
  PUB --> AZ[Azure Template Specs\nversioned Bicep]
  PUB --> GCP[GCP Service Catalog\nTerraform solution]
  M --> ENG[Engine: evaluate request]
  ENG --> PORTAL[Request Desk portal]
  ENG --> LED[(Evidence ledger\nSHA-256 chain)]
  LED --> AUD[Auditor report\ncontrols exercised, denials]
  SCP[SCP / Azure Policy / GCP Org Policy\nDeny direct creation] -.backstop.-> AWS & AZ & GCP
```

## 3. Privilege separation (why this beats IAM-by-ticket)

```mermaid
sequenceDiagram
  participant Dev as Product team
  participant SC as Service Catalog
  participant LR as Launch role (catalog-only)
  participant CFN as CloudFormation
  participant S3 as S3/RDS/KMS
  Dev->>SC: ProvisionProduct(secure-object-storage v2.3.0)
  Note over Dev: Has NO s3:CreateBucket permission
  SC->>LR: AssumeRole
  LR->>CFN: Create stack from approved template
  CFN->>S3: Create encrypted, private, logged bucket
  S3-->>Dev: Output: bucket ARN
  Dev-xS3: Direct s3:CreateBucket blocked by SCP
```

## 4. Pattern lifecycle

```mermaid
stateDiagram-v2
  [*] --> draft: proposed by platform team
  draft --> GA: Security, Risk and Architecture sign-off, controls mapped, owner named
  GA --> GA: minor or patch release, new immutable version
  GA --> deprecated: superseded, 90-day migration window
  deprecated --> retired: provisioning denied but logged
  retired --> [*]
```

## 5. Decision flow inside the engine

```mermaid
flowchart TD
  R[Request] --> P{In approved catalog?}
  P -- no --> D1[DENY]
  P -- yes --> L{Lifecycle GA?}
  L -- retired/draft --> D1
  L -- yes --> S{Parameters match closed schema?}
  S -- no --> D1
  S -- yes --> G{Global guardrails\nregion, tags, public, encryption}
  G -- fail --> D1
  G -- pass --> A{Cost or classification\nover delegated authority?}
  A -- yes --> N[NEEDS_APPROVAL]
  A -- no --> OK[ALLOW]
  D1 --> LG[(Ledger)]
  N --> LG
  OK --> LG
```

## 6. Evidence ledger tamper detection

```mermaid
flowchart LR
  E1["Entry 1\nprev=000...\nhash=H1"] --> E2["Entry 2\nprev=H1\nhash=H2"] --> E3["Entry 3\nprev=H2\nhash=H3"]
  E2 -.edit one field.-> X["hash mismatch at entry 2\nverify exits non-zero"]
```
Production hardening: ship each new hash to an immutable store (S3 Object Lock in compliance mode, Azure immutable blob) so even a root user on the portal host cannot rewrite history.
