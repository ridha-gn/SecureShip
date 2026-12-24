output "artifacts_bucket_name" {
  description = "Name of the encrypted, private artifacts bucket."
  value       = aws_s3_bucket.artifacts.id
}

output "artifacts_bucket_arn" {
  description = "ARN of the artifacts bucket."
  value       = aws_s3_bucket.artifacts.arn
}

output "kms_key_arn" {
  description = "ARN of the key that encrypts the artifacts bucket."
  value       = aws_kms_key.artifacts.arn
}
