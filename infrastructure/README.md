# AWS Cost Analytics - Infrastructure

This directory contains the Terraform infrastructure code for the AWS Cost Analytics project, structured according to industry best practices. This README provides documentation for DevOps engineers to understand, deploy, and maintain the system.

## System Overview

The AWS Cost Analytics system provides automated cost reporting and analysis for AWS Organizations. The system addresses common enterprise requirements:

- **Account-level cost tracking**: Monitor individual AWS account spending patterns
- **Organizational Unit analysis**: Aggregate costs by business units or departments
- **Automated reporting**: Generate and distribute cost reports via email
- **Threshold monitoring**: Configure cost alerts and notifications
- **Historical analysis**: Track spending trends over configurable time periods

The system operates autonomously once deployed, requiring minimal operational overhead while providing cost visibility across the organization.

## Infrastructure Structure

```
infrastructure/
├── main.tf                    # Root Terraform configuration
├── variables.tf               # Input variables and validation
├── outputs.tf                 # Output values for external consumption
├── versions.tf                # Terraform and provider version constraints
├── terraform.tfvars           # Environment-specific configuration values
├── terraform.tfvars.example   # Template for configuration values
└── modules/                   # Modular infrastructure components
    ├── lambda/                # Lambda function and ECR repository
    ├── cloudwatch/            # Event scheduling and monitoring
    └── s3-backend/            # Terraform state backend infrastructure
```

## System Architecture and Component Interaction

### Execution Flow

The system operates through the following automated sequence:

1. **CloudWatch Events Rule**
   - Executes on a configurable cron schedule (default: weekly)
   - Triggers the Lambda function with event payload
   - Provides reliable scheduling with built-in retry mechanisms

2. **Lambda Function Processing**
   - Receives CloudWatch event trigger
   - Authenticates with AWS Organizations API to retrieve account structure
   - Queries AWS Cost Explorer API for billing data across specified time periods
   - Processes cost data and generates visualizations using matplotlib/seaborn
   - Compiles HTML email reports with embedded charts and CSV attachments
   - Delivers reports via Amazon SES to configured recipient list

3. **ECR Repository**
   - Stores the containerized Lambda function as Docker images
   - Provides versioned artifact storage with immutable tags
   - Integrates with CI/CD pipeline for automated deployments

4. **IAM Roles and Policies**
   - Implements least-privilege access control for Lambda execution
   - Grants specific permissions for Organizations, Cost Explorer, and SES APIs
   - Ensures secure access to AWS services without hardcoded credentials

5. **Terraform State Backend (S3 + DynamoDB)**
   - S3 bucket stores Terraform state with versioning and encryption
   - DynamoDB table provides state locking to prevent concurrent modifications
   - Enables team collaboration and prevents infrastructure drift

### Component Communication Flow

```
┌─────────────────┐    scheduled trigger    ┌─────────────────┐
│ CloudWatch      │─────────────────────────▶│ Lambda Function │
│ Events Rule     │                          │ (Container)     │
└─────────────────┘                          └─────────────────┘
                                                      │
                                            pulls image from
                                                      ▼
┌─────────────────┐                          ┌─────────────────┐
│ ECR Repository  │◀─────────────────────────│ IAM Execution   │
│ (Docker Images) │                          │ Role            │
└─────────────────┘                          └─────────────────┘
                                                      │
                                              assumes role for
                                                      ▼
┌─────────────────┐    API calls for data    ┌─────────────────┐
│ AWS Cost        │◀─────────────────────────│ AWS             │
│ Explorer        │                          │ Organizations   │
└─────────────────┘                          └─────────────────┘
                                                      │
                                              sends reports via
                                                      ▼
                                             ┌─────────────────┐
                                             │ Amazon SES      │
                                             │ (Email Service) │
                                             └─────────────────┘
```

## Deployment Guide

### Step 1: First-Time Setup (S3 Backend)
```bash
cd infrastructure

# 1. Comment out the backend block in versions.tf (lines with 'backend "s3"')
# 2. Initialize and create the S3 bucket
terraform init
terraform apply -target=module.s3_backend

# 3. Uncomment the backend block in versions.tf
# 4. Re-initialize to use the S3 backend
terraform init
```

### Step 2: Configure Your Settings
Edit `terraform.tfvars` with your actual values:

```hcl
# Basic Settings
project_name = "aws-cost-analytics"     # Name for all resources
environment  = "prod"                   # Environment tag
aws_region   = "eu-west-1"              # Your AWS region

# Lambda Performance
lambda_timeout     = 900                # 15 minutes (processing time)
lambda_memory_size = 1024               # 1GB RAM (for data processing)

# When to Run Reports
schedule_expression = "cron(0 9 ? * MON *)"  # Every Monday 9 AM UTC

# Email and Cost Settings
environment_variables = {
  COST_THRESHOLD    = "500"                           # Only show accounts spending $500+
  SENDER_EMAIL      = "cost-reports@yourcompany.com" # Must be verified in SES
  RECIPIENT_EMAILS  = "finance@yourcompany.com,cto@yourcompany.com" # Who gets reports
  MONTHS_TO_ANALYZE = "3"                            # How many months of data
}
```

### Step 3: Deploy Everything
```bash
terraform plan    # See what will be created
terraform apply   # Create everything
```

## Detailed Module Explanations

### Lambda Module (`modules/lambda/`)

The Lambda module provisions the core compute infrastructure for cost analysis processing.

**Components:**
- **ECR Repository:** Container registry for Lambda function images with lifecycle policies
- **Lambda Function:** Serverless compute resource configured for cost data processing
- **IAM Execution Role:** Service role with least-privilege permissions
- **IAM Policies:** Granular permissions for AWS Organizations, Cost Explorer, and SES APIs

**Container-based Architecture Benefits:**
- Supports complex Python dependencies (matplotlib, pandas, seaborn)
- Improved cold start performance compared to ZIP deployments
- Consistent runtime environment across development and production
- Simplified dependency management and version control

**Security Implementation:**
The IAM role implements least-privilege access with specific permissions:
- `organizations:ListAccounts` and `organizations:ListRoots` for account discovery
- `ce:GetCostAndUsage` and `ce:GetUsageReport` for cost data retrieval
- `ses:SendRawEmail` for report distribution
- `logs:CreateLogGroup` and `logs:PutLogEvents` for CloudWatch logging

### CloudWatch Module (`modules/cloudwatch/`)

The CloudWatch module manages event-driven scheduling for automated report generation.

**Components:**
- **EventBridge Rule:** Cron-based scheduling rule with configurable expressions
- **Event Target:** Lambda function target configuration with retry policies
- **Lambda Permission:** Resource-based policy allowing EventBridge invocation

**Architectural Benefits:**
- Decoupled scheduling logic from compute resources
- Support for multiple schedule patterns (daily, weekly, monthly)
- Built-in retry mechanisms and dead letter queue support
- Centralized event management and monitoring

### S3 Backend Module (`modules/s3-backend/`)

The S3 backend module provides secure, collaborative Terraform state management.

**Components:**
- **S3 Bucket:** Encrypted storage for Terraform state files with versioning
- **Bucket Versioning:** State history retention for rollback capabilities
- **Server-side Encryption:** AES-256 encryption for state data at rest
- **Public Access Block:** Public access prevention
- **DynamoDB Table:** State locking mechanism for concurrent operation prevention

**Benefits:**
- Multi-user collaboration with state locking
- State versioning and rollback capabilities
- Encrypted state storage meeting compliance requirements
- Prevention of state corruption from concurrent modifications

## Configuration Options

### Lambda Settings
```hcl
lambda_timeout = 900        # How long Lambda can run (max 15 minutes)
lambda_memory_size = 1024   # RAM for processing (affects cost and speed)
```

### Schedule Expressions
```hcl
# Every Monday at 9 AM UTC
schedule_expression = "cron(0 9 ? * MON *)"

# Every day at 8 AM UTC  
schedule_expression = "cron(0 8 * * ? *)"

# First day of month at 9 AM UTC
schedule_expression = "cron(0 9 1 * ? *)"

# Every 6 hours
schedule_expression = "rate(6 hours)"
```

### Environment Variables (Lambda Configuration)
```hcl
environment_variables = {
  COST_THRESHOLD    = "500"     # Only include accounts spending $500+ per month
  SENDER_EMAIL      = "..."     # Must be verified in AWS SES first!
  RECIPIENT_EMAILS  = "..."     # Comma-separated list of email addresses
  MONTHS_TO_ANALYZE = "3"       # How many months of historical data
}
```

## 🔧 Troubleshooting

### Common Issues:

1. **"Backend initialization required"**
   - You forgot to comment/uncomment the backend block
   - Run the S3 backend setup steps again

2. **"Email not verified"**
   - Go to AWS SES console
   - Verify your sender email address
   - Check spam folder for verification email

3. **"Access denied" errors**
   - Check your AWS credentials
   - Ensure you have permissions to create IAM roles
   - Verify Organizations access

4. **Lambda timeout errors**
   - Increase `lambda_timeout` in terraform.tfvars
   - Increase `lambda_memory_size` for faster processing
   - Reduce `MONTHS_TO_ANALYZE` for less data

### Monitoring:
- Check CloudWatch Logs: `/aws/lambda/aws-cost-analytics-lambda`
- Monitor Lambda metrics in CloudWatch console
- Check SES sending statistics

## Deployment Outcomes

Successful deployment provisions the following infrastructure and capabilities:

### Infrastructure Components
- **Lambda Function**: Containerized serverless compute with 900-second timeout and 1GB memory allocation
- **ECR Repository**: Private container registry with lifecycle policies for image management
- **CloudWatch Events**: Scheduled execution rule with configurable cron expressions
- **IAM Resources**: Execution role with least-privilege policies for AWS API access
- **S3 Backend**: Encrypted state storage with versioning and concurrent access protection

### Operational Capabilities
- **Automated Cost Analysis**: Weekly execution analyzing account and OU-level spending patterns
- **Multi-format Reporting**: HTML emails with embedded visualizations and CSV data attachments
- **Configurable Thresholds**: Customizable cost filters and analysis periods
- **Container Architecture**: Container-based deployment supporting data processing requirements

### Business Benefits
- **Cost Visibility**: Spending analysis across AWS Organizations structure
- **Operational Efficiency**: Automated report generation reducing manual analysis overhead
- **Trend Analysis**: Historical cost tracking enabling budget planning and optimization
- **Stakeholder Communication**: Professional reports suitable for executive and finance teams

The system operates autonomously once deployed, requiring minimal maintenance while providing cost visibility across your AWS environment.
