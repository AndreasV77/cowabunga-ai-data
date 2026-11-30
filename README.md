# Cowabunga AI Data

Compact, source-bound reference vocabulary for **Suno prompting in song-writing chats**:
what a term means, which input field it belongs to (style, exclude, lyrics, settings),
which model scope a source claims for it, and where sources disagree.

This is a dataset, not an app and not a prompt generator. It is the data companion
of [Cowabunga AI](https://github.com/AndreasV77/cowabunga-ai).

## Status and support

Provided **as is, without support**. [Issues](https://github.com/AndreasV77/cowabunga-ai-data/issues)
are open for three things only, each with its own form: license and integration requests,
source suggestions, and corrections of existing entries. Questions about prompting or
help with individual songs are not answered there.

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

- Cowabunga AI Data's own contributions (editorial meanings, annotations, crosschecks,
  selection and structure, schema, tooling): **Cowabunga AI Data Personal Use and
  Integration License 1.0**, see `LICENSE`. Same terms as
  [Cowabunga AI](https://github.com/AndreasV77/cowabunga-ai/blob/master/LICENSE),
  adapted to a dataset. Source-available, not an open-data license.
- Free: personal use, private modifications, attaching exports to your own chats,
  projects and assistants, and publishing and monetizing your own creative work.
- Prior written permission required: putting the dataset or a substantial part of it
  into a tool, bot, MCP service, shared assistant, product or training set used by
  others, and redistributing it, including free offerings. Ask through
  [Issues](https://github.com/AndreasV77/cowabunga-ai-data/issues) with the
  license request form. Opening an issue is not permission.
- Third-party excerpts and their adaptations keep their source license; each entry states
  it in `license`, obligations are listed in `NOTICE.md`. Those permissions are not
  restricted by our license.
- Version 0.1.0 (2026-11-28) was published under CC0 1.0. That dedication stays valid
  for that version; later versions use the license above.
