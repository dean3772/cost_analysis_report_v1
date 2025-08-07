# AWS Cost Analytics

[![AWS](https://img.shields.io/badge/AWS-Lambda-orange.svg)](https://aws.amazon.com/lambda/)
[![Terraform](https://img.shields.io/badge/Terraform-1.0+-blue.svg)](https://www.terraform.io/)
[![Python](https://img.shields.io/badge/Python-3.9-green.svg)](https://www.python.org/)


AWS cost analytics and reporting system for AWS Organizations. Provides automated cost tracking, visualization, and email notifications with both account-level and organizational unit analysis.

## Architecture Overview

This solution provides automated cost analysis for AWS Organizations with:

- **Account-level cost tracking** with configurable thresholds
- **Organizational Unit (OU) cost aggregation** and analysis
- **Automated email reports** with charts and CSV data
- **Scheduled execution** via CloudWatch Events
- **Container-based Lambda** for better dependency management
- **Infrastructure as Code** with Terraform modules

## Project Structure

```
aws-cost-analytics/
├── .gitignore                    # Git ignore rules
├── README.md                     # This file
├── infrastructure/               # Terraform infrastructure (INDUSTRY STANDARD)
│   ├── main.tf                  # Root Terraform configuration
│   ├── variables.tf             # Input variables
│   ├── outputs.tf               # Output values
│   ├── versions.tf              # Provider versions
│   ├── terraform.tfvars.example # Example variables
│   └── modules/                 # Terraform modules
│       ├── lambda/              # Lambda function module
│       ├── cloudwatch/          # CloudWatch scheduling module
│       └── s3-backend/          # S3 state backend module
├── src/                         # Source code (CONSOLIDATED)
│   ├── lambda/                  # Lambda function code
│   │   ├── main.py             # Main Lambda function
│   │   ├── requirements.txt    # Python dependencies
│   │   └── Dockerfile          # Container definition
│   └── scripts/                # Build and deployment scripts
│       └── build.sh            # Docker build script
└── docs/                       # Documentation
    └── architecture.md         # Architecture details
```

## Quick Start

### Prerequisites

- AWS CLI configured with appropriate permissions
- Terraform >= 1.0
- Docker (for Lambda container builds)
- Python 3.9+ (for local development)

### Required AWS Permissions

The deployment requires the following AWS permissions:
- Organizations: Full access for account and OU enumeration
- Cost Explorer: Read access for cost data retrieval
- Lambda: Full access for function deployment
- ECR: Full access for container registry
- CloudWatch: Events and Logs access
- SES: Send email permissions
- S3: Access for Terraform state
- IAM: Role and policy management

### Deployment Steps

1. **Clone and navigate to the project:**
   ```bash
   git clone <repository-url>
   cd aws-cost-analytics
   ```

2. **Configure Terraform variables:**
   ```bash
   cd infrastructure
   cp terraform.tfvars.example terraform.tfvars
   # Edit terraform.tfvars with your specific values
   ```

3. **Initialize and deploy the S3 backend (first time only):**
   ```bash
   # Comment out the backend block in versions.tf for initial setup
   terraform init
   terraform apply -target=module.s3_backend
   # Uncomment the backend block and re-initialize
   terraform init
   ```

4. **Deploy the complete infrastructure:**
   ```bash
   terraform plan
   terraform apply
   ```

## ⚙️ Configuration

### Environment Variables

Configure the Lambda function through the `environment_variables` in `terraform.tfvars`:

```hcl
environment_variables = {
  COST_THRESHOLD    = "500"                                    # Minimum cost to include in reports
  SENDER_EMAIL      = "cost-reports@yourcompany.com"          # SES verified sender email
  RECIPIENT_EMAILS  = "finance@yourcompany.com,cto@yourcompany.com" # Comma-separated recipients
  MONTHS_TO_ANALYZE = "3"                                     # Number of months to analyze
}
```

### Scheduling

Configure the execution schedule using CloudWatch Events expressions:

```hcl
# Weekly on Mondays at 9 AM UTC
schedule_expression = "cron(0 9 ? * MON *)"

# Daily at 8 AM UTC
schedule_expression = "cron(0 8 * * ? *)"

# Monthly on the 1st at 9 AM UTC
schedule_expression = "cron(0 9 1 * ? *)"
```

## Features

### Account-Level Analysis
- Tracks individual AWS account costs over time
- Configurable cost threshold filtering
- Line chart visualization with account breakdown
- CSV export with detailed cost data

### Organizational Unit Analysis
- Aggregates costs by AWS Organizations OUs
- Recursive account discovery in nested OUs
- Monthly cost trending and visualization
- Top OU identification and reporting

### Email Reporting
- HTML email with embedded charts
- CSV attachments for detailed analysis
- Configurable recipient lists
- Professional report formatting

### Cost Visualization
- Professional charts using matplotlib and seaborn
- Time-series cost analysis
- Account and OU comparison views
- High-resolution PNG exports

## 🔧 Development

### Local Development

For local testing and development:

1. **Set up Python environment:**
   ```bash
   cd src/lambda
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure AWS credentials:**
   ```bash
   aws configure
   # Or use environment variables:
   export AWS_ACCESS_KEY_ID=your_key
   export AWS_SECRET_ACCESS_KEY=your_secret
   export AWS_DEFAULT_REGION=eu-west-1
   ```

3. **Set environment variables:**
   ```bash
   export COST_THRESHOLD=500
   export SENDER_EMAIL=test@example.com
   export RECIPIENT_EMAILS=recipient@example.com
   export MONTHS_TO_ANALYZE=3
   ```

4. **Run locally:**
   ```bash
   python main.py
   ```

### Building and Testing

1. **Build Docker image:**
   ```bash
   cd src/scripts
   chmod +x build.sh
   ./build.sh
   ```

2. **Test Lambda function locally:**
   ```bash
   docker run -p 9000:8080 aws-cost-analytics:latest
   curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{}'
   ```

## CI/CD Pipeline

This project includes a complete GitHub Actions workflow for automated deployment:

### What the CI/CD Pipeline Does:
1. **Builds Lambda container** when you push code changes
2. **Pushes to ECR** automatically
3. **Runs Terraform plan** on pull requests
4. **Deploys infrastructure** when merging to main branch
5. **Notifies success** and provides deployment status

### Setup CI/CD:

1. **Setup Authentication (REQUIRED):**
   
   **OIDC Authentication (Strongly Recommended for Production):**
   - **MUST READ:** Follow the complete setup guide in `SETUP_OIDC.md`
   - This configures secure, temporary credentials without storing long-lived keys
   - Add GitHub repository secret: `AWS_ROLE_ARN` with your IAM role ARN
   
   **Alternative - Access Keys (Development Only):**
   - Go to your repository → Settings → Secrets and variables → Actions
   - Add secrets:
   ```
   AWS_ACCESS_KEY_ID     = your-aws-access-key
   AWS_SECRET_ACCESS_KEY = your-aws-secret-key
   ```
   - **Warning:** Not recommended for production due to security risks

2. **Workflow Triggers:**
   - **Push to main:** Full deployment (build + infrastructure)
   - **Push to develop:** Build and push container only
   - **Pull Request:** Terraform plan for review

3. **Workflow File:** `.github/workflows/deploy.yml`

### CI/CD Benefits:
- **Automated deployments** - no manual steps
- **Code review process** - Terraform plans on PRs
- **Consistent builds** - same environment every time
- **Fast feedback** - know immediately if something breaks
- **Version tracking** - every deployment tagged with commit hash

## Security

### IAM Permissions
The Lambda function uses least-privilege IAM policies with access limited to:
- Organizations read-only operations
- Cost Explorer read-only access
- SES send email permissions
- CloudWatch Logs write access

### Data Security
- All data processing occurs within your AWS account
- No external API calls or data transmission
- Temporary files stored in Lambda `/tmp` directory
- Email attachments sent via AWS SES

### Best Practices
- Use SES verified domains for email sending
- Implement VPC endpoints for enhanced security
- Enable CloudTrail logging for audit trails
- Use AWS Secrets Manager for sensitive configuration

## 📈 Monitoring

### CloudWatch Metrics
Monitor the solution using CloudWatch:
- Lambda function duration and errors
- Email delivery success/failure rates
- Cost data retrieval performance
- Memory and timeout utilization

### Logging
Logging includes:
- Function execution start/end
- Account and OU discovery progress
- Cost data retrieval status
- Email sending confirmation
- Error details and stack traces

### Alerting
Set up CloudWatch alarms for:
- Lambda function failures
- Execution timeouts
- Memory utilization
- Email delivery failures

## 🛠️ Maintenance

### Regular Tasks
- Review and update cost thresholds
- Validate email recipient lists
- Monitor Lambda performance metrics
- Update Python dependencies

### Troubleshooting

Common issues and solutions:

1. **Email not received:**
   - Verify SES sender email is verified
   - Check recipient email addresses
   - Review CloudWatch logs for SES errors

2. **Missing cost data:**
   - Ensure Cost Explorer is enabled
   - Verify Organizations permissions
   - Check account access and status

3. **Lambda timeouts:**
   - Increase timeout in terraform.tfvars
   - Optimize cost threshold settings
   - Review memory allocation

### Updates and Upgrades

1. **Update infrastructure:**
   ```bash
   cd infrastructure
   terraform plan
   terraform apply
   ```

2. **Update Lambda code:**
   ```bash
   cd src/scripts
   ./build.sh
   ```
