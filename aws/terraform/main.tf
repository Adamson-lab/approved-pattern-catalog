# Publishes the catalog to AWS Service Catalog and shares it org-wide.
# Run from the CENTRAL "shared-services" account. Product teams only ever hold
# servicecatalog:ProvisionProduct, never the underlying s3:*/rds:* permissions.
terraform {
  required_providers { aws = { source = "hashicorp/aws", version = "~> 5.60" } }
}
provider "aws" { region = var.region }

variable "region" { default = "us-east-1" }
variable "org_id" { description = "AWS Organizations ID, e.g. o-abc123" }
variable "template_bucket" { description = "Versioned bucket holding product templates" }
variable "launch_role_name" { default = "SCLaunchRole" }

locals {
  products = {
    secure-object-storage = { file = "secure-s3.yaml", version = "v2.3.0", desc = "Private, CMK-encrypted object storage" }
    private-postgres      = { file = "private-rds-postgres.yaml", version = "v1.8.1", desc = "Multi-AZ private PostgreSQL" }
  }
}

resource "aws_s3_object" "tpl" {
  for_each = local.products
  bucket   = var.template_bucket
  key      = "${each.key}/${each.value.version}/${each.value.file}"
  source   = "${path.module}/../products/${each.value.file}"
  etag     = filemd5("${path.module}/../products/${each.value.file}")
}

resource "aws_servicecatalog_portfolio" "approved" {
  name          = "Enterprise-Approved-Patterns"
  description   = "Only patterns that passed Security, Risk and Architecture review"
  provider_name = "Platform Engineering"
}

resource "aws_servicecatalog_product" "p" {
  for_each    = local.products
  name        = each.key
  owner       = "Platform Engineering"
  type        = "CLOUD_FORMATION_TEMPLATE"
  description = each.value.desc
  provisioning_artifact_parameters {
    name         = each.value.version
    type         = "CLOUD_FORMATION_TEMPLATE"
    template_url = "https://${var.template_bucket}.s3.amazonaws.com/${each.key}/${each.value.version}/${each.value.file}"
  }
  depends_on = [aws_s3_object.tpl]
}

resource "aws_servicecatalog_product_portfolio_association" "a" {
  for_each     = local.products
  portfolio_id = aws_servicecatalog_portfolio.approved.id
  product_id   = aws_servicecatalog_product.p[each.key].id
}

# TagOptions: the portfolio ENFORCES the tag taxonomy FinOps and Risk rely on
resource "aws_servicecatalog_tag_option" "classification" {
  for_each = toset(["public", "internal", "confidential", "restricted"])
  key      = "data-classification"
  value    = each.key
}
resource "aws_servicecatalog_tag_option_resource_association" "cls" {
  for_each      = aws_servicecatalog_tag_option.classification
  resource_id   = aws_servicecatalog_portfolio.approved.id
  tag_option_id = each.value.id
}

# LAUNCH CONSTRAINT: the privilege-separation heart of the pattern
resource "aws_servicecatalog_constraint" "launch" {
  for_each     = local.products
  portfolio_id = aws_servicecatalog_portfolio.approved.id
  product_id   = aws_servicecatalog_product.p[each.key].id
  type         = "LAUNCH"
  parameters   = jsonencode({ RoleArn = "arn:aws:iam::${data.aws_caller_identity.me.account_id}:role/${var.launch_role_name}" })
  depends_on   = [aws_servicecatalog_product_portfolio_association.a]
}
data "aws_caller_identity" "me" {}

# Share to the entire AWS Organization
resource "aws_servicecatalog_organizations_access" "enable" { enabled = true }
resource "aws_servicecatalog_portfolio_share" "org" {
  portfolio_id      = aws_servicecatalog_portfolio.approved.id
  type              = "ORGANIZATION"
  principal_id      = "arn:aws:organizations::${data.aws_caller_identity.me.account_id}:organization/${var.org_id}"
  share_tag_options = true
  depends_on        = [aws_servicecatalog_organizations_access.enable]
}

# SCP applied to workload OUs: block direct creation of what the catalog covers.
resource "aws_organizations_policy" "catalog_only" {
  name = "deny-direct-create-use-catalog"
  type = "SERVICE_CONTROL_POLICY"
  content = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyDirectCreateUnlessViaCatalog", Effect = "Deny"
      Action    = ["s3:CreateBucket", "rds:CreateDBInstance", "rds:CreateDBCluster"]
      Resource  = "*"
      Condition = { StringNotLike = { "aws:PrincipalArn" = ["arn:aws:iam::*:role/${var.launch_role_name}", "arn:aws:iam::*:role/BreakGlass*"] } }
    }]
  })
}
