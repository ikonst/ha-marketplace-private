# Marketplace Private Repos

Lets Home Assistant's built-in Marketplace (2026.11+) access your private GitHub repositories using a Personal Access Token.

## Install

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ikonst&repository=ha-marketplace-private&category=integration)

1. Install via the button above (or copy `custom_components/marketplace_private` into `/config/custom_components/`) and restart Home Assistant.
2. Create a [fine-grained GitHub PAT](https://github.com/settings/personal-access-tokens/new?contents=read&metadata=read) with **Contents: Read-only** (and **Metadata: Read-only**) on the private repos you want to use. A classic PAT with `repo` scope also works.
3. Go to **Settings → Devices & services → Add integration**, add **Marketplace Private Repos**, and paste your token.
4. Add your private repos via **Settings → Marketplace → Add from link**. Each repo still needs a `hacs.json` in its root.

To rotate a token later, use **Reconfigure** on the integration entry. Marketplace reloads automatically without a restart.

## How the sausage is made

Marketplace requests public-only GitHub scopes and downloads raw files without auth headers, so private repos return 404. This integration patches `MarketplaceManager` at runtime to use the PAT you set in the UI instead, without forking or overriding core files.

## Caveats

- Only files in the git tree work. Private GitHub Release assets (`zip_release: true` or `.js` files attached to a release) still 404 because GitHub doesn't accept Bearer auth on `github.com/.../releases/download/...`. For dashboard cards, commit the `.js` file to the repo and set `"content_in_root": true` in `hacs.json`.
- For integrations, Marketplace tries downloading the repo `.zip` archive first, logs a 404, and falls back to downloading files individually from `raw.githubusercontent.com`. The install still succeeds.
- Your token is only sent to `api.github.com` and `raw.githubusercontent.com`, and is ignored if Marketplace is set to a third-party relay profile.
