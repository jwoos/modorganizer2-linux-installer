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

## Builds

| Command | Produces |
|:--|:--|
| `make _build` | Everything (`clean` + `mo2-lint`, which depends on `redirector` + `nxm-handler`). |
| `make mo2-lint_only` | `mo2-lint` without rebuilding siblings. |
| `make nxm-handler` | `nxm-handler` only. |
| `make redirector` | `mo2-redirector.exe` via Windows Python 3.13 under Wine (`WINEPREFIX`, default `~/.wine-py`). |

Build outputs go to `dist/` (gitignored). `build/` contents other than
`hooks/` and `runtime_hooks.py` are cleaned by `make clean`.

## Tests

Two layers:

1. **Unit tests** (`tests/`, stdlib `unittest`, no extra deps):

   ```bash
   uv run python -m unittest discover -s tests -v
   ```

   Current coverage: `tests/test_protontricks_filters.py` exercises
   `util.wine.protontricks` filtering (`is_noise_line`, `error_from_line`,
   `error_from_output`, `has_ignored_warning_exit`). Import path pattern:

   ```python
   sys.path.insert(0, str(REPO_ROOT / "src" / "mo2-lint"))
   sys.path.insert(0, str(REPO_ROOT / "src"))
   ```

2. **Docker multi-distro suite** (requires Docker; also runs on every PR):

   ```bash
   docker compose -f "./docker/docker-compose.yml" up --build
   # or one distro:
   docker compose -f "./docker/docker-compose.yml" run --build --rm test-ubuntu
   ```

   Distros: `test-ubuntu`, `test-arch`, `test-fedora`, `test-debian`,
   `test-steamos`. See `docker/README.md` and `docs/contributing/testing.md`.

Run the relevant layer before submitting; Docker is the closer proxy to CI.

## Pre-commit / CI gates

`.pre-commit-config.yaml` hooks:

- `uv-lock` — `uv.lock` must be current when dependencies change.
- `ruff-check --fix`, `ruff-format` — lint + format (config in `pyproject.toml`).
- `detect-private-key`, `trailing-whitespace`, `check-yaml`,
  `end-of-file-fixer`, `check-added-large-files --maxkb=150`.
- `conventional-pre-commit` (`commit-msg` stage) — rejects non-Conventional
  Commit messages.

`format-check.yml` runs all of the above on `push`/`pull_request` to `main`.
PRs failing any gate are not reviewed.

## Commits and PRs

- **Conventional Commits** (`type: subject`, e.g. `fix: ...`, `docs: ...`,
  `chore(deps): ...`). The `commit-msg` hook enforces this locally.
- **Atomic commits**: one logical change per commit; split refactors from
  behavior changes; do not bundle unrelated files.
- **One feature/fix per PR** (`docs/contributing/pull-requests.md`).
- Game-affecting changes need doc updates; new games need a
  `configs/game_info.yml` entry per `docs/contributing/configuration-files.md`
  plus a Game Guide where applicable.
- No manual PR labels — GitHub Actions labels from title/body.
