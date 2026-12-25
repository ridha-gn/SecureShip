# Demonstration scenarios

These scenarios show the pipeline allowing a safe change, blocking unsafe
ones, and allowing them again after a fix.

Everything insecure here is **synthetic**. The "API key" is a random string
that belongs to no service. The vulnerable endpoint is never registered in
the application, so it cannot be called. The Terraform is never applied.

## Scenario 1: a secure change is deployed

1. Open a pull request with a normal change.
2. All six checks pass and the **Security Gate** job reports `PASSED`.
3. Merge the pull request. The pipeline runs again on `main`.
4. The publish job pushes and signs the scanned image, and the verify job checks the signature.
5. Deploy the signed image. Today this is started by hand in Render; the automatic deploy job is [not switched on yet](DEPLOYMENT.md).
6. Open `/info` on the live site to confirm `commit_sha`.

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

### 2d. Cross-site scripting (OWASP ZAP)

Branch `demo/reflected-xss` adds `/api/v1/search`, which returns the caller's
text inside an HTML page without escaping it.

- **Tests and lint** and **SAST (Semgrep)** pass. The code does not match a known insecure pattern.
- **Dynamic test (OWASP ZAP)** fails with `Cross Site Scripting (Reflected)`, risk High.
- **Security Gate** reports `BLOCKED`.

This is the case for testing an application while it runs: no static check in
this pipeline saw the flaw.

## Scenario 3: remediation

| Case | Fix |
|---|---|
| Leaked credential | Read the key from an environment variable. Then **rewrite the branch** so the commit containing the key no longer exists, and force-push |
| Command injection | Remove the shell command. Accept only a public IP address and open a TCP connection with the standard library |
| Public bucket | Set the four public access block settings back to `true`. Give read access to named partner AWS accounts instead |
| Cross-site scripting | Return JSON instead of HTML, so a browser never treats the text as markup |

After the fix is pushed, the checks pass and the gate reports `PASSED`.

### Why the secret needs more than a new commit

Gitleaks scans the whole history of the branch. If the key is removed in a second commit,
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

## What happened in this repository

These are the real pull requests and runs. The finding text is copied from
the job logs.

| Case | Pull request | Blocked run | Finding | Passing run after the fix | Outcome |
|---|---|---|---|---|---|
| 2a | [#1](https://github.com/ridha-gn/SecureShip/pull/1) | [run 9](https://github.com/ridha-gn/SecureShip/actions/runs/51664356957) | Gitleaks `generic-api-key` in `app/payment_client.py`, line 10. Value shown as `REDACTED` | [run 15](https://github.com/ridha-gn/SecureShip/actions/runs/51665995017) | Closed without merging |
| 2b | [#2](https://github.com/ridha-gn/SecureShip/pull/2) | [run 10](https://github.com/ridha-gn/SecureShip/actions/runs/51664362332) | Semgrep `subprocess-shell-true` (Blocking) in `app/routes/diagnostics.py`, line 19. Ruff `S602` on the same line | [run 14](https://github.com/ridha-gn/SecureShip/actions/runs/51665975268) | Closed without merging |
| 2c | [#3](https://github.com/ridha-gn/SecureShip/pull/3) | [run 11](https://github.com/ridha-gn/SecureShip/actions/runs/51664370328) | Checkov `CKV_AWS_53`, `CKV_AWS_54`, `CKV_AWS_55`, `CKV_AWS_56`, `CKV2_AWS_6`: 31 passed, 5 failed | [run 12](https://github.com/ridha-gn/SecureShip/actions/runs/51665813784) | Merged, then deployed |
| 2d | [#8](https://github.com/ridha-gn/SecureShip/pull/8) | [run 51804796668](https://github.com/ridha-gn/SecureShip/actions/runs/51804796668) | ZAP `Cross Site Scripting (Reflected)`, High, on `/api/v1/search` | [run 51805223675](https://github.com/ridha-gn/SecureShip/actions/runs/51805223675) | Closed without merging |

While a pull request was blocked, GitHub refused to merge it:

```text
X Pull request ridha-gn/SecureShip#1 is not mergeable: the base branch policy prohibits the merge.
```

After #3 was merged, [run 16](https://github.com/ridha-gn/SecureShip/actions/runs/51666769425) passed on
`main` and published the scanned image. The live `/info` endpoint then
reported that commit, `91f38cc`.

### What went wrong, and what it taught

- **One leak failed every pull request.** The first runs of #2 and #3
  (runs 5 and 6) also failed secret detection. Gitleaks was scanning every
  branch, so it found the key on the other demo branch.
  [#4](https://github.com/ridha-gn/SecureShip/pull/4) scoped the scan to the history of the change under test.
- **The fix for #2 failed once.** Run 13 failed on a lint finding in the new
  test file. The gate applies to fixes as well, and the next push passed.
- **ZAP first blocked #8 for the wrong reason.** Its default API policy leaves
  out cross-site scripting, so [the first run](https://github.com/ridha-gn/SecureShip/actions/runs/51804304130)
  reported only a weak Content-Security-Policy. [#9](https://github.com/ridha-gn/SecureShip/pull/9) turned on the
  full rule set. A red result still has to be read: the right verdict can hide
  a missing check.
