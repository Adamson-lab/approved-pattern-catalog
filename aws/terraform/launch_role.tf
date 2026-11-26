# Deployed into EVERY workload account (via StackSet). Scoped permissions that only Service Catalog can assume.
resource "aws_iam_role" "launch" {
  name = var.launch_role_name
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "servicecatalog.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}
resource "aws_iam_role_policy" "launch" {
  role = aws_iam_role.launch.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow",
      Action = ["s3:*", "kms:*", "rds:*", "ec2:Describe*", "ec2:CreateSecurityGroup", "ec2:AuthorizeSecurityGroupIngress", "ec2:DeleteSecurityGroup",
                "cloudformation:*", "servicecatalog:*", "secretsmanager:*", "logs:*", "iam:PassRole"],
      Resource = "*" }]
  })
}
