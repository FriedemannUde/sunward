# AWS account setup

One-time bootstrap. Everything after this is Terraform.

## 1. Create the account (manual, owner only)

1. Sign up at <https://aws.amazon.com/>. Use a dedicated email address or alias
   for AWS only.
2. Choose the Basic support plan (free). New accounts currently get a free plan
   or starting credits; check the terms shown at sign-up.
3. Add a payment method and complete identity verification.

## 2. Secure the root user

1. Add MFA to the root user (passkey or authenticator app).
2. Do not create access keys for the root user.
3. From now on use the root user only for tasks that require it (billing
   settings, closing the account).

## 3. Cost guard

Billing and Cost Management → Budgets → create a monthly cost budget (for
example 10 USD) with email alerts at 50 %, 80 % and 100 %.

## 4. Day-to-day access (done together)

1. Enable IAM Identity Center in `eu-central-1`.
2. Create an admin user with MFA and the `AdministratorAccess` permission set.
3. Install tools: `brew install awscli terraform`.
4. `aws configure sso` → profile `sunward`; log in with `aws sso login --profile sunward`.
5. No long-lived access keys on the laptop; CI uses GitHub OIDC
   ([decision 0002](../decisions/0002-aws-serverless-terraform.md)).

## Concepts

- **Root user vs IAM identities:** root can do everything and cannot be
  restricted; daily work uses scoped identities.
- **IAM Identity Center (SSO):** short-lived credentials from a browser login
  instead of static keys.
- **Region:** where resources live; `eu-central-1` keeps data in Germany.
