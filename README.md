# Cowabunga AI Data

Compact, source-bound reference vocabulary for **Suno prompting in song-writing chats**:
what a term means, which input field it belongs to (style, exclude, lyrics, settings),
which model scope a source claims for it, and where sources disagree.

This is a dataset, not an app and not a prompt generator. It is the data companion
of [Cowabunga AI](https://github.com/AndreasV77/cowabunga-ai).

## Status and support

Provided **as is, without support**. There is no issue tracker and no contact channel
for this dataset. Use it, fork it, adapt it, as the licenses below allow.

Nothing in this dataset is an independent test of Suno behaviour. Entries carry the
publisher's own labels (for example `working_hypothesis`, `source_claim`) verbatim;
`independently_verified` is `false` throughout. Not affiliated with Suno.

## Contents

| Path | What |
|---|---|
| `entries/<source>.jsonl` | one entry per line; ID `<source>:<slug>` |
| `sources/<source>.json` | repository, revision, license, attribution, change notice, file hashes |
| `crosschecks/*.jsonl` | editorial comparisons between sources; `tension`/`conflict` are shown as conflicts |
| `schema/` | JSON Schemas (draft-07) for entries, sources and crosschecks |
| `tools/build.py` | validation and exports (standard library only for the public export) |
| `NOTICE.md` | third-party attribution and license notices |

Sources: Suno v6 Cookbook (CC BY 4.0), Suno Band Manager (MIT), LIL SYNN's Complete
Suno V6 Guide (CC0). Each entry quotes the exact source excerpt with revision and path.

## Entry, short form

```text
- **soft upright bass** · style · v6 · EXT1 working_hypothesis — An acoustic upright-bass role with restrained attack or level.
```

`model?` means the source names no model; it is not inferred. `EXT1` means one external
source; agreement between publishers is not treated as independent confirmation.

## Build

```text
python tools/build.py validate
python tools/build.py public      # dist/public/: JSON, Markdown, NOTICE, LICENSE
```

The Markdown export is meant to be attached to a chat or a project as reference material.

## Licenses

- Cowabunga AI Data's own contributions (editorial meanings, structure, schema, tooling):
  **CC0 1.0**, see `LICENSE`.
- Third-party excerpts and their adaptations keep their source license; each entry states
  it in `license`, obligations are listed in `NOTICE.md`.
