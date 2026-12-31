output "instance_id" {
  value = aws_instance.server.id
}

output "elastic_ip" {
  value = aws_eip.server.public_ip
}

output "ecr_repository_url" {
  value = aws_ecr_repository.api.repository_url
}

output "deploy_role_arn" {
  value = aws_iam_role.deploy.arn
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.api.name
}

output "sns_topic_arn" {
  value = aws_sns_topic.alerts.arn
}
