---
title: Protontricks Internals
layout: default
nav_exclude: true
description: "Internal reference: how protontricks is invoked. Not user-facing."
---

# Protontricks Invocation (Internal Reference)

Stored for long-term context. User docs only mention `protontricks` briefly in `requirements.md` and `fallout-3-goty.md`.

## Dependency / Packaging

- `pyproject.toml:15`: `protontricks>=1.14.1`
- `Makefile:13,32,50`: `--hidden-import protontricks` for `mo2-lint` + `nxm-handler` PyInstaller builds
- `build/hooks/hook-protontricks.py`: `collect_data_files` + `collect_submodules`
- `uv.lock:375-384`: pinned 1.14.1

## Two In-Process Wrappers (not subprocess)

Both do `from protontricks.cli.main import main as pt` and call `pt(args)` in-process with stdout/stderr redirected via `os.pipe()` + reader thread to loguru.

### 1. `src/mo2-lint/util/wine/protontricks.py` (full)

- `run(command: list[str])`: prepends `["--verbose","--no-bwrap"]`, wraps in `redirect_output_to_logger()` + `protontricks_environment()`. Catches `SystemExit` (non-zero -> parse error, `raise SystemExit`) and generic `Exception`. Warning-only exits ignored via `has_ignored_warning_exit()`.
- `protontricks_environment()`: sets `WINETRICKS` env from `~/.cache/mo2-lint/downloads/winetricks` (chmod +x) else `shutil.which("winetricks")`.
- Filtering: `is_warning_line (^warning:)`, `is_noise_line (WINEPREFIX INFO, Drive C:, wine N:, INFO/WARNING)`, `error_from_line (ERROR, Steam app not found, error:/Error:/Exception:/failed|not found|could not|unable to|isn't installed|aborted, traceback)`.
- `log_translation()`: `Attempting to run command -> Running`, `w_do_call -> Applying trick`, `native override -> Setting native DLLs`, `Terminating launcher -> End of process`.
- Helpers:
  - `apply(id, tricks)`: `run([f"{id}", "-q", "--force"] + tricks)`
  - `import_registry(id, path)`: `run(["-c", f'wine regedit /C "{path}"', f"{id}"])`
  - `check_prefix(id)`: `run(["-l"])`, `str(id) in line`
  - `get_prefix(id)`: `run(["-c", "echo $WINEPREFIX", str(id)])`, picks line with `str(id)` + `compatdata`

### 2. `src/nxm-handler/protontricks_util.py` (minimal)

Same `run()` shape but no `protontricks_environment()`, no error parsing — logs `SystemExit.code != 0` and continues. Own `redirect_output_to_logger(script="nxm-handler")`.

## Call Sites

- `src/mo2-lint/step/configure_prefix.py`:
  - `load_prefix()`: steam -> `protontricks.get_prefix(launcher_ids.steam)`; gog/epic -> heroic data (no protontricks).
  - `configure()`: steam -> `apply(app_id, default_tricks + game.tricks)` where default `win10,arial,fontsmooth=rgb,vcrun2022` (drop `arial` if no `cabextract`), then `import_registry(app_id, $TMPDIR/mo2-lint-tweaks.reg)` if exists. gog/epic -> `winetricks.apply(prefix,tricks)`.
- `src/mo2-lint/command/update.py:19`: steam -> `protontricks.run(["--self-update"])`, else `winetricks.run(["--self-update"])`.
- `src/nxm-handler/__init__.py:207`: steam-only `send_url()`: `run(["-c", f"wine '{handler}' '{url}'", str(steam_id)])` where handler=`<instance>/nxmhandler.exe`. Heroic uses direct `subprocess.run([wine, handler, url])`.

## Contrast: `src/mo2-lint/util/wine/winetricks.py`

Subprocess `Popen([exec,-q,-f]+cmd)` with `WINEPREFIX` env. Used only for gog/epic prefixes.

## Install Command Path (`mo2-lint install`)

CLI: `src/mo2-lint/__init__.py:455 install()` -> `start()` -> `command/install.py:57 install()` -> `state.write_state()`.

1. `start()`: loggers, `var.unattended`, resolve `directory`, `load_games_info` + `var.load_game_info(game)`, `state.load_state_file()`.
2. `get_install_dir()`: explicit `-d` or `settings.toml root_folder + folder_name` with `{game}`/`{launcher}` templating.
3. New `InstanceData` only if `state.match_instances(directory)` empty: `step/load_game_info.py:get_launcher()` (force `--launcher` or auto-detect Steam library `steamapps/common/<subdir>` vs `heroic_data`), `get_library()` (same check, sets `var.game_install_path`, `var.launcher`), abort if `game_path is None`.
4. `download_winetricks()` (`step/external_resources.py:179`): downloads to `~/.cache/mo2-lint/downloads/winetricks` + `chmod +x`. Must run before protontricks — `protontricks_environment()` prefers this path.
5. `configure_prefix()` (`step/configure_prefix.py:111 prompt()`): `load_prefix()` + `lang.prompt_prefix_init()` + `configure()`. Steam-only protontricks use:
   - `load_prefix`: `get_prefix(steam_id)` = `run(["-l"])` existence check + `run(["-c","echo $WINEPREFIX",id])` parse `compatdata` line. Fails -> abort, must run game once.
   - `configure`: `apply(app_id, default_tricks + game.tricks)` = `run(["<id>","-q","--force",...])`, default `win10,arial,fontsmooth=rgb,vcrun2022` (drop `arial` if no `cabextract`). Then `import_registry(app_id, $TMPDIR/mo2-lint-tweaks.reg)` = `run(["-c",'wine regedit /C "<tmp>"',"<id>"])` if file exists. That file is staged in `__init__.py:168 pull_config()` from internal `cfg/tweaks.reg` with `/home/user` rewritten. GOG/Epic: `winetricks.apply(prefix,tricks)`, no protontricks.
6. `download()`: MO2 zip, plugins, winetricks again, optional script extender, `symlink_instance()`. No protontricks.
7. `install_handler()`, `install_redirector()`, `step/launch_opt.py:add_launch_opt()` (edits Steam `appinfo` / Heroic, no protontricks), `apply_workarounds()`, success.

## History (install path specifically)

- `5b9258d (2026-01-23) use imported protontricks package instead of external binary`: `util/wine/protontricks.py` switched from `subprocess.Popen([shutil.which("protontricks") or "venv/bin/protontricks", ...])` to in-process `from protontricks.cli.main import main as pt` + `os.pipe()` redirect. Same `apply/get_prefix` API, same install order.
- `fa0415b (2026-05-08) resolve bwrap issue`: `run()` args `["--verbose"]` -> `["--verbose","--no-bwrap"]`.
- `03fff97 (2026-07-01) installer not using built-in winetricks`: `command/install.py` added `download_winetricks()` before `configure_prefix()`; added `protontricks_environment()/get_winetricks_path()` preferring `~/.cache/mo2-lint/downloads/winetricks` (+chmod +x) for `WINETRICKS` env.
- `34a777c pass Wine executions to Linux`: added `tweaks.reg` staging in `__init__.py:pull_config()` to `/tmp/mo2-lint-tweaks.reg` + `configure_prefix.py:import_registry()` call after `apply()`.
