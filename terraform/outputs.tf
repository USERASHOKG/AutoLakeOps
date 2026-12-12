output "data_lake_bucket" { value = aws_s3_bucket.data_lake.bucket }
output "cloudwatch_log_group" { value = aws_cloudwatch_log_group.pipeline.name }
