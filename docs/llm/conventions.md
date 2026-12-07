---
title: Conventions
layout: default
nav_exclude: true
description: "Internal reference: code style, logging, CLI, and config rules."
---

# Conventions (Internal)

## Python / Ruff

- Target: Python 3.13 (`requires-python >= 3.13`, `.python-version`).
  Modern syntax is expected (`str | None`, `dict[str, ...]`, `match` where apt).
- Ruff config lives in `pyproject.toml` (`[tool.ruff.lint]`). Ignored rules:
  `BLE001`, `PLW0602`, `S110`, `S112`; per-file ignores for the two
  `__init__.py` entry points (`F401`, `N999` — hyphenated `mo2-lint` /
  `nxm-handler` package dirs are intentionally non-normalized).
- Run `uv run pre-commit run --all-files` (or at least ruff) before committing.
  Do not add unused imports just for PyInstaller — use `--hidden-import` in
  the `Makefile` target instead.

## Logging (loguru)

- `from loguru import logger`; `src/shared/logger.py` owns setup via
  `remove_loggers()` / `add_loggers(log_level, script, process)`.
- Every command entry funnels through `start()` in `src/mo2-lint/__init__.py`,
  which resets loggers with `script="mo2-lint", process="installer"`.
- Level discipline: `TRACE` for data dumps (parsed YAML, resolved paths),
  `DEBUG` for flow decisions, `INFO` for user-visible progress,
  `WARNING` for recoverable problems (e.g. schema drift), `CRITICAL` + `raise
  SystemExit(1)` for fatal config errors.
- `variables.py` dataclass `__post_init__` validation logs **two** lines:
  what failed, then either "report to the developer" (invariant violation) or
  the user-facing remedy — then `raise SystemExit(1)`. Follow that pattern.

## Click CLI (`src/mo2-lint/__init__.py`)

- Commands are `click` functions delegating to `command/<name>.py`
  implementations (`_install`, `_uninstall`, ...). Shared decorators live at
  module bottom: `click_version`, `click_help`, `click_log_level`,
  `click_opt_game`, `click_opt_directory`, `click_unattended`, etc.
- `install`/`update` accept `--mo2-archive` + `--mo2-checksum`; validate with
  `validate_mo2_archive()` (checksum required with archive, `.zip`/`.7z` only).
- `install --plugin` values are validated against `var.plugin_info` keys before
  dispatch; `update` reuses `var.set_parameters({...})` with a `"placeholder"`
  game.
- `CustomCommand.MoveOptions` moves `[OPTIONS]` to the end of usage text —
  preserve it when adding commands.

## Error handling

- Fatal errors: `logger.critical(...)` then `raise SystemExit(1)`. Never bare
  `sys.exit()` with a string, never swallow with `pass` (note `S110` is
  ruff-ignored, so be deliberate — silent `except: pass` still needs a comment).
- `protontricks.run()` spawns one subprocess per call and raises `SystemExit`
  on non-zero exit after parsing output: warning-only exits
  (`has_ignored_warning_exit`) are tolerated with a warning, anything else is
  logged as an error and re-raised. `nxm-handler/protontricks_util.py` is the
  lenient in-process variant (logs non-zero and continues) — do not "unify"
  the two without reason.

## Protontricks output filtering

`src/mo2-lint/util/wine/protontricks.py` (covered by
`tests/test_protontricks_filters.py`). Patterns live in tuples inside
`is_noise_line()` / `error_from_line()`:

- `is_warning_line()`: `^warning:` prefix.
- `is_noise_line()`: `WINEPREFIX`, `Drive C:`, `protontricks - wine N:`,
  `protontricks (INFO|WARNING)` diagnostics, plus this fork's additions —
  `err:hid` / `err:winebus` udev noise and the broad `pid:(err|fixme|warn)`
  prefixes that swallow Wine diagnostic lines (`import_dll`, `loader_init`,
  `winediag`, `fixme:service` autostart, ...). Bare `wine:` loader failures
  are **still fatal** (no pid prefix, so they fall through to `error_from_line`).
- `error_from_line()` runs only after the noise check: matches
  `protontricks (ERROR)`, Steam-app-not-found, `error:`/`Error:`/`Exception:`,
  tracebacks, `failed|not found|could not|...`.
- When adding a new noise pattern, add a unit test in
  `tests/test_protontricks_filters.py` first (see fork commits `7f7136d`,
  `f04399b`, `437b0be` for the established pattern — re-applied onto
  upstream's tuple refactor during the 7.1.x sync).

## YAML configs (`configs/`)

- Every config file has a top-level `schema` version. The installer skips
  refresh when remote `schema` > local base version (see `pull_config()`).
  Bump `schema` only when adding fields old installers cannot parse.
- Shape rules enforced by `variables.py` dataclasses:
  - `game_info.yml`: `game_id` → `display_name`, `nexus_slug`, `launcher_ids`
    (≥1 of steam/gog/epic), `subdirectory`, `executable`. Per-launcher mappings
    for `subdirectory`/`executable` must cover **all** supported launchers —
    no mixing with the single-string form. `download.checksum` is either
    top-level **or** per-source, never both. Children inherit via `parent`
    (dict fields merge, scalars override).
  - `resource_info.yml`: `mod_organizer`, `winetricks` required; `java` optional.
  - `plugin_info.yml`: value is either a manifest URL string or a mapping
    (`manifest` | `direct` required, plus optional `checksum`,
    `file_whitelist`, `subdirectory`). Bundled + user files **merge**.
  - `theme_info.yml`: `parent` chains resolved by `resolve_theme()` with cycle
    detection; `stylesheet`/`nexus`/`root` inherit.
- Full field reference: `docs/contributing/configuration-files.mdx`. Game
  workarounds reference files under `configs/workarounds/` mapped as
  `source → destination` in `game_info.yml`.

## What not to do

- Do not import `protontricks` at module top level in new modules without
  adding the `--hidden-import` + `build/hooks` coverage. `mo2-lint` avoids the
  import entirely (isolated `sys.executable -c` subprocess / frozen bridge
  mode); only the legacy `nxm-handler/protontricks_util.py` still imports
  `protontricks.cli.main` at top level.
- Do not hardcode `~/.config/mo2-lint` or `~/.cache/mo2-lint` strings;
  derive them the way `pull_config()` / `get_winetricks_path()` do.
- Do not link `docs/llm/` pages from user-facing docs or the site nav.
