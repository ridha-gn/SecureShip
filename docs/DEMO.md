# Demonstration scenarios

Three scenarios show the pipeline allowing a safe change, blocking unsafe
ones, and allowing them again after a fix.

Everything insecure here is **synthetic**. The "API key" is a random string
that belongs to no service. The vulnerable endpoint is never registered in
the application, so it cannot be called. The Terraform is never applied.

## Scenario 1: a secure change is deployed

1. Open a pull request with a normal change.
2. All five checks pass and the **Security Gate** job reports `PASSED`.
3. Merge the pull request. The pipeline runs again on `main`.
4. The deploy job pushes the scanned image, calls Render and waits.
5. The run summary shows the public URL serving the new commit. Open `/info` to confirm `commit_sha`.

## Scenario 2: insecure changes are blocked

Each case is its own branch and pull request, so each failure is isolated.

### 2a. A leaked credential (Gitleaks)

Branch `demo/leaked-secret` adds `app/payment_client.py` containing a
hard-coded `PAYMENT_API_KEY`.

- **Secret detection (Gitleaks)** fails with rule `generic-api-key`.
- The log shows the file and line. The value itself is redacted.
- **Security Gate** reports `BLOCKED`. The pull request cannot be merged and the deploy job does not run.

### 2b. A command injection (Semgrep)

Branch `demo/command-injection` adds `app/routes/diagnostics.py`, which
builds a shell command from a query parameter and runs it with `shell=True`.

- **SAST (Semgrep)** fails with rule `subprocess-shell-true`.
- **Tests and lint** also fails: Ruff's `S602` flags the same line. Two independent tools catching one mistake is defence in depth.
- **Security Gate** reports `BLOCKED`.

### 2c. A public storage bucket (Checkov)

Branch `demo/public-bucket` sets the four S3 public access block settings to
`false`.

- **IaC security (Checkov)** fails `CKV_AWS_53`, `CKV_AWS_54`, `CKV_AWS_55`, `CKV_AWS_56` and `CKV2_AWS_6`.
- **Security Gate** reports `BLOCKED`.

## Scenario 3: remediation

| Case | Fix |
|---|---|
| Leaked credential | Read the key from an environment variable. Then **rewrite the branch** so the commit containing the key no longer exists, and force-push |
| Command injection | Pass arguments as a list with no shell and validate the host, or remove the endpoint |
| Public bucket | Set the four public access block settings back to `true` |

After the fix is pushed, the checks pass and the gate reports `PASSED`.

### Why the secret needs more than a new commit

Gitleaks scans the whole history. If the key is removed in a second commit,
the first commit still contains it and the gate still fails. That is the
correct behaviour: the key is still readable by anyone who clones the
repository. In a real incident the order is:

1. **Revoke and rotate** the credential immediately. Assume it is compromised.
2. Remove it from the history.
3. Find out how it was committed and add a pre-commit check.

## Reproduce a failure locally

```bash
# Gitleaks: write a random, meaningless value to a temporary file and scan it.
# (The value is generated here because a literal key in this document would,
# correctly, fail the pipeline's own secret scan.)
printf 'PAYMENT_API_KEY = "%s"\n' "$(openssl rand -hex 20)" > /tmp/leak.py
gitleaks dir /tmp/leak.py --redact

# Checkov
sed 's/= true/= false/' infrastructure/terraform/main.tf > /tmp/main.tf
checkov -f /tmp/main.tf --framework terraform --compact
```

<!-- DEMO-LINKS -->
