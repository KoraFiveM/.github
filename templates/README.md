# Release templates

To roll out release-please to a resource repo:

1. Copy `release-please-config.json` and `.release-please-manifest.json` to the repo root.
2. Wrap the version line in `fxmanifest.lua` (and `version.txt` or `.workspace/version.txt` for `kora_lib`) with markers so release-please can bump it,
   keeping the version declaration on its own line:

   ```lua
   -- x-release-please-start-version
   version '1.0.0'
   -- x-release-please-end
   ```
3. Copy `release-please.yml` to `.github/workflows/`. Use `release.yml` instead only for manual tags.

The first tag/release is a separate, deliberate step by the owner.
