#!/usr/bin/env python3
"""Cowabunga AI Data: validate and export.

  python tools/build.py validate
  python tools/build.py notice                 # regenerate NOTICE.md
  python tools/build.py public                 # -> dist/public/
  python tools/build.py personal [--vault DIR] # -> <vault>/_export/

The public export and validation use only the standard library.
The personal export reads practitioner entries from Markdown files in the
vault folder (one ```yaml block per entry) and needs PyYAML.
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

KINDS = {"term", "phrase", "tag", "guidance", "setting", "mechanism"}
FIELDS = {"style", "exclude", "lyrics", "settings", "general"}
AREAS = {"suno_application", "music_reference"}
VISIBILITY = {"public", "personal", "private"}
ORIGINS = {"external", "practitioner", "hypothesis"}
OWN_STATUS = {"⚪", "🔶", "✅", "🔴"}
RELATIONS = {"confirms", "contradicts", "narrows", "extends"}
CONFLICT_ASSESSMENTS = {"tension", "conflict"}
CORE_MODELS = {"v6", "v6-wild", "v6-mini", "avs", "fst"}
CORE_BUDGET_BYTES = 80_000
REQUIRED = ["id", "term", "kind", "field", "area", "models", "meaning",
            "evidence", "refs", "visibility", "license"]


class Problems:
    def __init__(self):
        self.errors, self.notes = [], []

    def err(self, msg):
        self.errors.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    def report(self):
        for n in self.notes:
            print(f"note: {n}")
        for e in self.errors:
            print(f"ERROR: {e}")
        return not self.errors


def read_jsonl(path):
    rows = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            rows.append((f"{path.name}:{no}", json.loads(line)))
    return rows


def load_repo():
    dataset = json.loads((ROOT / "dataset.json").read_text(encoding="utf-8"))
    sources = {}
    for p in sorted((ROOT / "sources").glob("*.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        sources[m["id"]] = m
    entries = []
    for p in sorted((ROOT / "entries").glob("*.jsonl")):
        entries += read_jsonl(p)
    crosschecks = []
    for p in sorted((ROOT / "crosschecks").glob("*.jsonl")):
        crosschecks += read_jsonl(p)
    return dataset, sources, entries, crosschecks


def check_entry(where, e, probs, sources, in_repo):
    for k in REQUIRED:
        if k not in e:
            probs.err(f"{where}: missing field '{k}'")
            return
    if e["kind"] not in KINDS:
        probs.err(f"{where} {e['id']}: kind '{e['kind']}'")
    if e["field"] not in FIELDS:
        probs.err(f"{where} {e['id']}: field '{e['field']}'")
    if e["area"] not in AREAS:
        probs.err(f"{where} {e['id']}: area '{e['area']}'")
    if e["visibility"] not in VISIBILITY:
        probs.err(f"{where} {e['id']}: visibility '{e['visibility']}'")
    if not isinstance(e["models"], list):
        probs.err(f"{where} {e['id']}: models must be a list")
    ev = e["evidence"]
    origin = ev.get("origin")
    if origin not in ORIGINS:
        probs.err(f"{where} {e['id']}: evidence.origin '{origin}'")
    if in_repo:
        # Separation guard: the repository holds external material only.
        if origin != "external":
            probs.err(f"{where} {e['id']}: non-external entry in repository")
        src = e["id"].split(":", 1)[0]
        m = sources.get(src)
        if not m:
            probs.err(f"{where} {e['id']}: no source manifest '{src}'")
            return
        if e["license"] != m["license"]:
            probs.err(f"{where} {e['id']}: license differs from manifest")
        if e["visibility"] != m["visibility"]:
            probs.err(f"{where} {e['id']}: visibility differs from manifest")
        for r in e["refs"]:
            if r.get("source") not in sources:
                probs.err(f"{where} {e['id']}: ref to unknown source")
    else:
        if not e["id"].startswith("own:"):
            probs.err(f"{where} {e['id']}: vault entries need the 'own:' prefix")
        if origin == "practitioner":
            if not ev.get("contributor"):
                probs.err(f"{where} {e['id']}: practitioner entry without contributor")
            if ev.get("status") not in OWN_STATUS:
                probs.err(f"{where} {e['id']}: status must be one of ⚪ 🔶 ✅ 🔴")
        if e["visibility"] == "public":
            probs.err(f"{where} {e['id']}: own entries are never public")
        for o in e.get("overlays") or []:
            if o.get("relation") not in RELATIONS:
                probs.err(f"{where} {e['id']}: overlay relation '{o.get('relation')}'")


def validate(dataset, sources, entries, crosschecks, vault=None):
    probs = Problems()
    ids = {}
    for where, e in entries:
        check_entry(where, e, probs, sources, in_repo=True)
        if e.get("id") in ids:
            probs.err(f"{where}: duplicate id {e.get('id')}")
        ids[e.get("id")] = e
    for sid, m in sources.items():
        if m.get("visibility") not in {"public", "personal"}:
            probs.err(f"source {sid}: visibility must be public or personal")
        for k in ("repository", "revision", "license", "license_url", "attribution"):
            if not m.get(k):
                probs.err(f"source {sid}: missing {k}")
    for where, c in crosschecks:
        missing = [r for r in c["record_ids"] if r not in ids]
        if missing:
            probs.note(f"{c['id']}: refers to records not in this dataset: {', '.join(missing)}")
    if vault is not None:
        v_entries, v_conflicts = vault
        for where, e in v_entries:
            check_entry(where, e, probs, sources, in_repo=False)
            if e.get("id") in ids:
                probs.err(f"{where}: duplicate id {e.get('id')}")
            ids[e.get("id")] = e
        for where, e in v_entries:
            for o in e.get("overlays") or []:
                if o.get("target") not in ids:
                    probs.err(f"{where} {e['id']}: overlay target '{o.get('target')}' not found")
        for where, c in v_conflicts:
            for r in c.get("about", []):
                if r not in ids:
                    probs.err(f"{where} {c['id']}: 'about' id '{r}' not found")
    return probs


# ---------------------------------------------------------------- vault

YAML_BLOCK = re.compile(r"```yaml\s*\n(.*?)\n```", re.S)


def load_vault(vault_dir):
    try:
        import yaml
    except ImportError:
        sys.exit("The personal export needs PyYAML: python -m pip install pyyaml")
    entries, conflicts = [], []
    for p in sorted(vault_dir.glob("*.md")):
        if p.name.startswith("_") or p.name == "Befund-Eingang.md":
            continue
        text = p.read_text(encoding="utf-8")
        for no, block in enumerate(YAML_BLOCK.findall(text), 1):
            obj = yaml.safe_load(block)
            if not isinstance(obj, dict) or "id" not in obj:
                continue
            where = f"{p.name}#{no}"
            if str(obj["id"]).startswith("conflict:"):
                conflicts.append((where, obj))
            else:
                entries.append((where, obj))
    return entries, conflicts


# ---------------------------------------------------------------- render

def in_core(e):
    if e["evidence"].get("origin") == "hypothesis":
        return False
    models = set(e["models"])
    return not models or bool(models & CORE_MODELS)


def models_label(e):
    if not e["models"]:
        return "model?"
    if set(e["models"]) == {"v6", "v6-wild", "v6-mini"}:
        return "v6-family"
    return ",".join(e["models"])


def evidence_label(e):
    ev = e["evidence"]
    if ev["origin"] == "external":
        n = ev.get("sources", 1)
        return f"EXT{'2+' if n >= 2 else '1'} {ev.get('status') or ''}".strip()
    if ev["origin"] == "practitioner":
        n = ev.get("n")
        return f"OWN{ev.get('status')}" + (f" n={n}" if n else "")
    return "HYP"


def entry_line(e, conflict_ids):
    s = f"- **{e['term']}** · {e['field']} · {models_label(e)} · {evidence_label(e)} — {e['meaning']}"
    if e.get("caveat"):
        s += f" ⚠ {e['caveat']}"
    if conflict_ids:
        s += " ⇄ " + ", ".join(sorted(conflict_ids))
    return s + f" `{e['id']}`"


def render_markdown(title, dataset, entries, crosschecks, vault_conflicts):
    overlays = {}
    for e in entries:
        for o in e.get("overlays") or []:
            overlays.setdefault(o["target"], []).append((o["relation"], e))
    conflicts_of = {}
    for c in crosschecks:
        if c["assessment"] in CONFLICT_ASSESSMENTS:
            for r in c["record_ids"]:
                conflicts_of.setdefault(r, set()).add(c["id"])
    for c in vault_conflicts:
        for r in c.get("about", []):
            conflicts_of.setdefault(r, set()).add(c["id"])
    overlay_only = {id(e) for e in entries if e.get("overlays")}

    out = [f"# {title}", "",
           f"Dataset {dataset['version']} · built {datetime.date.today().isoformat()}",
           "",
           "Legend: EXT1 = one external source · EXT2+ = several · OWN ✅🔶⚪🔴 = practitioner experience "
           "(n = cases) · model? = model unspecified · v6-family = v6, v6-wild, v6-mini · ⇄ = see conflicts. "
           "Nothing here is an independent test of Suno behaviour.", ""]
    groups = {}
    for e in entries:
        if not in_core(e) or id(e) in overlay_only:
            continue
        groups.setdefault((e["area"], e["field"], e.get("category") or "other"), []).append(e)
    last_area = last_field = None
    for (area, field, cat) in sorted(groups):
        if area != last_area:
            out += ["", f"## {area}"]
            last_area, last_field = area, None
        if field != last_field:
            out += ["", f"### field: {field}"]
            last_field = field
        out += ["", f"#### {cat}"]
        for e in sorted(groups[(area, field, cat)], key=lambda x: x["term"].lower()):
            out.append(entry_line(e, conflicts_of.get(e["id"], set())))
            for rel, o in overlays.get(e["id"], []):
                out.append(f"  - ↳ {rel}: {evidence_label(o)} — {o['meaning']} `{o['id']}`")
    conflicts = [c for c in crosschecks if c["assessment"] in CONFLICT_ASSESSMENTS]
    if conflicts or vault_conflicts:
        out += ["", "## Conflicts", ""]
        for c in conflicts:
            out.append(f"- `{c['id']}` {c['topic']}: {c['conclusion']} Limit: {c['evidence_limit']}")
        for c in vault_conflicts:
            pos = " | ".join(p.get("claim", "") for p in c.get("positions", []))
            dim = f" Dimension: {c['dimension']}." if c.get("dimension") else ""
            dec = f" Decision: {c['decision']}." if c.get("decision") else ""
            out.append(f"- `{c['id']}` {pos}{dim}{dec}")
    return "\n".join(out) + "\n"


def render_notice(sources, include):
    out = ["# Notices", "",
           "Cowabunga AI Data's own contributions (editorial meanings, annotations, crosschecks, "
           "selection, structure, index, schema, tooling) are licensed under the Cowabunga AI "
           "Data Personal Use and Integration License 1.0, see LICENSE. Version 0.1.0 was "
           "published under CC0 1.0. "
           "Third-party material keeps its own license; the obligations below apply to it. "
           "No endorsement by any source is implied. Not affiliated with Suno.", ""]
    for sid in sorted(sources):
        m = sources[sid]
        if m["visibility"] not in include:
            continue
        out += [f"## {m['name']}", "",
                f"- Source: {m['repository']}",
                f"- Revision: {m['revision']}",
                f"- License: {m['license']} — {m['license_url']}",
                f"- Attribution: {m['attribution']}",
                f"- Changes: {m['changes']}", ""]
        if m.get("license_text"):
            out += ["```text", m["license_text"].rstrip(), "```", ""]
    return "\n".join(out)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def size_report(path):
    b = path.stat().st_size
    flag = "" if b <= CORE_BUDGET_BYTES else f"  (over the {CORE_BUDGET_BYTES} byte guideline)"
    print(f"{path.name}: {b} bytes, ~{b // 4} tokens{flag}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["validate", "notice", "public", "personal"])
    ap.add_argument("--vault", help="vault folder with practitioner entries")
    args = ap.parse_args()

    dataset, sources, entries, crosschecks = load_repo()
    vault = None
    vault_dir = None
    if args.command == "personal":
        vault_dir = args.vault
        if not vault_dir:
            cfg = ROOT / "local.json"
            if cfg.exists():
                vault_dir = json.loads(cfg.read_text(encoding="utf-8")).get("vault_data_dir")
        if not vault_dir:
            sys.exit("Set --vault or vault_data_dir in local.json")
        vault_dir = pathlib.Path(vault_dir)
        vault = load_vault(vault_dir)

    probs = validate(dataset, sources, entries, crosschecks, vault)
    ok = probs.report()
    print(f"{len(entries)} repository entries, {len(sources)} sources, {len(crosschecks)} crosschecks"
          + (f", {len(vault[0])} vault entries, {len(vault[1])} vault conflicts" if vault else ""))
    if not ok:
        sys.exit(1)

    repo_entries = [e for _, e in entries]
    cross = [c for _, c in crosschecks]

    if args.command == "validate":
        return
    if args.command == "notice":
        # The repository notice covers every source stored here, including
        # personal-only ones; the public export notice covers public sources only.
        write(ROOT / "NOTICE.md", render_notice(sources, {"public", "personal"}))
        print("NOTICE.md written")
        return
    if args.command == "public":
        pub = [e for e in repo_entries if e["visibility"] == "public"]
        pub_ids = {e["id"] for e in pub}
        pub_cross = [c for c in cross if any(r in pub_ids for r in c["record_ids"])]
        out = DIST / "public"
        write(out / "cowabunga-ai-data.json",
              json.dumps({"dataset": dataset, "entries": pub, "crosschecks": pub_cross},
                         ensure_ascii=False, indent=1) + "\n")
        write(out / "cowabunga-ai-data.md",
              render_markdown("Cowabunga AI Data — public export", dataset, pub, pub_cross, []))
        write(out / "NOTICE.md", render_notice(sources, {"public"}))
        for name in ("LICENSE", "README.md"):
            write(out / name, (ROOT / name).read_text(encoding="utf-8"))
        print(f"public export: {len(pub)} entries -> {out}")
        size_report(out / "cowabunga-ai-data.md")
        return
    if args.command == "personal":
        v_entries = [e for _, e in vault[0] if e["visibility"] != "private"]
        v_conflicts = [c for _, c in vault[1] if c.get("visibility") != "private"]
        allp = repo_entries + v_entries
        out = vault_dir / "_export"
        write(out / "persönlich.json",
              json.dumps({"dataset": dataset, "entries": allp, "crosschecks": cross,
                          "conflicts": v_conflicts}, ensure_ascii=False, indent=1) + "\n")
        write(out / "persönlich.md",
              render_markdown("Cowabunga AI Data — personal export", dataset, allp, cross, v_conflicts))
        print(f"personal export: {len(allp)} entries -> {out}")
        size_report(out / "persönlich.md")


if __name__ == "__main__":
    main()
