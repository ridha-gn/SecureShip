# Deployment

The application is hosted on Render's free plan. The design goal is that
**only an image that the pipeline scanned and signed is deployed.**

The automatic deploy job is implemented but has not run yet: it needs the
setup in step 4 below. Until then, the owner deploys the signed image by hand,
as described under [Manual deployment](#manual-deployment-fallback).

## How it works

1. The `image` job builds the image, scans it with Trivy and saves it as a workflow artifact.
2. The `gate` job confirms every check passed.
3. The `publish` job loads that same image, checks its image ID matches the scanned one, pushes it to GitHub Container Registry (GHCR) and signs it.
4. The `verify` job checks the signature, the build provenance and the SBOM attestation.
5. The `deploy` job calls the Render deploy hook with `imgURL` set to the image's digest.
6. Render pulls that image and starts it.
7. The job polls `/info` on the public URL until it reports the commit that was scanned.

Render image-backed services have no auto-deploy. They change only when the
deploy hook, the dashboard or the Render API is used, so a push that fails
the gate cannot reach production.

## One-time setup

### 1. First pipeline run

Push to `main` once with deployment disabled (the default). The pipeline
runs every check, publishes the scanned image to GHCR and skips the deploy
job.

### 2. Make the image readable by Render

After the first image is pushed, open the package on GitHub:
**Profile → Packages → secureship → Package settings → Change visibility → Public.**

A public image needs no registry credentials on Render. To keep it private
instead, add a Render registry credential for GitHub Container Registry
using a personal access token with only the `read:packages` scope.

### 3. Create the Render service

1. In the Render dashboard choose **New → Web Service → Existing Image**.
2. Image URL: `ghcr.io/<github-username>/secureship:<commit-sha>`.
3. Instance type: **Free**.
4. Environment variables:
   - `SECURESHIP_API_KEY`: a long random value (keep it only in Render).
5. Advanced → Health Check Path: `/health`.

Render provides the `PORT` variable; the container already listens on it.

### 4. Connect GitHub to Render

In Render, open the service **Settings → Deploy Hook** and copy the URL. It
contains a secret key, so treat it like a password.

In the GitHub repository:

| Where | Name | Value |
|---|---|---|
| Settings → Environments → `production` → Secrets | `RENDER_DEPLOY_HOOK_URL` | The deploy hook URL |
| Settings → Variables → Actions | `APP_URL` | The public URL, for example `https://secureship.onrender.com` |
| Settings → Variables → Actions | `DEPLOY_ENABLED` | `true` |

Restrict the `production` environment to the `main` branch
(**Deployment branches → Selected branches → main**). The hook secret is then
unavailable to workflows running on any other branch.

### 5. Protect `main`

**Settings → Branches → Add rule** for `main`:

- Require a pull request before merging
- Require status checks to pass: select **Security Gate**

## How the secret is protected

- It exists only as a GitHub environment secret, never in the repository.
- It is passed to one step through an environment variable and is never echoed. GitHub also masks it in logs.
- `curl` runs with `--silent --output /dev/null`, so the response is not printed.
- It is scoped to the `production` environment, which only `main` can use.
- Pull requests from forks never receive secrets.

If the hook URL leaks, regenerate it in Render (**Settings → Deploy Hook →
Regenerate**) and update the GitHub secret.

## Manual deployment (fallback)

If the hook is unavailable, deploy the scanned image by hand. This procedure
was used and verified on 2026-12-24.

1. Wait for a successful run on `main`, including `Verify signature and provenance`. Its `Publish and sign image` job pushes the image as `:<commit-sha>` and `:latest`.
2. Read the digest of that image from the registry (the package page on GitHub shows it).
3. In Render: **Manual Deploy → Deploy latest reference**.
4. On the deploy page, check that **Source** shows the start of the same digest.
5. Check `https://<app-url>/info` reports the expected `commit_sha`.

The automatic job is stricter: it passes the full digest to Render, so it
cannot deploy an image pushed between steps 1 and 3.

## Free plan limitations

- The service sleeps after 15 minutes with no traffic; the next request takes about one minute.
- 750 free instance hours per month per workspace. A sleeping service uses none.
- The filesystem is temporary, and this application keeps findings in memory, so data resets on every restart, deploy or sleep.
- Render may restart a free service at any time. There is no shell access and no scaling beyond one instance.
