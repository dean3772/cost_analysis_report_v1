# Root Terraform Configuration for AWS Cost Analytics
# This file orchestrates all infrastructure components required for the cost analytics system
# It uses a modular approach with separate modules for different concerns

# AWS Provider Configuration
# Specifies the AWS region and applies consistent tags to all resources
provider "aws" {
  region = var.aws_region  # AWS region where all resources will be created

  # Default tags applied to all resources created by this provider
  # These tags help with cost allocation, resource management, and compliance
  default_tags {
    tags = {
      Project     = var.project_name  # Identifies resources belonging to this project
      Environment = var.environment   # Distinguishes between dev/staging/prod environments
      ManagedBy   = "terraform"       # Indicates infrastructure is managed by Terraform
    }
  }
}

# S3 Backend Module - Terraform State Management
# Creates S3 bucket and DynamoDB table for storing and locking Terraform state
# This enables team collaboration and prevents concurrent modifications
# Note: This module should be applied first in initial setup, then backend configuration enabled
module "s3_backend" {
  source = "./modules/s3-backend"  # Path to the S3 backend module
  
  # Pass configuration values to the module
  bucket_name = "${var.project_name}-terraform-state"  # Unique S3 bucket name for state storage
  environment = var.environment                         # Environment tag for the backend resources
}

# Lambda Module - Core Cost Analytics Function
# Creates the Lambda function, ECR repository, IAM roles, and associated resources
# This is the main compute component that performs cost analysis and generates reports
module "lambda" {
  source = "./modules/lambda"  # Path to the Lambda module
  
  # Pass all necessary configuration to the Lambda module
  project_name          = var.project_name          # Used for resource naming
  environment           = var.environment           # Environment designation
  aws_region            = var.aws_region            # Region for resource creation
  lambda_timeout        = var.lambda_timeout        # Maximum execution time (seconds)
  lambda_memory_size    = var.lambda_memory_size    # Memory allocation (MB)
  environment_variables = var.environment_variables # Runtime configuration (cost thresholds, emails, etc.)
}

# CloudWatch Module - Scheduling and Monitoring
# Creates CloudWatch Events rule to trigger the Lambda function on a schedule
# Also sets up necessary permissions for CloudWatch to invoke the Lambda
module "cloudwatch" {
  source = "./modules/cloudwatch"  # Path to the CloudWatch module
  
  # Pass configuration and references to Lambda resources
  project_name         = var.project_name                    # Used for resource naming
  environment          = var.environment                     # Environment designation
  lambda_function_arn  = module.lambda.lambda_function_arn   # ARN of the Lambda function to trigger
  lambda_function_name = module.lambda.lambda_function_name  # Name of the Lambda function
  schedule_expression  = var.schedule_expression             # Cron expression for scheduling (e.g., weekly)
}
