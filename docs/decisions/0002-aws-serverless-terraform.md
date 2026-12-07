# 0002 AWS serverless with Terraform

Status: accepted, 2026-12-07

## Context

The app must be reachable from a phone and run a scheduled data pipeline.
Learning cloud fundamentals is an explicit goal; the target roles work with
enterprise customers on AWS, GCP and Azure. Cost for a single user should be
near zero.

## Decision

- **AWS**, region `eu-central-1` (Frankfurt).
- Serverless only: Lambda (API and ingest), EventBridge Scheduler, S3,
  CloudFront, SSM Parameter Store, CloudWatch. No VPC, EC2, ECS or EKS.
- All infrastructure in **Terraform** under `infra/`, state in S3.
- Deploys from GitHub Actions via **OIDC** (no long-lived access keys).
- Access via IAM Identity Center; root user only for account bootstrap.
- A budget alarm guards cost.
- LLM access through both the Claude API and Amazon Bedrock, behind one
  interface.

## Alternatives

- GCP with Cloud Run: simpler developer experience, less common at enterprise
  customers.
- Azure: common in German corporations, less relevant for the target roles.
- AWS CDK instead of Terraform: nicer for developers, but AWS-only; Terraform
  transfers across clouds.
- Containers on ECS/Fargate: more to operate, needs networking; unnecessary at
  this scale.

## Consequences

Lambda cold starts and package size limits apply to the Python API. Static day
data is served from S3 + CloudFront, so the API stays small.
