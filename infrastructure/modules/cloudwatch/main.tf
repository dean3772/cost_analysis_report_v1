# CloudWatch Events Rule (EventBridge Rule)
# This resource creates a scheduled trigger that runs the Lambda function at specified intervals
# CloudWatch Events is now part of Amazon EventBridge but the resource name remains the same
resource "aws_cloudwatch_event_rule" "lambda_schedule" {
  # Rule name must be unique within the AWS account and region
  # Using project name prefix prevents conflicts with other scheduled events
  name = "${var.project_name}-schedule"
  
  # Human-readable description explaining what this rule does
  # This appears in the AWS console and helps with resource identification
  description = "Trigger Lambda function for AWS cost analytics"
  
  # Cron or rate expression defining when the rule should trigger
  # Examples: "cron(0 9 ? * MON *)" (every Monday at 9 AM UTC)
  #          "rate(7 days)" (every 7 days)
  schedule_expression = var.schedule_expression

  # Resource tags for cost allocation and resource management
  tags = {
    Name = "${var.project_name}-schedule-rule"
  }
}

# CloudWatch Event Target
# This resource defines what should happen when the CloudWatch Events rule triggers
# In our case, it should invoke the Lambda function that performs cost analysis
resource "aws_cloudwatch_event_target" "lambda_target" {
  # Reference to the CloudWatch Events rule that will trigger this target
  rule = aws_cloudwatch_event_rule.lambda_schedule.name
  
  # Unique identifier for this target within the rule
  # A single rule can have multiple targets, so each needs a unique ID
  target_id = "${var.project_name}-lambda-target"
  
  # ARN of the Lambda function that should be invoked when the rule triggers
  # This connects the scheduling rule to the actual Lambda function
  arn = var.lambda_function_arn

  # Ensure the rule exists before creating the target
  depends_on = [aws_cloudwatch_event_rule.lambda_schedule]
}

# Lambda Permission for CloudWatch Events
# This resource grants CloudWatch Events permission to invoke the Lambda function
# Without this permission, the scheduled trigger would fail with access denied errors
resource "aws_lambda_permission" "allow_cloudwatch" {
  # Unique identifier for this permission statement within the Lambda function's policy
  statement_id = "AllowExecutionFromCloudWatch"
  
  # The specific action that CloudWatch Events is allowed to perform
  # lambda:InvokeFunction allows CloudWatch to execute the Lambda function
  action = "lambda:InvokeFunction"
  
  # Name of the Lambda function that this permission applies to
  # This must match the actual Lambda function name
  function_name = var.lambda_function_name
  
  # AWS service that is being granted permission
  # events.amazonaws.com is the service principal for CloudWatch Events
  principal = "events.amazonaws.com"
  
  # ARN of the specific CloudWatch Events rule that is allowed to invoke the function
  # This scopes the permission to only this specific rule, not all CloudWatch Events
  source_arn = aws_cloudwatch_event_rule.lambda_schedule.arn

  # Ensure the rule exists before granting permissions
  depends_on = [aws_cloudwatch_event_rule.lambda_schedule]
}
