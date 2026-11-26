# Conftest/OPA policy run against `terraform show -json` and CloudFormation-to-JSON in CI.
# Catches anyone who tries to ship IaC that bypasses or weakens the approved patterns.
package catalog

import rego.v1

# ---- Terraform plan checks
deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_s3_bucket_public_access_block"
	rc.change.after.block_public_acls == false
	msg := sprintf("%s: public ACLs must stay blocked", [rc.address])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_db_instance"
	rc.change.after.publicly_accessible == true
	msg := sprintf("%s: databases must not be publicly accessible", [rc.address])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_db_instance"
	not rc.change.after.storage_encrypted
	msg := sprintf("%s: storage must be encrypted", [rc.address])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "google_storage_bucket"
	rc.change.after.public_access_prevention != "enforced"
	msg := sprintf("%s: GCS public_access_prevention must be 'enforced'", [rc.address])
}

# ---- Required tags on anything taggable
required_tags := {"cost-center", "data-classification", "owner-email", "app-id"}

deny contains msg if {
	some rc in input.resource_changes
	rc.change.after.tags
	missing := required_tags - object.keys(rc.change.after.tags)
	count(missing) > 0
	msg := sprintf("%s: missing tags %v", [rc.address, missing])
}
