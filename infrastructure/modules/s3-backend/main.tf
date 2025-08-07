# S3 Bucket for Terraform State Storage
# This bucket stores the Terraform state files securely with versioning and encryption
# State files contain sensitive information about your infrastructure, so security is critical
resource "aws_s3_bucket" "terraform_state" {
  # Bucket name must be globally unique across all AWS accounts
  # Using a descriptive name helps identify the bucket's purpose
  bucket = var.bucket_name

  # Resource tags for cost allocation, resource management, and compliance
  tags = {
    Name        = "${var.bucket_name}"     # Descriptive name for the bucket
    Environment = var.environment          # Environment designation (dev/staging/prod)
    Purpose     = "terraform-state"        # Clearly identifies this as a state storage bucket
  }
}

# S3 Bucket Versioning Configuration
# Versioning protects against accidental deletion or corruption of state files
# It maintains a history of all state file changes for rollback capability
resource "aws_s3_bucket_versioning" "terraform_state" {
  # Reference to the S3 bucket created above
  bucket = aws_s3_bucket.terraform_state.id
  
  # Versioning configuration block
  versioning_configuration {
    # Enable versioning to keep multiple versions of state files
    # This allows rollback to previous infrastructure states if needed
    status = "Enabled"
  }
}

# S3 Bucket Server-Side Encryption
# Encrypts all objects stored in the bucket to protect sensitive state data
# Uses AWS managed encryption keys (no additional cost)
resource "aws_s3_bucket_server_side_encryption_configuration" "terraform_state" {
  # Reference to the S3 bucket to encrypt
  bucket = aws_s3_bucket.terraform_state.id

  # Server-side encryption rule
  rule {
    # Default encryption settings for new objects
    apply_server_side_encryption_by_default {
      # AES256 encryption using AWS managed keys (SSE-S3)
      # This is the most cost-effective encryption option
      sse_algorithm = "AES256"
    }
  }
}

# S3 Bucket Public Access Block
# Prevents any public access to the state bucket for security
# State files contain sensitive infrastructure information and should never be public
resource "aws_s3_bucket_public_access_block" "terraform_state" {
  # Reference to the S3 bucket to protect
  bucket = aws_s3_bucket.terraform_state.id

  # Block all forms of public access to ensure state files remain private
  block_public_acls       = true  # Block public ACLs on bucket and objects
  block_public_policy     = true  # Block public bucket policies
  ignore_public_acls      = true  # Ignore existing public ACLs
  restrict_public_buckets = true  # Restrict public bucket policies
}

# DynamoDB Table for Terraform State Locking
# Prevents multiple users from modifying infrastructure simultaneously
# State locking prevents corruption and ensures consistent infrastructure changes
resource "aws_dynamodb_table" "terraform_locks" {
  # Table name should be descriptive and relate to the state bucket
  name = "${var.bucket_name}-locks"
  
  # Pay-per-request billing is cost-effective for infrequent state operations
  # Alternative is provisioned capacity, but that has minimum costs
  billing_mode = "PAY_PER_REQUEST"
  
  # Hash key (partition key) for the table - Terraform requires "LockID"
  # This is the primary key that Terraform uses to identify lock records
  hash_key = "LockID"

  # Attribute definition for the hash key
  attribute {
    name = "LockID"  # Must match the hash_key name above
    type = "S"       # String type - Terraform generates string lock IDs
  }

  # Resource tags for cost allocation and resource management
  tags = {
    Name        = "${var.bucket_name}-locks"  # Descriptive name for the table
    Environment = var.environment             # Environment designation
    Purpose     = "terraform-state-locking"   # Clearly identifies the table's purpose
  }
}
