# Security Policy

SecureShip is a portfolio project that demonstrates a security-gated delivery
pipeline. It is not a production service and it stores no real data.

## Reporting a vulnerability

Please do not publish the details of a security problem. Open an issue that
says only that you have found one, and the maintainer will arrange a private
way to share the details.

## Scope

- The FastAPI application in `app/`
- The container image built from `Dockerfile`
- The GitHub Actions workflows in `.github/workflows/`

The Terraform configuration in `infrastructure/terraform/` is a scanning
example only. It is never applied and no cloud resources exist.

## What this project does not protect against

See [Security limitations](README.md#security-limitations) in the README.
