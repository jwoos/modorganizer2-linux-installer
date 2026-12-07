---
title: Workflows
layout: default
nav_exclude: true
description: "Internal reference: dev loop, builds, tests, and commit rules."
---

# Workflows (Internal)

## Prerequisites

Python 3.13, [`uv`](https://docs.astral.sh/uv/getting-started/installation/),
`make`, Wine (redirector build only). See
`docs/contributing/dev-environment.md` for the human version.

## Setup

```bash
git clone https://github.com/Furglitch/modorganizer2-linux-installer
cd modorganizer2-linux-installer
uv run pre-commit install
```

This installs both `pre-commit` and `commit-msg` hooks. Do not skip them —
CI (`format-check.yml`) runs the same hooks with `--all-files`.

## Run from source

```bash
make run ARGS="<installer arguments>"
```

`ARGS` must be uppercase. Example:

```bash
make run ARGS="install skyrim /path/to/install"
# == mo2-lint install skyrim /path/to/install
```

`make run` sets `PYTHONPATH=src/mo2-lint:src`. The redirector and NXM-handler
binaries must already be built (`make nxm-handler`, `make redirector`),
otherwise runtime errors occur.

For the Textual TUI in dev mode:

```bash
make textual
```

## Builds

| Command | Produces |
|:--|:--|
| `make build` | Everything (`clean` + `mo2-lint`, which depends on `redirector` + `nxm-handler`). |
| `make mo2-lint_only` | `mo2-lint` without rebuilding siblings. |
| `make nxm-handler` | `nxm-handler` only. |
| `make redirector` | `mo2-redirector.exe` via Windows Python 3.13 under Wine (`WINEPREFIX`, default `~/.wine-py`). |
| `make textual` | Runs the TUI via `textual run` (dev only, no binary). |

Build outputs go to `dist/` (gitignored). `build/` contents other than
`hooks/` and `runtime_hooks.py` are cleaned by `make clean`.

## Tests

Two layers:

1. **Unit tests** (`tests/`, stdlib `unittest`) — exactly as CI
   (`.github/workflows/unit-tests.yml`) runs them:

   ```bash
   PYTHONPATH=src/mo2-lint:src uv run --locked python -m unittest discover -s tests
   ```

   Current coverage: archive tools, ARM64 support, NXM handler, Proton names,
   vcredist, plus `tests/test_protontricks_filters.py` for
   `util.wine.protontricks` filtering (`is_noise_line`, `error_from_line`,
   `error_from_output`, `has_ignored_warning_exit`). Test import pattern:

   ```python
   sys.path.insert(0, str(REPO_ROOT / "src" / "mo2-lint"))
   sys.path.insert(0, str(REPO_ROOT / "src"))
   ```

   `tests/verify_archive_tools.py` / `verify_frozen_build.py` are heavier
   verification scripts (pinned downloads, frozen builds), also CI-run.
   Note: 4 tests (`test_archive_tools` 7zip, 3× `test_arm64_support` symlink
   assertions) fail on macOS (`/private/var` vs `/var`, host-tool
   assumptions) — pre-existing on upstream, not regressions. Verify with
   `git worktree` + pristine `upstream/main` if in doubt.

2. **Docker multi-distro suite** (requires Docker; also runs on every PR):

   ```bash
   docker compose -f "./docker/docker-compose.yml" up --build
   # or one distro:
   docker compose -f "./docker/docker-compose.yml" run --build --rm test-ubuntu
   ```

   Distros: `test-ubuntu`, `test-arch`, `test-fedora`, `test-debian`,
   `test-steamos`. See `docker/README.md` and `docs/contributing/testing.mdx`.

Run the relevant layer before submitting; Docker is the closer proxy to CI.

## Pre-commit / CI gates

`.pre-commit-config.yaml` hooks:

- `uv-lock` — `uv.lock` must be current when dependencies change.
- `ruff-check --fix`, `ruff-format` — lint + format (config in `pyproject.toml`).
- `detect-private-key`, `trailing-whitespace`, `check-yaml`,
  `end-of-file-fixer`, `check-added-large-files --maxkb=500`.
- `conventional-pre-commit` (`commit-msg` stage) — rejects non-Conventional
  Commit messages.

`format-check.yml` runs all of the above on `push`/`pull_request` to `main`.
PRs failing any gate are not reviewed.

## Commits and PRs

- **Conventional Commits** (`type: subject`, e.g. `fix: ...`, `docs: ...`,
  `chore(deps): ...`). The `commit-msg` hook enforces this locally.
- **Atomic commits**: one logical change per commit; split refactors from
  behavior changes; do not bundle unrelated files.
- **One feature/fix per PR** (`docs/contributing/pull-request.mdx`).
- Game-affecting changes need doc updates; new games need a
  `configs/game_info.yml` entry per `docs/contributing/configuration-files.mdx`
  plus a Game Guide where applicable. Contributor setup lives in
  `docs/contributing/environment.mdx` (root `CONTRIBUTING.md` just links the site).
- No manual PR labels — GitHub Actions labels from title/body.
