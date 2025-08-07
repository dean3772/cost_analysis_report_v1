# CloudWatch Module

This Terraform module creates and manages the CloudWatch Events (EventBridge) resources that schedule the cost analytics Lambda function.

## Purpose

The CloudWatch module is responsible for:
- Creating a CloudWatch Events rule with a cron schedule
- Setting up the event target to invoke the Lambda function
- Configuring IAM permissions for CloudWatch to invoke Lambda
- Managing the scheduling and triggering of cost analysis reports

## Architecture

```
┌─────────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ CloudWatch Events   │    │   Event Target   │    │ Lambda Function │
│                     │    │                  │    │                 │
│ - Cron schedule     │───►│ - Lambda ARN     │───►│ - Cost analysis │
│ - Weekly trigger    │    │ - Input payload  │    │ - Report gen    │
│ - Rule management   │    │ - Error handling │    │ - Email sending │
└─────────────────────┘    └──────────────────┘    └─────────────────┘
```

## Resources Created

### CloudWatch Events Rule
- **Purpose**: Defines when the cost analysis should run
- **Schedule**: Configurable cron expression (default: weekly on Monday 9 AM UTC)
- **State**: Enabled by default for automatic execution
- **Description**: Clearly identifies the rule purpose

### Event Target
- **Target**: The Lambda function ARN
- **Input**: Optional JSON payload for Lambda function
- **Retry Policy**: Automatic retry on failure
- **Dead Letter Queue**: Optional for failed invocations

### Lambda Permission
- **Principal**: CloudWatch Events service
- **Action**: lambda:InvokeFunction
- **Source ARN**: The CloudWatch Events rule ARN
- **Scope**: Limited to the specific rule and function

## Input Variables

| Variable | Type | Description | Default |
|----------|------|-------------|---------|
| `project_name` | string | Name prefix for all resources | Required |
| `environment` | string | Environment designation | Required |
| `lambda_function_arn` | string | ARN of Lambda function to invoke | Required |
| `lambda_function_name` | string | Name of Lambda function | Required |
| `schedule_expression` | string | Cron expression for scheduling | `"cron(0 9 ? * MON *)"` |

## Schedule Expression Examples

The `schedule_expression` variable accepts cron expressions in AWS format:

```
# Every Monday at 9:00 AM UTC (default)
"cron(0 9 ? * MON *)"

# Every day at 8:00 AM UTC
"cron(0 8 * * ? *)"

# First day of every month at 10:00 AM UTC
"cron(0 10 1 * ? *)"

# Every Sunday at 7:00 AM UTC
"cron(0 7 ? * SUN *)"

# Every 6 hours
"rate(6 hours)"

# Every 7 days
"rate(7 days)"
```

## Cron Expression Format

AWS CloudWatch Events uses a 6-field cron format:
```
cron(Minutes Hours Day-of-month Month Day-of-week Year)
```

- **Minutes**: 0-59
- **Hours**: 0-23 (UTC)
- **Day-of-month**: 1-31
- **Month**: 1-12 or JAN-DEC
- **Day-of-week**: 1-7 or SUN-SAT (1 = Sunday)
- **Year**: 1970-2199

Special characters:
- `*` = Any value
- `?` = No specific value (use in day-of-month OR day-of-week)
- `,` = Multiple values (e.g., "MON,WED,FRI")
- `-` = Range (e.g., "1-5" for weekdays)
- `/` = Increments (e.g., "0/15" for every 15 minutes)

## Outputs

| Output | Description |
|--------|-------------|
| `cloudwatch_rule_arn` | ARN of the CloudWatch Events rule |
| `cloudwatch_rule_name` | Name of the CloudWatch Events rule |

## Security Considerations

### IAM Permissions
- CloudWatch Events has minimal permissions to invoke only the specified Lambda function
- No broad Lambda invoke permissions across the account
- Permissions are scoped to the specific function ARN

### Event Security
- Events are processed within AWS infrastructure
- No external network access required
- CloudWatch Events logs are automatically encrypted

## Usage Example

```hcl
module "cloudwatch" {
  source = "./modules/cloudwatch"
  
  project_name         = "aws-cost-analytics"
  environment          = "production"
  lambda_function_arn  = module.lambda.lambda_function_arn
  lambda_function_name = module.lambda.lambda_function_name
  
  # Run every Monday at 9 AM UTC
  schedule_expression = "cron(0 9 ? * MON *)"
}
```

## Monitoring and Troubleshooting

### CloudWatch Metrics

Monitor these metrics in CloudWatch:
- **SuccessfulInvocations**: Number of successful Lambda triggers
- **FailedInvocations**: Number of failed triggers
- **TriggeredRules**: Total rule executions

### Common Issues

**Lambda Function Not Triggered**
- Verify the CloudWatch Events rule is enabled
- Check that the schedule expression is valid
- Ensure Lambda permissions allow CloudWatch invocation
- Review CloudWatch Events logs for error messages

**Incorrect Schedule Timing**
- Remember CloudWatch Events uses UTC time
- Verify cron expression syntax using AWS documentation
- Test with a more frequent schedule during setup
- Check for daylight saving time impacts

**Permission Errors**
- Ensure the Lambda function exists before creating the rule
- Verify the Lambda function ARN is correct
- Check that the Lambda resource policy allows CloudWatch invocation

### Testing

To test the scheduling setup:

1. **Manual Trigger**: Use AWS Console to manually trigger the rule
2. **Frequent Schedule**: Temporarily set a frequent schedule (every 5 minutes)
3. **CloudWatch Logs**: Monitor Lambda logs for successful execution
4. **Metrics Dashboard**: Create CloudWatch dashboard for monitoring

### Best Practices

**Schedule Selection**
- Choose off-peak hours to minimize AWS API throttling
- Consider your organization's time zones for report delivery
- Avoid scheduling during AWS maintenance windows
- Use consistent timing for predictable report delivery

**Error Handling**
- Configure Dead Letter Queues for failed invocations
- Set up CloudWatch alarms for failed executions
- Monitor Lambda function errors and timeouts
- Consider retry policies for transient failures

**Cost Optimization**
- CloudWatch Events charges are minimal (first 1 million events free)
- Consider consolidating multiple schedules if needed
- Monitor Lambda execution costs and optimize memory/timeout settings
