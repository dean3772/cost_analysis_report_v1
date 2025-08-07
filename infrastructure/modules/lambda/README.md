# Lambda Module

This Terraform module creates and manages the AWS Lambda function that performs cost analytics for your organization.

## Purpose

The Lambda module is responsible for:
- Creating an Amazon ECR repository to store the containerized Lambda function
- Building and pushing the Docker container image to ECR
- Creating the Lambda function with proper configuration
- Setting up IAM roles and policies with least-privilege access
- Configuring environment variables for runtime behavior

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   ECR Repository│    │  Lambda Function │    │   IAM Role      │
│                 │    │                  │    │                 │
│ - Stores Docker │◄───┤ - Runs cost      │◄───┤ - Cost Explorer │
│   container     │    │   analysis       │    │ - Organizations │
│ - Lifecycle     │    │ - Generates      │    │ - SES sending   │
│   management    │    │   reports        │    │ - CloudWatch    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## Resources Created

### ECR Repository
- **Purpose**: Stores the containerized Lambda function image
- **Naming**: `{project_name}-lambda-{environment}`
- **Configuration**: 
  - Image scanning enabled for security
  - Lifecycle policy to manage image retention
  - Encryption at rest using AWS managed keys

### Lambda Function
- **Runtime**: Container image from ECR
- **Architecture**: x86_64 (compatible with most AWS services)
- **Memory**: Configurable (default: 512 MB)
- **Timeout**: Configurable (default: 300 seconds)
- **Environment Variables**: Cost thresholds, email settings, analysis periods

### IAM Role and Policies
- **Execution Role**: Basic Lambda execution permissions
- **Cost Explorer Policy**: Read access to cost and usage data
- **Organizations Policy**: Read access to account and OU information
- **SES Policy**: Send email permissions for report delivery
- **CloudWatch Policy**: Logging and monitoring permissions

## Input Variables

| Variable | Type | Description | Default |
|----------|------|-------------|---------|
| `project_name` | string | Name prefix for all resources | Required |
| `environment` | string | Environment designation (dev/staging/prod) | Required |
| `aws_region` | string | AWS region for resource creation | Required |
| `lambda_timeout` | number | Maximum execution time in seconds | 300 |
| `lambda_memory_size` | number | Memory allocation in MB | 512 |
| `environment_variables` | map(string) | Runtime configuration variables | Required |

## Environment Variables

The Lambda function uses these environment variables for configuration:

- **COST_THRESHOLD**: Minimum monthly cost to include in reports
- **SENDER_EMAIL**: Verified SES email address for sending reports
- **RECIPIENT_EMAILS**: Comma-separated list of report recipients
- **MONTHS_TO_ANALYZE**: Number of months to include in analysis

## Outputs

| Output | Description |
|--------|-------------|
| `lambda_function_arn` | ARN of the created Lambda function |
| `lambda_function_name` | Name of the created Lambda function |
| `ecr_repository_url` | URL of the ECR repository |

## Security Considerations

### IAM Permissions
- The Lambda execution role follows the principle of least privilege
- Cost Explorer access is read-only and scoped to necessary APIs
- SES permissions are limited to sending emails only
- No administrative or write permissions to cost data

### Container Security
- Base image uses official AWS Lambda Python runtime
- Dependencies are pinned to specific versions
- ECR image scanning detects vulnerabilities
- Container runs with non-root user when possible

### Data Protection
- Cost data is processed in memory only
- No persistent storage of sensitive information
- Email reports use encrypted SES transmission
- CloudWatch logs automatically encrypted

## Usage Example

```hcl
module "lambda" {
  source = "./modules/lambda"
  
  project_name       = "aws-cost-analytics"
  environment        = "production"
  aws_region         = "us-east-1"
  lambda_timeout     = 300
  lambda_memory_size = 512
  
  environment_variables = {
    COST_THRESHOLD    = "500"
    SENDER_EMAIL      = "reports@company.com"
    RECIPIENT_EMAILS  = "finance@company.com,cto@company.com"
    MONTHS_TO_ANALYZE = "3"
  }
}
```

## Troubleshooting

### Common Issues

**Lambda Function Fails to Start**
- Check ECR repository exists and contains valid image
- Verify IAM role has necessary permissions
- Review CloudWatch logs for specific error messages

**Cost Data Not Retrieved**
- Ensure Organizations access is enabled in AWS account
- Verify Cost Explorer API is available in the region
- Check that the execution role has cost:GetCostAndUsage permission

**Email Reports Not Sent**
- Verify sender email is verified in AWS SES
- Check SES sending limits and quotas
- Ensure recipient emails are not bouncing or blocked

**Container Build Failures**
- Verify Docker is installed and running
- Check that AWS CLI credentials are configured
- Ensure ECR repository permissions allow push operations

### Monitoring

The Lambda function provides logging through CloudWatch:
- Execution start/end times
- Account and OU processing progress
- Cost data retrieval statistics
- Email sending confirmation
- Error details with stack traces

Monitor these CloudWatch metrics:
- Duration: Execution time trends
- Errors: Failed invocation count
- Memory utilization: Resource usage patterns
- Concurrent executions: Scaling behavior
