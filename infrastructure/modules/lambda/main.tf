# Amazon Elastic Container Registry (ECR) Repository
# This resource creates a private Docker registry to store the Lambda function container image
# ECR provides secure, scalable, and reliable container image storage for AWS services
resource "aws_ecr_repository" "lambda_repo" {
  # Repository name must be unique within the AWS account and region
  # Using project name prefix ensures no conflicts with other projects
  name = "${var.project_name}-lambda"
  
  # Allow image tags to be overwritten (MUTABLE vs IMMUTABLE)
  # MUTABLE is useful for development where we push updated images with same tag
  # In production, consider IMMUTABLE for better version control
  image_tag_mutability = "MUTABLE"

  # Enable automatic security scanning of pushed container images
  # This helps identify vulnerabilities in the container layers and dependencies
  image_scanning_configuration {
    scan_on_push = true  # Scan every image when it's pushed to the repository
  }



  # Resource tags for cost allocation and resource management
  tags = {
    Name = "${var.project_name}-ecr-repository"
  }
}

# IAM Role for Lambda Function Execution
# This role defines what AWS services and resources the Lambda function can access
# Lambda functions require an execution role to interact with other AWS services
resource "aws_iam_role" "lambda_execution_role" {
  # Role name must be unique within the AWS account
  # Using project name prefix prevents conflicts with other Lambda functions
  name = "${var.project_name}-lambda-execution-role"

  # Trust policy (assume role policy) defines WHO can assume this role
  # In this case, only the AWS Lambda service can assume this role
  assume_role_policy = jsonencode({
    # IAM policy language version - always use 2012-10-17 for new policies
    Version = "2012-10-17"
    # Array of policy statements - each statement grants or denies permissions
    Statement = [
      {
        # Action that is being allowed - sts:AssumeRole lets Lambda service use this role
        Action = "sts:AssumeRole"
        # Effect can be "Allow" or "Deny" - we want to allow Lambda to assume this role
        Effect = "Allow"
        # Principal defines WHO can perform this action
        Principal = {
          # AWS service that can assume this role - only Lambda service in this case
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  # Resource tags for cost allocation and resource management
  tags = {
    Name = "${var.project_name}-lambda-execution-role"
  }
}

# IAM Policy defining specific permissions for the Lambda function
# This policy follows the principle of least privilege - only granting necessary permissions
# Each statement block grants access to specific AWS services required for cost analytics
resource "aws_iam_policy" "lambda_policy" {
  # Policy name must be unique within the AWS account
  name = "${var.project_name}-lambda-policy"
  # Human-readable description explaining the policy's purpose
  description = "IAM policy for AWS Cost Analytics Lambda function"

  # The actual policy document defining permissions
  policy = jsonencode({
    # IAM policy language version - always use 2012-10-17 for new policies
    Version = "2012-10-17"
    # Array of policy statements - each statement grants specific permissions
    Statement = [
      {
        # CLOUDWATCH LOGS PERMISSIONS
        # Lambda functions need these permissions to write logs to CloudWatch
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",   # Create new log groups for the function
          "logs:CreateLogStream",  # Create log streams within log groups
          "logs:PutLogEvents"      # Write actual log messages to streams
        ]
        # Scope permissions to logs in the specific region to minimize access
        Resource = "arn:aws:logs:${var.aws_region}:*:*"
      },
      {
        # AWS ORGANIZATIONS PERMISSIONS
        # Required to discover accounts and organizational units in the organization
        Effect = "Allow"
        Action = [
          "organizations:ListAccounts",                        # Get all accounts in organization
          "organizations:ListRoots",                           # Get organization root information
          "organizations:ListOrganizationalUnitsForParent",    # Get OU structure and hierarchy
          "organizations:DescribeOrganization"                 # Get organization metadata
        ]
        # Organizations API requires "*" resource - cannot be scoped further
        Resource = "*"
      },
      {
        # AWS COST EXPLORER PERMISSIONS
        # Required to retrieve cost and usage data for analysis and reporting
        Effect = "Allow"
        Action = [
          "ce:GetCostAndUsage",                        # Primary API for cost data retrieval
          "ce:GetUsageReport",                         # Get detailed usage information
          "ce:GetDimensionValues",                     # Get available dimension values for filtering
          "ce:GetReservationCoverage",                 # Get Reserved Instance coverage data
          "ce:GetReservationPurchaseRecommendation",  # Get RI purchase recommendations
          "ce:GetReservationUtilization"               # Get RI utilization metrics
        ]
        # Cost Explorer API requires "*" resource - cannot be scoped to specific accounts
        Resource = "*"
      },
      {
        # AMAZON SES (SIMPLE EMAIL SERVICE) PERMISSIONS
        # Required to send cost analysis reports via email
        Effect = "Allow"
        Action = [
          "ses:SendEmail",     # Send formatted HTML emails with embedded content
          "ses:SendRawEmail"   # Send raw emails with attachments (CSV files)
        ]
        # SES permissions could be scoped to specific sender addresses, but "*" is simpler
        # In production, consider scoping to specific verified sender addresses
        Resource = "*"
      }
    ]
  })
}

# IAM Role Policy Attachment
# This resource attaches the custom policy to the Lambda execution role
# Without this attachment, the role would have no permissions beyond basic Lambda execution
resource "aws_iam_role_policy_attachment" "lambda_policy_attachment" {
  # Reference to the IAM role created above
  role = aws_iam_role.lambda_execution_role.name
  # ARN of the custom policy to attach to the role
  policy_arn = aws_iam_policy.lambda_policy.arn
}

# Docker Build and Push Resource
# This null_resource handles building the Lambda container image and pushing it to ECR
# It uses local-exec provisioner to run the build script on the machine running Terraform
resource "null_resource" "docker_build_push" {
  # Triggers determine when this resource should be recreated/re-executed
  # Any change to these files will trigger a rebuild and push of the container image
  triggers = {
    # Hash of Dockerfile - rebuild if Docker configuration changes
    dockerfile_hash = filemd5("${path.root}/../src/lambda/Dockerfile")
    # Hash of Python code - rebuild if Lambda function code changes
    python_hash = filemd5("${path.root}/../src/lambda/main.py")
    # Hash of requirements - rebuild if Python dependencies change
    requirements_hash = filemd5("${path.root}/../src/lambda/requirements.txt")
  }

  # Local-exec provisioner runs commands on the machine executing Terraform
  # This is used to build and push the Docker image since Terraform can't do this natively
  provisioner "local-exec" {
    # Path to the build script that handles Docker build and ECR push operations
    command = "${path.root}/../src/scripts/build.sh"
    # Environment variables passed to the build script
    environment = {
      # ECR repository URL where the image should be pushed
      ECR_REPOSITORY_URL = aws_ecr_repository.lambda_repo.repository_url
      # AWS region for ECR authentication and operations
      AWS_REGION = var.aws_region
      # Project name for image tagging and identification
      PROJECT_NAME = var.project_name
    }
  }

  # Ensure ECR repository exists before attempting to build and push
  depends_on = [aws_ecr_repository.lambda_repo]
}

# AWS Lambda Function Resource
# This is the main compute resource that runs the cost analytics Python code
# Lambda functions are serverless compute services that run code in response to events
resource "aws_lambda_function" "cost_analytics" {
  # Function name must be unique within the AWS account and region
  # This name is used for CloudWatch logs, monitoring, and invocation
  function_name = "${var.project_name}-lambda"
  
  # ARN of the IAM role that the Lambda function will assume during execution
  # This role determines what AWS services the function can access
  role = aws_iam_role.lambda_execution_role.arn
  
  # Package type determines how the function code is deployed
  # "Image" means we're using a container image from ECR (vs "Zip" for code packages)
  package_type = "Image"
  
  # URI pointing to the container image in ECR that contains our Python code
  # ":latest" tag means we always use the most recently pushed image
  image_uri = "${aws_ecr_repository.lambda_repo.repository_url}:latest"
  
  # Maximum execution time in seconds before Lambda terminates the function
  # Cost analysis can take time for large organizations, so we allow sufficient time
  timeout = var.lambda_timeout
  
  # Memory allocation in MB - also determines CPU allocation (more memory = more CPU)
  # Cost analysis with data processing and chart generation benefits from adequate memory
  memory_size = var.lambda_memory_size

  # Environment variables block passes configuration to the running Lambda function
  # These variables are accessible via os.environ in the Python code
  environment {
    # Map of environment variable names to values
    # Contains cost thresholds, email settings, and analysis parameters
    variables = var.environment_variables
  }

  # Dependencies ensure resources are created in the correct order
  # Lambda function cannot be created until these prerequisites exist
  depends_on = [
    null_resource.docker_build_push,                        # Container image must be built and pushed first
    aws_ecr_repository.lambda_repo,                         # ECR repository must exist to store the image
    aws_iam_role_policy_attachment.lambda_policy_attachment # IAM permissions must be attached to the role
  ]

  # Resource tags for cost allocation and resource management
  tags = {
    Name = "${var.project_name}-lambda-function"
  }
}
