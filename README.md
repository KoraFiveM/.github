# KoraFiveM/.github

Organisation-wide defaults and reusable workflows for every Kora repository.

## Community health files

`CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and the pull request template here apply to every
`KoraFiveM` repository that does not ship its own. `profile/README.md` is the organisation landing page.

## Reusable workflows

| Workflow | Use |
|---|---|
| `resource-ci.yml` | PR/push checks: fxmanifest + LICENSE + debug flag, Lua syntax (`luac -p`), raw `print()`, hard-coded notify text (warn-only), duplicate `provide`, StyLua (warn-only) |
| `resource-release.yml` | Tag `vX.Y.Z` -> manifest version must match -> zip -> GitHub Release |
| `release-please.yml` | release-please in manifest mode: release PR from conventional commits, tag + Release on merge, zip attached |

Callers are small. CI (`.github/workflows/ci.yml` in a resource repo):

```yaml
name: CI
on: [push, pull_request]
permissions: { contents: read }
jobs:
  ci: { uses: KoraFiveM/.github/.github/workflows/resource-ci.yml@main }
```

Release callers and the release-please config templates live in [`templates/`](templates). Nothing in
this repository creates tags or releases by itself; rollout is opt-in per resource repo.

## Scripts

All run on plain Python 3 and `luac5.4`, no installs:

```sh
python3 scripts/check_manifest.py [--tag v1.0.0] <resource>   # manifest, LICENSE, debug flag, tag match
python3 scripts/lint_lua.py syntax|prints|strings [--fail] <resource>
python3 scripts/check_provides.py <resources-folder>          # two manifests providing the same name
```

Public repositories use GitHub-hosted runners only. The self-hosted `kora-vps` runner is reserved for
the trusted `kora-dev-notify.yml` job.
