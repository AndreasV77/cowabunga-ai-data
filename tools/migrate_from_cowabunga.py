#!/usr/bin/env python3
"""One-off migration of reviewed selections from a Cowabunga AI checkout.

Reads curations, source manifests and crosschecks from a local cowabunga-ai
checkout and writes sources/*.json, entries/*.jsonl and crosschecks/*.jsonl.
Content is converted, not re-reviewed: wording, meanings, evidence labels and
excerpts are carried over unchanged. Recipes are not migrated.

Usage: python tools/migrate_from_cowabunga.py ../cowabunga-ai
"""
import argparse
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

MIT_TEXT = """MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

SOURCES = {
    "cookbook": {
        "curation": "curations/cookbook.json",
        "manifest": "sources/cookbook-expanded-snapshot.json",
        "name": "Suno v6 Cookbook",
        "attribution": "MJorgin and the Suno v6 Cookbook contributors",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "area": "suno_application",
        "visibility": "public",
    },
    "band-manager": {
        "curation": "curations/band-manager.json",
        "manifest": "sources/band-manager-snapshot.json",
        "name": "Suno Band Manager",
        "attribution": "suno-band-manager contributors (zarlor/suno-band-manager)",
        "license_url": "https://opensource.org/license/mit",
        "license_text": MIT_TEXT,
        "area": "suno_application",
        "visibility": "public",
    },
    "lil-synn": {
        "curation": "curations/lil-synn.json",
        "manifest": "sources/lil-synn-snapshot.json",
        "name": "LIL SYNN's Complete Suno V6 Guide",
        "attribution": "LIL SYNN (LILSYNNOFFICIAL)",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "area": "suno_application",
        "visibility": "public",
    },
    "omt-v1": {
        "curation": "curations/workflow/omt-v1-harmony.json",
        "manifest": "sources/omt-v1-harmony-snapshot.json",
        "name": "Open Music Theory (first edition)",
        "attribution": (
            "Original authors: Kris Shaffer, Bryn Hughes and Brian Moseley. "
            "Editors: Kris Shaffer and Robin Wharton. Publisher: Hybrid Pedagogy "
            "Publishing; Open Music Theory contributors."
        ),
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "area": "music_reference",
        "visibility": "personal",
    },
}

FIELD = {
    "style": "style",
    "lyrics": "lyrics",
    "exclude_styles": "exclude",
    "settings": "settings",
    None: "general",
}

CONVERSION_NOTE = (
    "Converted to the Cowabunga AI Data JSONL format on 2026-11-28; "
    "wording, meanings, evidence labels and excerpts unchanged."
)


def dump_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")


def dump_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def convert_entry(src_id, cfg, manifest, raw):
    ev = raw.get("evidence", {})
    term = raw["text"]
    kind = raw["kind"]
    if kind == "term" and term.startswith("["):
        kind = "tag"
    evidence = {
        "origin": "external",
        "sources": 1,
        "status": ev.get("status"),
        "label": ev.get("source_label"),
        "independently_verified": bool(ev.get("independently_verified", False)),
        "model_basis": ev.get("model_basis", "unspecified"),
        "test_count": ev.get("test_count"),
        "context": ev.get("context"),
    }
    if ev.get("information_role"):
        evidence["information_role"] = ev["information_role"]
    entry = {
        "id": f"{src_id}:{raw['id']}",
        "term": term,
        "kind": kind,
        "field": FIELD[raw.get("input_field")],
        "area": cfg["area"],
        "category": raw.get("category"),
        "models": list(ev.get("model_scope") or []),
        "meaning": raw["meaning"],
        "evidence": evidence,
        "refs": [
            {
                "source": src_id,
                "revision": manifest["revision"],
                "path": raw["path"],
                "excerpt": raw["excerpt"],
                "file_sha256": manifest["files"].get(raw["path"]),
            }
        ],
        "visibility": cfg["visibility"],
        "license": manifest["license"],
    }
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cowabunga", help="path to a cowabunga-ai checkout")
    args = ap.parse_args()
    cw = pathlib.Path(args.cowabunga)
    all_ids = set()
    for src_id, cfg in SOURCES.items():
        curation_path = cw / cfg["curation"]
        curation_bytes = curation_path.read_bytes()
        curation = json.loads(curation_bytes.decode("utf-8"))
        manifest = json.loads((cw / cfg["manifest"]).read_text(encoding="utf-8"))
        out_manifest = {
            "id": src_id,
            "name": cfg["name"],
            "repository": manifest["repository"],
            "revision": manifest["revision"],
            "license": manifest["license"],
            "license_url": cfg["license_url"],
            "attribution": cfg["attribution"],
            "changes": (curation.get("changes") or "").strip() + " " + CONVERSION_NOTE,
            "orientation": curation.get("orientation", "unspecified"),
            "orientation_excerpt": curation.get("orientation_excerpt"),
            "retrieved_at": manifest.get("retrieved_at"),
            "visibility": cfg["visibility"],
            "files": manifest["files"],
            "migrated_from": {
                "repository": "https://github.com/AndreasV77/cowabunga-ai",
                "curation": cfg["curation"],
                "curation_sha256": hashlib.sha256(curation_bytes).hexdigest(),
            },
        }
        if cfg.get("license_text"):
            out_manifest["license_text"] = cfg["license_text"]
        rows = [convert_entry(src_id, cfg, manifest, e) for e in curation["entries"]]
        for r in rows:
            if r["id"] in all_ids:
                raise SystemExit(f"duplicate id {r['id']}")
            all_ids.add(r["id"])
        dump_json(ROOT / "sources" / f"{src_id}.json", out_manifest)
        dump_jsonl(ROOT / "entries" / f"{src_id}.jsonl", rows)
        print(f"{src_id}: {len(rows)} entries")

    cc = json.loads((cw / "reviews/v6-crosschecks.json").read_text(encoding="utf-8"))
    rows = []
    for case in cc["cases"]:
        rows.append(
            {
                "id": f"crosscheck:{case['id']}",
                "topic": case["topic"],
                "assessment": case["assessment"],
                "record_ids": case["record_ids"],
                "conclusion": case["conclusion"],
                "evidence_limit": case["evidence_limit"],
                "primary_links": case.get("primary_links", []),
                "independent_test_confirmation": case.get("independent_test_confirmation", False),
                "reviewed_on": cc.get("reviewed_on"),
            }
        )
    dump_jsonl(ROOT / "crosschecks" / "v6-crosschecks.jsonl", rows)
    print(f"crosschecks: {len(rows)}")


if __name__ == "__main__":
    main()
