# Demo video script

Narration for the demo video, scene by scene. The video is
4 minutes 42 seconds long, 1920x1080, with on-screen captions
and no voice track.

Each scene stays on screen long enough to read its narration at a calm pace
(about 2.3 words per second), so the text can be recorded over the video
without editing.

Everything shown is real: the screenshots are from runs in this repository,
the findings are copied from the job logs, and the code is the code from the
demo pull requests. The one exception is the API key, which is replaced by
asterisks on screen.

| # | Starts | Seconds | Scene |
|---|---|---|---|
| 1 | 0:00 | 8 | Title |
| 2 | 0:08 | 19.3 | The problem |
| 3 | 0:27 | 23.7 | Architecture: five checks |
| 4 | 0:51 | 17.2 | Architecture: the gate |
| 5 | 1:08 | 8.9 | Scenario 1: a safe change |
| 6 | 1:17 | 9.8 | 2a: a hard-coded API key |
| 7 | 1:26 | 8 | 2a: Gitleaks blocks it |
| 8 | 1:34 | 12.8 | 2a: the finding |
| 9 | 1:47 | 6.7 | 2b: a command injection |
| 10 | 1:54 | 8 | 2b: Semgrep blocks it |
| 11 | 2:02 | 9.8 | 2c: a public bucket |
| 12 | 2:12 | 9.8 | 2c: Checkov blocks it |
| 13 | 2:22 | 11.9 | The merge is refused |
| 14 | 2:33 | 19.3 | Fix: the secret |
| 15 | 2:53 | 10.6 | Fix: the injection |
| 16 | 3:03 | 6.7 | Fix: the bucket |
| 17 | 3:10 | 7.2 | Fixed and merged |
| 18 | 3:17 | 10.2 | Evidence |
| 19 | 3:27 | 20.6 | Deployed |
| 20 | 3:48 | 28.9 | What I learned |
| 21 | 4:17 | 17.6 | Limits and next steps |
| 22 | 4:35 | 7.6 | End |

## Narration

### 1. Title (0:00)

This is SecureShip: a CI/CD pipeline where nothing is deployed unless every security check passes.

### 2. The problem (0:08)

Many teams run security scanners in their pipeline. But often the results are only warnings, and the release goes out anyway. In SecureShip, the scan results are a hard gate. If one check fails, nothing is published and nothing is deployed.

### 3. Architecture: five checks (0:27)

Here is the design. Every push and every pull request starts five jobs in parallel on GitHub Actions: tests and lint, Semgrep for the source code, Gitleaks for secrets, Checkov for the Terraform, and a job that builds the Docker image, scans it with Trivy and writes an SBOM with Syft.

### 4. Architecture: the gate (0:51)

One job, the Security Gate, waits for all five. Only if every one succeeded is the scanned image pushed to the GitHub Container Registry. And only that exact image, identified by its digest, goes to Render.

### 5. Scenario 1: a safe change (1:08)

First, a safe change. All five checks are green, the gate opens, and the image is published.

### 6. 2a: a hard-coded API key (1:17)

Scenario two: a developer hard-codes an API key. The key here is a random string made for this demo.

### 7. 2a: Gitleaks blocks it (1:26)

Gitleaks finds it, the gate turns red, and the publish and deploy jobs are skipped.

### 8. 2a: the finding (1:34)

The log names the rule, the file and the line. The value itself is redacted, so the pipeline does not leak the secret a second time.

### 9. 2b: a command injection (1:47)

Next, a command injection. User input goes straight into a shell command.

### 10. 2b: Semgrep blocks it (1:54)

Semgrep blocks it, and so does the linter: two independent tools catch the same mistake.

### 11. 2c: a public bucket (2:02)

Third, infrastructure. Someone turns off the public access block of an S3 bucket to share files with a partner.

### 12. 2c: Checkov blocks it (2:12)

Checkov fails five checks, and the gate blocks again. The Terraform is never applied, so no real bucket exists.

### 13. The merge is refused (2:22)

The gate is a required check on the main branch, for administrators too. When I try to merge a blocked pull request, GitHub refuses.

### 14. Fix: the secret (2:33)

Now the fixes. The key comes from an environment variable. And because Gitleaks scans the history, I rebuilt the branch so the commit with the key no longer exists. In a real incident, the first step is to revoke the key.

### 15. Fix: the injection (2:53)

The shell command is gone. The endpoint accepts only a public IP address and opens a connection with the standard library.

### 16. Fix: the bucket (3:03)

The bucket stays private. Partners get read access as named AWS accounts.

### 17. Fixed and merged (3:10)

After the fixes, the same pull requests pass. The bucket change is merged.

### 18. Evidence (3:17)

Every run keeps its evidence: the report of each scanner, the SBOM in CycloneDX format, and the scanned image itself.

### 19. Deployed (3:27)

And the application is live on Render. The info endpoint reports the commit it was built from, and the image on Render has the same digest as the image the pipeline scanned. So I can prove that what is running is what was checked.

### 20. What I learned (3:48)

Building this taught me a few things. The first base image had over two hundred known vulnerabilities, so I moved to Alpine and got to zero. Gitleaks was scanning every branch, so one leak failed every pull request, and I scoped it. And I never silenced a finding to get a green build: the six exceptions that exist each have a written reason.

### 21. Limits and next steps (4:17)

There are limits. The free hosting sleeps when idle, and the data is kept in memory. Next, I would sign the image and verify the signature before deployment, and add a dynamic scan of the running application.

### 22. End (4:35)

The code, the pipeline and the documentation are on GitHub. Thank you for watching.

## Recording the voice

1. Open the video in any editor with a voice-over function, for example Clipchamp on Windows.
2. Record one scene at a time, starting at the time in the table.
3. Keep the captions: they help people who watch without sound.
