---
title: LLM Reference
layout: default
nav_exclude: true
description: "Internal reference for LLM agents working on MO2-LINT. Not user-facing."
---

# LLM Reference (Internal)

This directory is for **LLM agents**, not end users. User-facing docs live
under `docs/` (Getting Started, CLI Guide, Game Guides, Contributing).
Read the files here before making code changes.

## Index

| File | Covers |
|:--|:--|
| [Architecture](./architecture) | Binaries, `src/` layout, install command flow, global state (`variables.py`, `state_file.py`), `internal_file()`. |
| [Workflows](./workflows) | Dev setup, `make run`, PyInstaller builds, unit + Docker tests, pre-commit, Conventional Commits, PR rules. |
| [Conventions](./conventions) | Python/Ruff style, loguru logging, Click CLI patterns, error handling, YAML config rules, protontricks output filtering. |

## Rules for agents

1. **Read before editing.** Check `architecture.md` and `conventions.md`
   before touching `src/`; check `workflows.md` before running builds/tests.
2. **Keep it atomic.** One logical change per commit, Conventional Commits
   subject line (enforced by pre-commit `commit-msg` hook).
3. **Keep this directory current.** If a change alters architecture, workflow,
   or conventions, update the matching file in the same PR/commit series.
4. **Never publish.** Files here carry `nav_exclude: true` and are never
   linked from user docs. The site builds with Docusaurus from `docs/` via
   the external `docs.furglitch.com` repo (`pages.yml` dispatch) — there is
   no in-repo site config that enumerates pages, so staying unlinked is what
   keeps this directory out of the published site.
5. **Leave unrelated work alone.** Untracked or unrelated modified files
   (e.g. someone else's draft) are not yours to commit or delete.
