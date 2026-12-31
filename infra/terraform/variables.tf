variable "aws_region" {
  type        = string
  description = "AWS region for every resource."
  default     = "ap-south-1"
}

variable "ubuntu_ami_id" {
  type        = string
  description = "Pinned Ubuntu 24.04 LTS amd64 AMI id in ap-south-1."
}

variable "alert_email" {
  type        = string
  description = "SNS email endpoint for w2a-alerts. Supplied outside Git."
  sensitive   = true
}
