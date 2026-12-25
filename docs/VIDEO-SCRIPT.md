# Demo video script

Narration for the demo video, scene by scene. The video is
4 minutes 35 seconds long, 1920x1080, with on-screen captions
and no voice track.

Each scene stays on screen long enough to read its narration at a calm pace
(about 2.3 words per second), so the text can be recorded over the video
without editing.

Everything shown is real: the screenshots are from runs in this repository,
the findings are copied from the job logs, and the code is the code from the
demo pull requests, shortened where a line would not fit. The API key is
replaced by asterisks on screen.

The runs in scenarios 2a, 2b and 2c were recorded on 2026-12-24, before the
dynamic test, signing and verification were added. Their screenshots
therefore show five checks instead of six.

| # | Starts | Seconds | Scene |
|---|---|---|---|
| 1 | 0:00 | 8 | Title |
| 2 | 0:08 | 15.4 | The problem |
| 3 | 0:23 | 16.3 | Architecture: six checks |
| 4 | 0:39 | 15.4 | Architecture: the gate |
| 5 | 0:55 | 8.9 | Scenario 1: a safe change |
| 6 | 1:04 | 9.8 | 2a: a hard-coded API key |
| 7 | 1:13 | 8 | 2a: Gitleaks blocks it |
| 8 | 1:21 | 12.8 | 2a: the finding |
| 9 | 1:34 | 6.7 | 2b: a command injection |
| 10 | 1:41 | 8 | 2b: Semgrep blocks it |
| 11 | 1:49 | 9.8 | 2c: a public bucket |
| 12 | 1:59 | 9.8 | 2c: Checkov blocks it |
| 13 | 2:08 | 11.9 | 2d: a flaw only visible at runtime |
| 14 | 2:20 | 8 | 2d: ZAP blocks it |
| 15 | 2:28 | 11.9 | The merge is refused |
| 16 | 2:40 | 15.4 | Fix: the secret |
| 17 | 2:56 | 10.6 | Fix: the injection |
| 18 | 3:06 | 6.7 | Fix: the bucket |
| 19 | 3:13 | 10.2 | Fixed and merged |
| 20 | 3:23 | 18.5 | Signed and verified |
| 21 | 3:42 | 15.4 | Deployed |
| 22 | 3:57 | 16.7 | What I learned |
| 23 | 4:14 | 13.2 | Limits and next steps |
| 24 | 4:27 | 7.6 | End |

## Narration

### 1. Title (0:00)

This is SecureShip: a CI/CD pipeline where nothing is deployed unless every security check passes.

### 2. The problem (0:08)

Many teams run security scanners, but often the results are only warnings, and the release goes out anyway. In SecureShip they are a hard gate. If one check fails, nothing is published.

### 3. Architecture: six checks (0:23)

Every push and pull request runs six checks: tests, Semgrep for the source code, Gitleaks for secrets, Checkov for the Terraform, and Trivy for the Docker image. Then OWASP ZAP attacks the running application.

### 4. Architecture: the gate (0:39)

One job, the Security Gate, waits for all six. Only then is the scanned image published and signed. A separate job verifies the signature, and only that exact image goes to Render.

### 5. Scenario 1: a safe change (0:55)

First, a safe change. All six checks are green, and the image is published, signed and verified.

### 6. 2a: a hard-coded API key (1:04)

Scenario two: a developer hard-codes an API key. The key here is a random string made for this demo.

### 7. 2a: Gitleaks blocks it (1:13)

Gitleaks finds it, the gate turns red, and the publish and deploy jobs are skipped.

### 8. 2a: the finding (1:21)

The log names the rule, the file and the line. The value itself is redacted, so the pipeline does not leak the secret a second time.

### 9. 2b: a command injection (1:34)

Next, a command injection. User input goes straight into a shell command.

### 10. 2b: Semgrep blocks it (1:41)

Semgrep blocks it, and so does the linter: two independent tools catch the same mistake.

### 11. 2c: a public bucket (1:49)

Third, infrastructure. Someone turns off the public access block of an S3 bucket to share files with a partner.

### 12. 2c: Checkov blocks it (1:59)

Checkov fails five checks, and the gate blocks again. The Terraform is never applied, so no real bucket exists.

### 13. 2d: a flaw only visible at runtime (2:08)

The last one is the most interesting. This page returns user input as HTML: cross-site scripting. The tests, the linter and Semgrep all pass.

### 14. 2d: ZAP blocks it (2:20)

Only ZAP catches it, because it attacks the running application and reads the real response.

### 15. The merge is refused (2:28)

The gate is a required check on the main branch, for administrators too. When I try to merge a blocked pull request, GitHub refuses.

### 16. Fix: the secret (2:40)

Now the fixes. The key comes from an environment variable, and I rebuilt the branch, because a deleted key stays in the Git history. In a real incident, revoke the key first.

### 17. Fix: the injection (2:56)

The shell command is gone. The endpoint accepts only a public IP address and opens a connection with the standard library.

### 18. Fix: the bucket (3:06)

The bucket stays private. Partners get read access as named AWS accounts.

### 19. Fixed and merged (3:13)

The search page now returns JSON. After the fixes, all four pull requests pass, and the bucket change is merged.

### 20. Signed and verified (3:23)

Every published image is signed without a stored key. A valid signature is not enough: it must come from this workflow, for this commit. I tested an unsigned image, a wrong workflow and a wrong commit. All were rejected.

### 21. Deployed (3:42)

The application is live on Render. It reports its commit, and its image digest matches the signed one. A weekly scan checks the live image again, because new vulnerabilities appear every day.

### 22. What I learned (3:57)

The main lesson: a green check is worth something only if it really ran. ZAP had no cross-site scripting rule by default, and Checkov silently skipped a file. Now the pipeline checks its own checks.

### 23. Limits and next steps (4:14)

There are limits. Free hosting sleeps when idle, and Render does not check signatures itself. Next, I would use Kubernetes with a policy that refuses unsigned images.

### 24. End (4:27)

The code, the pipeline and the documentation are on GitHub. Thank you for watching.

## Recording the voice

1. Open the video in any editor with a voice-over function, for example Clipchamp on Windows.
2. Record one scene at a time, starting at the time in the table.
3. Keep the captions: they help people who watch without sound.
