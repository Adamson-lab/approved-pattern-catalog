# Approved pattern secure-object-storage v2.3.0 (GCP implementation)
variable "name"                { type = string }
variable "location"            { type = string }
variable "data_classification" { type = string }
variable "kms_key_id"          { type = string }
variable "log_bucket"          { type = string }
variable "retention_days"      {
  type = number
  default = 365
  validation {
    condition     = var.retention_days >= 90 && var.retention_days <= 3650
    error_message = "retention_days must be 90-3650"
  }
}
resource "google_storage_bucket" "this" {
  name                        = var.name
  location                    = var.location
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  versioning { enabled = true }
  encryption { default_kms_key_name = var.kms_key_id }
  logging    { log_bucket = var.log_bucket }
  lifecycle_rule {
    condition { days_since_noncurrent_time = var.retention_days }
    action    { type = "Delete" }
  }
  labels = { data-classification = var.data_classification, catalog-product = "secure-object-storage", catalog-version = "2-3-0" }
}
output "bucket_url" { value = google_storage_bucket.this.url }
