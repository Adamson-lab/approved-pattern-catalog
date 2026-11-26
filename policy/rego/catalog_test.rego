package catalog_test

import data.catalog
import rego.v1

test_public_db_denied if {
	r := catalog.deny with input as {"resource_changes": [{"address": "aws_db_instance.x", "type": "aws_db_instance",
		"change": {"after": {"publicly_accessible": true, "storage_encrypted": true}}}]}
	count(r) == 1
}

test_clean_gcs_allowed if {
	r := catalog.deny with input as {"resource_changes": [{"address": "g.b", "type": "google_storage_bucket",
		"change": {"after": {"public_access_prevention": "enforced"}}}]}
	count(r) == 0
}
