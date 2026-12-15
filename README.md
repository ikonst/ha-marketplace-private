# Marketplace Private Repos

A minimal Home Assistant custom integration that monkey-patches the built-in **Marketplace** integration (Home Assistant 2026.11+) so you can add, view, install, and update your own private GitHub repositories without forking or copying core files.

## What it does

1. **Injects a UI-configured GitHub Personal Access Token (PAT)** into `MarketplaceManager` (`configuration.token` and `githubapi`) so Marketplace's GitHub API calls can access your private repositories—no OAuth device flow or manual `.storage/core.config_entries` edits required.
2. **Authenticates `raw.githubusercontent.com` downloads** by sending `Authorization: Bearer <token>` on raw file requests (READMEs, versioned `hacs.json` checks, and tree-based file installs).
3. **Runtime configuration & rotation:** Add, update (via **Reconfigure**), disable, or remove the PAT from the Home Assistant UI at runtime—Marketplace reloads automatically with no HA restart needed.

The token is only applied when Marketplace is using the default GitHub download profile (`uses_github_account=True`) and is only sent to `https://api.github.com` and `https://raw.githubusercontent.com/`.

## Setup

### 1. Create a GitHub Personal Access Token

Create a fine-grained PAT with read-only access to the private repositories you want in Marketplace:

1. Open the pre-filled token page:
   https://github.com/settings/personal-access-tokens/new?contents=read&metadata=read
2. Name the token and choose an expiration.
3. Under **Repository access**, select **Only select repositories** (and pick your private repos) or **All repositories**.
4. Confirm **Permissions → Repository permissions** has **Contents: Read-only** (and **Metadata: Read-only**).
5. Generate and copy the token (`github_pat_...`).

*(A classic PAT with the `repo` scope also works.)*

### 2. Install the custom integration

Copy `custom_components/marketplace_private` into your Home Assistant `/config/custom_components/` directory and restart Home Assistant once so it discovers the integration.

### 3. Configure via the UI

1. Go to **Settings → Devices & services → Add integration** and search for **Marketplace Private Repos**.
2. Paste your GitHub PAT and submit (it is validated against GitHub's API and reloads Marketplace automatically).
3. Add your private repos via **Settings → Marketplace → Add from link** (each custom repo still needs a valid `hacs.json`).

### Rotating the token later

Go to **Settings → Devices & services → Marketplace Private Repos → ⋮ → Reconfigure**, paste the new token, and submit—no restart required.

## Limitations

- **Private release assets (`zip_release: true` or `.js` bundles attached to GitHub Releases):** GitHub returns 404 for `github.com/<owner>/<repo>/releases/download/...` on private repos even with a Bearer token; downloading those requires the REST API asset endpoint (`/repos/<owner>/<repo>/releases/assets/<id>`).
- **Directory installs (integrations):** Marketplace first tries `github.com/<owner>/<repo>/archive/...zip` (which logs a 404 error on private repos) and then automatically falls back to per-file downloads from `raw.githubusercontent.com`, which succeed.
- **No automatic discovery:** Marketplace only lists the public catalog plus repos added manually via **Add from link**.
