# GCP implementation
GCP has no single "Service Catalog" twin of AWS's. The supported equivalents are:
* **Service Catalog (Terraform solutions)** - admins publish a Terraform config from a Git/GCS source; users deploy via Infrastructure Manager. This repo's `modules/secure-bucket` is that solution.
* **Organization Policy** - `org-policy/` makes non-compliant states unrepresentable even if someone bypasses the catalog.
* Publish: `gcloud service-catalog` / Console > Service Catalog > Admin > add solution > point at this module tag `secure-bucket-v2.3.0`.
