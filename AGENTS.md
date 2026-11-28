# Cowabunga AI Data — agent rules

- This repository holds **external material only** (`evidence.origin: external`).
  Practitioner experience, overlays and personal conflicts live outside the repository
  and must never be committed here. `tools/build.py validate` enforces this.
- IDs are stable (`<source>:<slug>`). Renaming or removing an ID is a breaking change:
  bump the major version in `dataset.json` and note it in `CHANGELOG.md`.
- Keep publisher labels, excerpts, revisions and license data verbatim. Do not upgrade
  evidence: no `independently_verified: true` without an actual independent test.
- `models: []` means unspecified. Never infer a model scope.
- Every entry's `license` must match its source manifest. Personal-only sources
  (`visibility: personal`, e.g. Open Music Theory, CC BY-SA 4.0) never enter the public export.
- English for entries. One short sentence per `meaning`.
- Run `python tools/build.py validate` before committing; regenerate `NOTICE.md` with
  `python tools/build.py notice` when a source manifest changes.
- Record changes in `CHANGELOG.md`.
