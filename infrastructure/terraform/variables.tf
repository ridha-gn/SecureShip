variable "project" {
  description = "Project name, used as a prefix for resource names."
  type        = string
  default     = "secureship"
}

variable "environment" {
  description = "Deployment environment."
  type        = string
  default     = "demo"

  validation {
    condition     = contains(["demo", "staging", "production"], var.environment)
    error_message = "environment must be demo, staging or production."
  }
}

variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "eu-west-1"
}

variable "noncurrent_version_retention_days" {
  description = "Days to keep old object versions before they are deleted."
  type        = number
  default     = 90
}

variable "log_retention_days" {
  description = "Days to keep S3 access logs."
  type        = number
  default     = 365
}

variable "partner_account_ids" {
  description = "AWS account IDs of partners allowed to read artifacts. Access is granted to these accounts only; the bucket is never public."
  type        = list(string)
  default     = []

  validation {
    condition     = alltrue([for id in var.partner_account_ids : can(regex("^[0-9]{12}$", id))])
    error_message = "Each partner account ID must be exactly 12 digits."
  }
}
