terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" { region = var.aws_region }

resource "aws_s3_bucket" "data_lake" {
  bucket = "${var.project_name}-${data.aws_caller_identity.current.account_id}"
  force_destroy = true
}

data "aws_caller_identity" "current" {}

resource "aws_cloudwatch_log_group" "pipeline" {
  name              = "/autolakeops/${var.project_name}"
  retention_in_days = 14
}

resource "aws_s3_bucket_notification" "events" {
  bucket = aws_s3_bucket.data_lake.id
  eventbridge = true
}
