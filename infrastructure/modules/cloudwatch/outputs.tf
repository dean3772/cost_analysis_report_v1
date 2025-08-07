output "cloudwatch_rule_arn" {
  description = "ARN of the CloudWatch Events rule"
  value       = aws_cloudwatch_event_rule.lambda_schedule.arn
}

output "cloudwatch_rule_name" {
  description = "Name of the CloudWatch Events rule"
  value       = aws_cloudwatch_event_rule.lambda_schedule.name
}
