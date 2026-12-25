# Study guide

How each part of SecureShip works, why it exists, how it connects to the
rest, and what an interviewer might ask. Short answers are included so you
can check yourself.

---

## 1. The big idea: shift left, and make the gate mandatory

**What:** security checks run automatically on every change, before
deployment, and deployment is impossible when they fail.

**Why:** a vulnerability found in a pull request costs minutes to fix. The
same vulnerability found in production costs an incident. And a check that
only writes a report is advice; a check that blocks the release is a control.

**How it connects:** six checks → one `Security Gate` job → `publish` and sign
(needs the gate) → `verify` → `deploy` (needs both).

**Interview questions**

- *What does "shift left" mean?* Moving security checks earlier in the delivery process, toward the developer, where fixing is cheapest.
- *What is the difference between CI, continuous delivery and continuous deployment?* CI builds and tests every change. Delivery keeps every change releasable with a manual release step. Deployment releases automatically. This project is at continuous delivery today: every merge to `main` produces a signed image, and a person starts the deployment. The job for continuous deployment is written but not switched on yet.
- *How do you stop people from bypassing the pipeline?* Branch protection requires the gate; the hosting platform has no auto-deploy; the deploy secret is limited to the `main` environment.

---

## 2. The FastAPI application

**What:** a small REST API that stores security findings in memory.

**Why:** the pipeline needs something real to build, scan and deploy. It is
deliberately small so the focus stays on the pipeline.

**How it works**

- `create_app()` in `app/main.py` is an **application factory**: tests build a fresh app with their own settings and an empty store.
- **Pydantic** models in `app/schemas/` validate input. `extra="forbid"` rejects unknown fields; enums restrict `severity`; a regular expression checks `cve_id`.
- `app/errors.py` gives every error one JSON shape and never returns a stack trace.
- `app/dependencies.py` protects write endpoints with an API key compared using `secrets.compare_digest`.
- `app/middleware.py` adds security headers to every response.
- `/info` returns the commit the image was built from. The pipeline uses it to verify the deployment.

**Interview questions**

- *Why compare the API key with `compare_digest` instead of `==`?* `==` stops at the first different character, so response time leaks how much of the key is correct (a timing attack). `compare_digest` takes the same time regardless.
- *Why return 422 and not 400 for bad input?* 422 means the request was understood but its content is invalid. It is FastAPI's convention for validation errors.
- *Why is the write API disabled when no key is set?* Secure by default: a missing configuration must fail closed, not open.
- *Where does the API key live?* Only in the environment of the running container (Render). Never in the repository or the image.
- *What do the security headers do?* `X-Content-Type-Options: nosniff` stops MIME sniffing; `X-Frame-Options: DENY` stops clickjacking; `Strict-Transport-Security` forces HTTPS; `Content-Security-Policy` restricts what a browser may load.

---

## 3. Tests

**What:** 48 Pytest tests using FastAPI's `TestClient`, with a 90% coverage threshold.

**Why:** scanners find known bad patterns. Only tests prove that *this*
application's security behaviour (authentication, validation, error
handling) works. Several tests are security tests: a 500 error must not leak
its message, validation errors must not echo input, writes need a key.

**Interview questions**

- *What is a fixture?* A reusable piece of test setup that Pytest injects by name, such as `client` or `auth`.
- *Is 100% coverage proof of quality?* No. Coverage shows which lines ran, not that the assertions are meaningful.

---

## 4. The Dockerfile

**What:** a two-stage build producing a small image that runs as a non-root user.

**How it works**

- **Alpine base image pinned by digest** (`python:3.14-alpine@sha256:...`). A tag can be moved to different content; a digest cannot.
- `apk upgrade` applies the security fixes Alpine published after the base image was built.
- **Stage 1 (builder)** installs dependencies into a virtual environment with `pip install --require-hashes`.
- **Stage 2 (runtime)** copies only the virtual environment and `app/`. pip is uninstalled.
- A dedicated user (UID 10001) runs the process. Files are owned by root, so the process cannot modify its own code.
- `.dockerignore` denies everything, then allows only `app/` and `requirements.txt`.
- `HEALTHCHECK` calls `/health` using Python's standard library, so curl is not installed.
- `exec uvicorn` makes uvicorn PID 1 so it receives `SIGTERM` and shuts down cleanly.

**Interview questions**

- *Why not run as root in a container?* If the process is compromised, root inside the container makes escaping to the host and tampering with the filesystem much easier. Least privilege limits the damage.
- *Why a multi-stage build?* Build tools stay in the first stage. The final image is smaller and has less to attack.
- *Tag versus digest?* A tag is a movable label. A digest is a hash of the content, so it always identifies the same image.
- *What does `--require-hashes` protect against?* A package being replaced or tampered with on the index or in transit: pip refuses any file whose hash differs from the lock file.
- *You uninstall pip in the final image. Is it really gone?* It is gone from the running filesystem. Its files still exist in the base image's earlier layers. Only a base image built without pip removes it completely.

---

## 5. Semgrep (SAST)

**What:** static analysis. It reads the source code, without running it, and
matches patterns that describe insecure code.

**How it works:** rules are YAML. A pattern such as
`subprocess.run(..., shell=True, ...)` matches code structure, not text, so
spacing and argument order do not matter. Community packs (`p/python`,
`p/owasp-top-ten`) cover common issues; `security/semgrep/secureship.yaml`
adds four project rules. `--error` makes Semgrep exit 1 on findings, which
fails the job.

**Rule testing:** `security/semgrep/secureship.py` marks lines with
`# ruleid:` (must match) and `# ok:` (must not match). `semgrep test` checks
both. While writing these rules the test caught a false positive: the
logging rule also matched `secrets.compare_digest(...)`.

**Interview questions**

- *SAST versus DAST?* SAST analyses source code without running it. DAST attacks the running application from outside. They find different problems.
- *What is a false positive, and how do you handle one?* A finding that is not a real problem. First improve the rule or the code; suppress only with a written reason.
- *What can SAST not find?* Business-logic flaws, missing authorisation decisions, and problems that only appear at runtime or in configuration.

---

## 6. Gitleaks (secret detection)

**What:** searches every commit for credentials using regular expressions and
entropy (how random a string looks).

**How it works:** `fetch-depth: 0` clones the full history. `gitleaks git
--log-opts=HEAD` walks the diff of every commit that leads to the commit
being tested. `--redact` keeps the value out of logs. The binary
is downloaded at a pinned version and verified against a SHA-256 checksum
before it runs.

**Interview questions**

- *A developer committed a key and deleted it in the next commit. Is that enough?* No. It is still in the history. Revoke and rotate it first, then remove it from history.
- *What is entropy in this context?* A measure of randomness. Real keys are high-entropy strings, which helps separate them from ordinary words.
- *Why scope the scan to `HEAD` instead of all branches?* By default Gitleaks scans every branch. In this project that made one branch's leaked key fail every other pull request and `main`. A gate should judge the change in front of it.
- *How do you prevent secrets reaching the repository at all?* Pre-commit hooks, push protection on the Git host, and keeping secrets in a secret manager or environment variables.

---

## 7. Checkov and Terraform (IaC security)

**What:** Terraform describes infrastructure as code. Checkov reads that code
and checks it against security policies before anything is created.

**The example:** an S3 bucket with KMS encryption and key rotation, all four
public access block settings, versioning, access logging, a lifecycle rule,
ACLs disabled, and a policy that denies non-TLS requests.

**How it works:** Checkov parses the `.tf` files into a graph of resources
and runs checks such as `CKV_AWS_53` against them. No AWS credentials are
needed. `terraform validate` runs first to prove the code is valid.

**Interview questions**

- *Why scan IaC instead of the real cloud account?* It catches the mistake before the resource exists. Scanning the account (CSPM) catches drift afterwards. Mature teams do both.
- *What do the four public access block settings do?* `block_public_acls` rejects new public ACLs; `ignore_public_acls` ignores existing ones; `block_public_policy` rejects public bucket policies; `restrict_public_buckets` limits access to a bucket that has a public policy.
- *SSE-S3 versus SSE-KMS?* SSE-S3 uses keys AWS manages entirely. SSE-KMS uses a key you control, with its own access policy, audit trail and the option to disable it.
- *How do you handle a check that does not apply?* An inline `#checkov:skip=ID:reason` beside the resource, so the exception is reviewed in the pull request.

---

## 8. Trivy (container scanning)

**What:** lists every operating system and language package in the image and
compares versions with vulnerability databases.

**How it works:** the first run records every finding as SARIF and never
fails. The second run is the gate: `HIGH,CRITICAL`, `ignore-unfixed`,
`exit-code 1`.

**Real findings from this project** (Trivy 0.77, measured 2026-12-24):

| Base image | Known vulnerabilities | HIGH | With a fix available |
|---|---|---|---|
| `python:3.14-slim` (Debian 13) | 217 | 54 | 3 |
| `python:3.14-alpine` (Alpine 3.25) | 16 | 5 | 16 |

- The project started on the Debian slim image. It passed the gate, but only because almost none of its 217 known issues had a fix. Moving to Alpine removed most of them, and every remaining one could be fixed with `apk upgrade`.
- Trivy also reported a `HIGH` CVE in a library bundled inside pip. The fix was to remove pip from the runtime image, not to add an ignore rule.
- A workflow variable named `TRIVY_IGNORE_UNFIXED` silently filtered the "full" report too, because Trivy reads every `TRIVY_*` environment variable as configuration. The variables were renamed.

**Interview questions**

- *What is a CVE? What is CVSS?* A CVE is a public identifier for a specific vulnerability. CVSS is a 0 to 10 score of its severity.
- *Why ignore unfixed vulnerabilities in the gate?* A gate should fail only when someone can act. Unfixed issues are still reported.
- *The image passed yesterday and fails today with no code change. Why?* A new CVE was published. This is why `weekly-scan.yml` rescans the live image every Monday.
- *How do you reduce image vulnerabilities?* Smaller base images, fewer packages, regular rebuilds, removing build tools.
- *`apk upgrade` makes builds less reproducible. Why accept that?* Two builds on different days can contain different patch versions. That is a deliberate trade: shipping published security fixes matters more here than bit-for-bit reproducibility, and the SBOM records exactly what each build contains.

---

## 9. Syft and the SBOM

**What:** a Software Bill of Materials is a machine-readable list of every
component in the image. Syft generates it in CycloneDX JSON.

**Why:** when the next Log4Shell-style vulnerability is announced, you can
search your SBOMs to learn within minutes which builds contain the affected
package.

**Interview questions**

- *CycloneDX versus SPDX?* Two SBOM standards. CycloneDX comes from OWASP and is security-focused; SPDX comes from the Linux Foundation and began with licence compliance.
- *SBOM versus vulnerability scan?* The SBOM is the inventory (what is inside). The scan is a judgement about that inventory at one moment. The SBOM stays useful as new vulnerabilities appear.
- *Does this project sign the image or the SBOM?* Both. See section 11.

---

## 10. OWASP ZAP (DAST)

**What:** dynamic testing. ZAP attacks the application while it runs, from
the outside, the way an attacker would.

**How it works:** the job starts the container that was just built, creates
two real findings, and gives ZAP the OpenAPI document with valid example
values. ZAP then sends thousands of altered requests: scripts, SQL, shell
commands, file paths. It looks at the responses for signs that an attack
worked. Medium risk or higher blocks.

**Three gaps found while building it**

| Gap | How it showed | Fix |
|---|---|---|
| ZAP invented invalid values, so every write was rejected | The job checks for successful writes and failed | Give ZAP valid examples and real IDs |
| The default API policy has no cross-site scripting rule | Demo #8 was blocked, but not for its XSS | Pass a rules file, which turns on every active rule |
| `| tee` can hide a crash | Found while reviewing the change | `shell: bash`, which turns on `pipefail` |

**Interview questions**

- *Why DAST if you already have SAST?* The reflected XSS in #8 passed the tests, Ruff and Semgrep. Only ZAP found it, because it looked at the real response.
- *How do you know a clean scan is not an empty scan?* Check that it did its work. This job fails unless ZAP created, updated and deleted a record and the key attack rules ran.
- *How do you test endpoints that need a login?* Give the scanner a credential made for that run only. Here it is a random key that exists only while the container runs.
- *Should DAST run against production?* An active scan writes data and sends attacks, so run it against a temporary copy. This job uses a container that is thrown away.

---

## 11. Signing, provenance and verification

**What:** every published image carries a signature, a statement of how it
was built (provenance) and a signed SBOM.

**Why:** a registry only stores images. If someone gets write access to it,
they can replace one. A signature lets anyone check that an image really came
from this pipeline.

**How it works (keyless signing)**

1. GitHub gives the job a short-lived identity token (OIDC). It says which repository, workflow, branch and commit is running.
2. Sigstore's certificate authority, Fulcio, checks the token and issues a certificate valid for about ten minutes.
3. Cosign signs the image digest, and the signature goes into Rekor, a public log that nobody can edit.
4. The `verify` job checks the signature **and** the identity in the certificate.

**Interview questions**

- *What does a signature prove, and what does it not?* It proves who published the image and that it has not changed. It does not prove the image is safe. The scans do that job.
- *Why is a valid signature not enough?* Anyone can sign any image. You must also check the identity: this workflow, on `main`, for this commit.
- *Why keyless?* A long-lived private key must be stored, protected and rotated, and can leak. Here the key exists for one job.
- *What is SLSA?* A framework with levels for how trustworthy a build process is. Provenance is its core document: what was built, from which source, by which builder.
- *What was tested?* A signed image passes. An unsigned image, a wrong workflow and a wrong commit are all rejected.
- *What is still missing?* Render does not check signatures. On Kubernetes, an admission controller such as Kyverno or the Sigstore policy controller would refuse to start an unsigned image.

---

## 12. GitHub Actions and pipeline hardening

**What:** the workflow in `.github/workflows/pipeline.yml`.

**How it works**

- `on:` triggers on pull requests to `main` and pushes to `main`.
- Jobs without `needs` run in parallel. `dast` needs the image. `gate` needs all six.
- `if: always()` on the gate makes it run even when a dependency failed.
- **Actions pinned to commit SHAs.** A tag such as `v4` can be moved to malicious code; a SHA cannot.
- **`permissions: contents: read`** at the top. Jobs request extra permissions individually.
- **`persist-credentials: false`** on checkout so the token is not left in the Git configuration.
- Untrusted values reach scripts through `env:`, never by placing `${{ }}` inside a `run:` script, which prevents script injection.

**Interview questions**

- *Why pin actions by SHA?* A compromised action runs with access to your code and secrets. Pinning means a moved tag cannot change what you run.
- *What is `GITHUB_TOKEN`?* A short-lived token created for each run. Its permissions are whatever the workflow declares.
- *Secrets versus variables?* Secrets are encrypted and masked in logs. Variables are plain configuration.
- *What is SARIF?* A standard JSON format for static analysis results. GitHub displays it in the Security tab.

---

## 13. Deployment and "scan what you ship"

**What:** the publish job pushes the scanned image to GHCR. The deploy job
asks Render to run it by digest, then checks the live `/info` endpoint. The
deploy job is written but not switched on yet, so today the deployment is
started by hand.

**Why not let Render build from the repository?** Then the image in
production would be a different build from the one that was scanned.
Deploying the scanned image by digest closes that gap.

**Interview questions**

- *How do you know the deployed image is the scanned one?* The scan job records the image ID; the publish job verifies it before pushing; Render pulls by digest; `/info` reports the commit.
- *What is a deploy hook, and what is its risk?* A secret URL that triggers a deployment. Anyone with the URL can trigger one, so it is stored as an environment secret and can be regenerated.
- *What would you add for production?* Signature checks on the host itself, a staging environment, automatic rollback, and short-lived credentials instead of a static hook.

---

## Sixty-second summary for an interview

> SecureShip is a CI/CD pipeline I built where deployment is impossible
> unless six checks pass: tests, Semgrep for the source code, Gitleaks for
> secrets in the Git history, Checkov for Terraform and the Dockerfile, Trivy
> for the container image, and OWASP ZAP, which attacks the running
> application. They feed a single gate job that branch protection requires.
> On `main`, the exact image that was scanned is published and signed with
> Cosign, with build provenance and an SBOM, and a separate job verifies all
> of it. The live image is rescanned every week. I demonstrated four blocked
> releases: a leaked key, a command injection, a public S3 bucket, and a
> cross-site scripting flaw that only the dynamic test caught.
