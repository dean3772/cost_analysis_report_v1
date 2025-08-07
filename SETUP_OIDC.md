# GitHub Actions OIDC Setup Guide

This guide explains how to set up secure GitHub Actions authentication using OIDC (OpenID Connect) instead of long-lived AWS access keys.

## Why OIDC Instead of Access Keys?

**Security Benefits:**
- No long-lived credentials stored in GitHub
- Temporary credentials issued per workflow run
- Fine-grained permissions with IAM roles
- Automatic credential rotation
- Audit trail through CloudTrail

## Setup Steps

### 1. Create OIDC Identity Provider in AWS

```bash
# Using AWS CLI
aws iam create-open-id-connect-provider \
    --url https://token.actions.githubusercontent.com \
    --client-id-list sts.amazonaws.com \
    --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

### 2. Create IAM Role for GitHub Actions

Create file: `github-actions-role.json`
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:YOUR_GITHUB_USERNAME/YOUR_REPO_NAME:*"
        }
      }
    }
  ]
}
```

Create the role:
```bash
aws iam create-role \
    --role-name GitHubActions-CostAnalytics \
    --assume-role-policy-document file://github-actions-role.json
```

### 3. Attach Required Policies

```bash
# ECR permissions
aws iam attach-role-policy \
    --role-name GitHubActions-CostAnalytics \
    --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser

# Lambda and general deployment permissions
aws iam put-role-policy \
    --role-name GitHubActions-CostAnalytics \
    --policy-name DeploymentPolicy \
    --policy-document '{
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Action": [
            "lambda:*",
            "iam:*",
            "cloudwatch:*",
            "events:*",
            "s3:*",
            "dynamodb:*",
            "ses:*",
            "organizations:*",
            "ce:*"
          ],
          "Resource": "*"
        }
      ]
    }'
```

### 4. Configure GitHub Repository Secrets

In your GitHub repository, go to Settings > Secrets and variables > Actions:

Add this secret:
- `AWS_ROLE_ARN`: `arn:aws:iam::YOUR_ACCOUNT_ID:role/GitHubActions-CostAnalytics`

### 5. Update Your Values

Replace these placeholders in the setup:
- `YOUR_ACCOUNT_ID`: Your AWS account ID (12-digit number)
- `YOUR_GITHUB_USERNAME`: Your GitHub username or organization
- `YOUR_REPO_NAME`: Your repository name

## Verification

After setup, your GitHub Actions will:
1. Request temporary credentials from AWS STS
2. Use those credentials for the duration of the workflow
3. Credentials automatically expire after the workflow completes

## Troubleshooting

**Common Issues:**
- **Role assumption fails**: Check the trust policy conditions match your repository
- **Permission denied**: Ensure the role has sufficient policies attached
- **OIDC provider not found**: Verify the identity provider was created correctly

**Debugging:**
```bash
# Check if OIDC provider exists
aws iam list-open-id-connect-providers

# Check role trust policy
aws iam get-role --role-name GitHubActions-CostAnalytics

# Check attached policies
aws iam list-attached-role-policies --role-name GitHubActions-CostAnalytics
```

## Security Best Practices

1. **Least Privilege**: Only grant permissions needed for deployment
2. **Repository Restrictions**: Limit role assumption to specific repositories
3. **Branch Restrictions**: Consider limiting to main/production branches
4. **Regular Audits**: Review CloudTrail logs for role usage
5. **Policy Updates**: Keep IAM policies minimal and up-to-date

This OIDC setup provides secure authentication for your CI/CD pipeline.
