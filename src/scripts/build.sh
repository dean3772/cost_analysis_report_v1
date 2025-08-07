#!/bin/bash

# AWS Cost Analytics - Docker Build and Push Script
# 
# This script automates the process of building and pushing the Lambda container image to ECR.
# It performs the following operations:
# 1. Validates that required tools (Docker, AWS CLI) are installed
# 2. Authenticates with Amazon ECR using AWS CLI credentials
# 3. Builds the Docker image from the Lambda source code
# 4. Tags the image appropriately for ECR
# 5. Pushes the image to the ECR repository
#
# The script is designed to be run both locally for development and in CI/CD pipelines.
# It uses environment variables for configuration to support different environments.

# Exit immediately if any command fails - this ensures we don't continue with a broken build
set -e

# Script Configuration - Environment Variables with Defaults
# These can be overridden by setting environment variables before running the script
PROJECT_NAME=${PROJECT_NAME:-"aws-cost-analytics"}  # Name used for Docker image tagging
AWS_REGION=${AWS_REGION:-"eu-west-1"}              # AWS region where ECR repository exists
ECR_REPOSITORY_URL=${ECR_REPOSITORY_URL}            # Full ECR repository URL (required, no default)

# ANSI Color Codes for Enhanced Output Readability
# These make it easier to distinguish between different types of log messages
RED='\033[0;31m'      # Error messages
GREEN='\033[0;32m'    # Success/info messages
YELLOW='\033[1;33m'   # Warning messages
NC='\033[0m'          # No Color (reset)

# Logging Functions - Standardized Output with Color Coding
# These functions provide consistent, colored output for different message types

# Log informational messages (general progress updates)
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

# Log warning messages (non-fatal issues that should be noted)
log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Log error messages (fatal issues that will cause script failure)
log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Validate prerequisites
validate_prerequisites() {
    log_info "Validating prerequisites..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed or not in PATH"
        exit 1
    fi
    
    if [ -z "$ECR_REPOSITORY_URL" ]; then
        log_error "ECR_REPOSITORY_URL environment variable is not set"
        exit 1
    fi
    
    log_info "Prerequisites validated successfully"
}

# Login to ECR
ecr_login() {
    log_info "Logging in to Amazon ECR..."
    
    aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REPOSITORY_URL
    
    if [ $? -eq 0 ]; then
        log_info "ECR login successful"
    else
        log_error "ECR login failed"
        exit 1
    fi
}

# Build Docker image
build_image() {
    log_info "Building Docker image..."
    
    # Get the directory where this script is located
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    LAMBDA_DIR="$(dirname "$SCRIPT_DIR")/lambda"
    
    cd "$LAMBDA_DIR"
    
    docker build -t $PROJECT_NAME:latest .
    
    if [ $? -eq 0 ]; then
        log_info "Docker image built successfully"
    else
        log_error "Docker build failed"
        exit 1
    fi
}

# Tag and push image
push_image() {
    log_info "Tagging and pushing image to ECR..."
    
    # Tag the image
    docker tag $PROJECT_NAME:latest $ECR_REPOSITORY_URL:latest
    
    # Push the image
    docker push $ECR_REPOSITORY_URL:latest
    
    if [ $? -eq 0 ]; then
        log_info "Image pushed successfully to $ECR_REPOSITORY_URL:latest"
    else
        log_error "Image push failed"
        exit 1
    fi
}

# Main execution
main() {
    log_info "Starting AWS Cost Analytics Lambda build process..."
    
    validate_prerequisites
    ecr_login
    build_image
    push_image
    
    log_info "Build process completed successfully!"
    log_info "Image available at: $ECR_REPOSITORY_URL:latest"
}

# Run main function
main "$@"
