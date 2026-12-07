# AGENTS.md — MO2-LINT

Mod Organizer 2 Linux Installer: Python 3.13 CLI (`mo2-lint`) with two
companion binaries (`nxm-handler`, Windows `mo2-redirector.exe`).
PyInstaller builds via `Makefile`; deps via `uv`.

## Must read first

Detailed internal reference lives in **`docs/llm/`**. These pages are
internal only: they are never linked from user docs and are not part of the
published site nav (docs ship to Docusaurus via the external
`docs.furglitch.com` repo; see `pages.yml`):

- `docs/llm/README.md` — index + agent rules
- `docs/llm/architecture.md` — binaries, `src/` layout, install flow, globals
- `docs/llm/workflows.md` — run/build/test, pre-commit, commit + PR rules
- `docs/llm/conventions.md` — Ruff, loguru, Click, error handling, YAML schemas

User-facing docs are under `docs/` (`.mdx` Docusaurus pages; `contributing/`
covers environment, testing, PRs, config files). Root `CONTRIBUTING.md`
points to the published site. Follow them; don't duplicate them here.

## Essential commands

```bash
make run ARGS="<args>"        # run from source (ARGS uppercase; build helpers first)
make textual                  # run the Textual TUI in dev mode
make build                    # all binaries -> dist/ (needs Wine for redirector)
PYTHONPATH=src/mo2-lint:src uv run --locked python -m unittest discover -s tests  # unit tests (as CI runs them)
docker compose -f ./docker/docker-compose.yml up --build  # multi-distro suite
uv run pre-commit run --all-files   # same gates CI runs (format-check.yml)
```

## Non-negotiables

1. **Conventional Commits** — enforced by the `commit-msg` hook; CI rejects
   anything else. One logical change per commit; split refactors from behavior.
2. **Ruff clean** — config in `pyproject.toml`. No new `--hidden-import`
   needs without updating the `Makefile` target.
3. **Loguru discipline** — `TRACE` data, `DEBUG` flow, `INFO` progress,
   `CRITICAL` + `raise SystemExit(1)` fatal (see `conventions.md`).
4. **YAML schema care** — bump `schema` in `configs/*.yml` only for breaking
   field additions; per-launcher mappings must cover all launchers.
5. **Protontricks noise** — new filter pattern requires a unit test first
   (`tests/test_protontricks_filters.py`).
6. **Keep `docs/llm/` current** — architecture/workflow/convention changes
   update the matching file in the same series.
