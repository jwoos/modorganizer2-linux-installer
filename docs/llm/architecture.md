---
title: Architecture
layout: default
nav_exclude: true
description: "Internal reference: MO2-LINT binaries, source layout, and install flow."
---

# Architecture (Internal)

## Binaries

The `Makefile` builds three artifacts (`make _build` builds all):

| Binary | Source | Runs on | Role |
|:--|:--|:--|:--|
| `mo2-lint` | `src/mo2-lint/` + `src/shared/` + `configs/` | Linux | Main installer: Textual TUI plus CLI (`install`, `uninstall`, `update`, `list`, `pin`/`unpin`). |
| `nxm-handler` | `src/nxm-handler/` + `src/shared/` | Linux | Handles `nxm://` download links from Nexus Mods (Steam via in-process protontricks, Heroic via `wine`). |
| `mo2-redirector.exe` | `src/redirector/` + `src/shared/` + `configs/` | Wine/Proton prefix | Windows `.exe` launched by Steam; redirects into the MO2 instance. Requires Wine + Windows Python 3.13 (`make redirector`). |

PyInstaller packaging notes:

- `mo2-lint` / `nxm-handler` need `--hidden-import` entries
  (e.g. `protontricks`, `pydantic_core`) — see `Makefile` targets.
- `build/hooks/` holds PyInstaller hooks (e.g. `hook-protontricks.py`
  collects data files + submodules).
- `build/runtime_hooks.py` is injected via `--runtime-hook`.
- `src/mo2-lint/util/internal_file.py::internal_file()` resolves bundled
  resources: under PyInstaller it reads from `sys._MEIPASS`; from source it
  maps `cfg/` → `configs/`, `src/` → `src/mo2-lint/`, else repo root.

## Source layout (`src/`)

```text
src/
  mo2-lint/
    __init__.py            # Click CLI definition, pre_init(), start(), pull_config()
    command/               # install.py, uninstall.py, update.py, list.py, pin.py
    tui/                   # Textual TUI (home.py, install.py, manage.py, settings.py, tui.tcss)
    step/                  # install pipeline stages (configure_prefix, launch_opt,
                           # external_resources, load_game_info, workarounds)
    util/
      variables.py         # global dataclasses: Input, GameInfo, ResourceInfo, Theme, Plugin
      state_file.py        # instance tracking (match_instances, write_state)
      internal_file.py     # bundled-vs-source path resolution
      download.py / checksum.py
      steam/               # find_library, path, proton (app names, compat tools), proton_wrapper
      heroic/              # find_library
      launch_opt/          # steam.py, appinfo.py, gog.py, epic.py, editor.py (+ README.md)
      nexus/               # api.py, download_mod.py, install_handler.py
      wine/                # protontricks.py (subprocess-per-call), winetricks.py (subprocess)
      theme/ redirector/   # kde_gen, gtk_gen, redirector install/uninstall
      lang.py
  nxm-handler/
    __init__.py            # NXM URL entry point, send_url()
    protontricks_util.py   # minimal in-process protontricks wrapper (no error parsing)
    find_heroic_install.py
    state_file.py
  redirector/
    __init__.py            # Windows-side launcher (built with Windows Python via Wine)
  shared/
    logger.py              # loguru setup (add_loggers/remove_loggers)
    mo2_ini.py             # MO2 ini read/write helpers
    host.py / proton.py    # shared host + Proton helpers
    protontricks_arm64.py  # ARM64 env sanitizing + protontricks entry shim
  steam-proton-wrapper/    # Steam compat-tool wrapper (proton, toolmanifest.vdf, ...)
```

## Install command flow

`src/mo2-lint/__init__.py::install()` → `start()` → `command/install.py::install()`
→ `state.write_state()`.

1. `pre_init()` (import time): silence default loggers, `var.load_settings()`,
   optional update check + `pull_config()`, load `games_info` / `resource_info` /
   `plugin_info` / `theme_info`.
2. `start()`: set log level, `var.unattended`, resolve `directory`,
   `load_games_info` + `var.load_game_info(game)` (handles `parent` inheritance),
   `state.load_state_file()`.
3. `command/install.py::install()`:
   - `get_install_dir()` — explicit `-d` or `settings.toml`
     `root_folder` + `folder_name` with `{game}`/`{launcher}` templating.
   - New `InstanceData` only if `state.match_instances(directory)` is empty:
     `step/load_game_info.py::get_launcher()` (force `--launcher` or auto-detect
     via Steam `steamapps/common/<subdir>` vs Heroic data) and `get_library()`.
   - `download_winetricks()` (`step/external_resources.py`) → must run before
     prefix configuration; `get_winetricks_path()` prefers
     `~/.cache/mo2-lint/downloads/winetricks` for the `WINETRICKS` env.
   - `configure_prefix()` (`step/configure_prefix.py`):
     Steam → `get_prefix()` then `apply(app_id, defaults + game.tricks)`
     with defaults `win10,arial,fontsmooth=rgb,vcrun2022` (drops `arial` without
     `cabextract`), then `import_registry()` of staged `tweaks.reg`.
     GOG/Epic → `winetricks.apply(prefix, tricks)` subprocess, no protontricks.
   - `download()` (MO2 archive, plugins, script extender), `symlink_instance()`,
     `install_handler()`, `install_redirector()`,
     `step/launch_opt.py::add_launch_opt()`, `apply_workarounds()`.

## Protontricks invocation model

`src/mo2-lint/util/wine/protontricks.py::run()` spawns **one isolated
subprocess per call** (in-process calls corrupted shared fd/threading state
after the first invocation). From source it runs
`sys.executable -c "...protontricks_arm64.apply(); ...pt(sys.argv[1:])"`;
when frozen, `sys.executable` is the bundle, so it re-execs in
`MO2_LINT_PROTONTRICKS_BRIDGE` mode instead. Each call sets
`--verbose --no-bwrap`, sanitizes the env (`protontricks_arm64`),
pins `WINETRICKS` to the downloaded winetricks, sets `PROTON_VERSION`
(`--proton-version` override or auto-detect), and disables winebus.
Stdout/stderr stream line-by-line into loguru via `log_translation()`;
non-zero exits are parsed with `error_from_output()` and re-raised as
`SystemExit`, except warning-only exits (`has_ignored_warning_exit`).
`src/nxm-handler/protontricks_util.py` is the older minimal variant:
same `run()` shape but still in-process, no env setup, no error parsing
(logs non-zero and continues). Do not "unify" the two without reason.

## Global state

- `util/variables.py`: module-level singletons — `input_params: Input`,
  `settings: InstallerSettings`, `games_info: dict[str, GameInfo]`,
  `game_info: GameInfo`, `resource_info`, `theme_info`, `plugin_info`,
  plus `prefix`, `launcher`, `game_install_path`, `version`.
  `GameInfo` supports `parent` inheritance (child overrides parent field-by-field;
  dict fields merge). `Theme.resolve_theme()` follows `parent` chains with cycle
  detection. `Plugin` entries come from both the bundled and user `plugin_info.yml`.
- `util/state_file.py`: persists installed instances; `update`/`uninstall`/`pin`
  locate instances via `match_instances(directory)`.
- `pull_config()` (`__init__.py`): seeds `~/.config/mo2-lint/` (`settings.toml`,
  `game_info.yml`, `resource_info.yml`, `plugin_info.yml`, `theme_info.yml`)
  from bundled `cfg/`, refreshes YAMLs from GitHub unless the remote `schema`
  exceeds the local version, installs `~/.local/bin/wine2linux`, stages
  `tweaks.reg` to `$TMPDIR` with `/home/user` rewritten.
