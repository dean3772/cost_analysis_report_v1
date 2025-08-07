# S3 Backend Module

This Terraform module creates and manages the S3 bucket and DynamoDB table required for Terraform remote state management.

## Purpose

The S3 Backend module is responsible for:
- Creating an S3 bucket to store Terraform state files
- Setting up bucket versioning and encryption for state protection
- Creating a DynamoDB table for state locking to prevent concurrent modifications
- Configuring proper access controls and security settings

## Architecture

```
┌─────────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│    S3 Bucket        │    │  DynamoDB Table  │    │ Terraform State │
│                     │    │                  │    │                 │
│ - State storage     │◄───┤ - State locking  │◄───┤ - Version ctrl  │
│ - Versioning        │    │ - Concurrency    │    │ - Team collab   │
│ - Encryption        │    │ - Consistency    │    │ - Rollback      │
└─────────────────────┘    └──────────────────┘    └─────────────────┘
```

## Resources Created

### S3 Bucket
- **Purpose**: Stores Terraform state files securely
- **Naming**: Uses provided bucket_name variable
- **Versioning**: Enabled to track state file changes
- **Encryption**: Server-side encryption with AWS managed keys
- **Public Access**: Completely blocked for security

### S3 Bucket Versioning
- **Status**: Enabled
- **Purpose**: Maintains history of state file changes
- **Benefit**: Allows rollback to previous state versions

### S3 Bucket Encryption
- **Algorithm**: AES256 server-side encryption
- **Key Management**: AWS managed keys (no additional cost)
- **Scope**: All objects in the bucket

### S3 Public Access Block
- **Block Public ACLs**: Yes
- **Ignore Public ACLs**: Yes
- **Block Public Policy**: Yes
- **Restrict Public Buckets**: Yes

### DynamoDB Table
- **Purpose**: Provides state locking mechanism
- **Hash Key**: LockID (string)
- **Billing Mode**: Pay-per-request (cost-effective for infrequent access)
- **Encryption**: Enabled with AWS managed keys

## Input Variables

| Variable | Type | Description | Default |
|----------|------|-------------|---------|
| `bucket_name` | string | Name for the S3 state bucket | Required |
| `environment` | string | Environment designation | Required |

## Outputs

| Output | Description |
|--------|-------------|
| `s3_bucket_name` | Name of the created S3 bucket |
| `s3_bucket_arn` | ARN of the created S3 bucket |
| `dynamodb_table_name` | Name of the created DynamoDB table |
| `dynamodb_table_arn` | ARN of the created DynamoDB table |

## Security Considerations

### S3 Bucket Security
- All public access is blocked by default
- Server-side encryption protects state files at rest
- Versioning provides protection against accidental deletion
- Bucket policy can be added for additional access control

### DynamoDB Security
- Encryption at rest using AWS managed keys
- Access controlled through IAM policies
- No public endpoints or internet access

### State File Protection
- State files may contain sensitive information
- Encryption ensures data protection
- Versioning allows recovery from corruption
- Locking prevents concurrent modifications

## Usage Example

```hcl
module "s3_backend" {
  source = "./modules/s3-backend"
  
  bucket_name = "my-terraform-state-bucket"
  environment = "production"
}
```

## Backend Configuration

After creating the backend resources, configure your Terraform backend:

```hcl
terraform {
  backend "s3" {
    bucket         = "my-terraform-state-bucket"
    key            = "path/to/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "terraform-state-lock"
    encrypt        = true
  }
}
```

## Setup Process

### Initial Setup
1. **First Run**: Apply this module to create backend resources
2. **Configure Backend**: Add backend configuration to your Terraform files
3. **Initialize**: Run `terraform init` to migrate state to S3
4. **Verify**: Confirm state is stored in S3 and locking works

### Migration from Local State
If you have existing local state:
1. Create backend resources using this module
2. Add backend configuration to your existing Terraform
3. Run `terraform init` and confirm migration
4. Verify state is now in S3

## Troubleshooting

### Common Issues

**Bucket Already Exists**
- S3 bucket names are globally unique
- Choose a different bucket name
- Check if bucket exists in another region or account

**DynamoDB Table Creation Fails**
- Verify AWS permissions for DynamoDB operations
- Check if table name conflicts with existing table
- Ensure region supports DynamoDB

**State Locking Issues**
- Verify DynamoDB table exists and is accessible
- Check IAM permissions for DynamoDB operations
- Ensure table has correct hash key (LockID)

**Permission Errors**
- Verify AWS credentials have necessary permissions
- Check S3 and DynamoDB IAM policies
- Ensure cross-account access is configured if needed

### Required IAM Permissions

For the user/role creating these resources:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket",
        "s3:PutBucketVersioning",
        "s3:PutBucketEncryption",
        "s3:PutBucketPublicAccessBlock",
        "s3:GetBucketLocation"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:CreateTable",
        "dynamodb:DescribeTable",
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:DeleteItem"
      ],
      "Resource": "*"
    }
  ]
}
```

### Best Practices

**Bucket Naming**
- Use descriptive, unique names
- Include environment or project identifiers
- Follow AWS S3 naming conventions
- Avoid special characters that might cause issues

**State Management**
- Regularly backup state files
- Monitor state file size and complexity
- Use separate state files for different environments
- Document state file locations and purposes

**Security**
- Regularly review bucket and table access
- Monitor CloudTrail logs for state access
- Consider additional encryption with customer-managed keys
- Implement least-privilege access policies

**Cost Optimization**
- DynamoDB pay-per-request is cost-effective for low usage
- S3 standard storage is appropriate for frequently accessed state
- Monitor costs and adjust storage class if needed
- Clean up old state file versions periodically
