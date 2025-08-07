# AWS Cost Analytics - Terraform Variables
# Customize these values for your environment

project_name = "aws-cost-analytics"
environment  = "prod"
aws_region   = "eu-west-1"

# Lambda Configuration
lambda_timeout     = 900
lambda_memory_size = 1024

# Scheduling - Run weekly on Mondays at 9 AM UTC
schedule_expression = "cron(0 9 ? * MON *)"

# Lambda Environment Variables
environment_variables = {
  COST_THRESHOLD    = "500"
  SENDER_EMAIL      = "reports@example.com"
  RECIPIENT_EMAILS  = "finance@example.com,operations@example.com"
  MONTHS_TO_ANALYZE = "3"
}
