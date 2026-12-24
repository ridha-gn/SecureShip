# Security Policy

SecureShip is a portfolio project that demonstrates a security-gated delivery
pipeline. It is not a production service and it stores no real data.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's
**Report a vulnerability** button on the repository's Security tab, which
opens a private advisory visible only to the maintainer.

## Scope

- The FastAPI application in `app/`
- The container image built from `Dockerfile`
- The GitHub Actions workflow in `.github/workflows/`

The Terraform configuration in `infrastructure/terraform/` is a scanning
example only. It is never applied and no cloud resources exist.

## What this project does not protect against

See [Security limitations](README.md#security-limitations) in the README.
