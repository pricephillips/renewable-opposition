"""Group leads: organization names in contested project text that the record
does not yet list as an opposition group (R1, R2).

Only 35 renewables opposition groups were named with a source on the record
(December 2026), while the project descriptions carried from the Sabin
Center report name many more ("residents formed Save Our Rural Town").
This script lists those names as leads, so a reading agent can find a source
that names the group and the record-editor can add a
data/review/group_candidates.csv row once a blind reviewer agrees. A lead is
never published: the build reads only group_candidates rows whose source was
opened or archived (group_registry.py).

What counts as a lead. A run of capitalized words in the description or the
long description that either holds an organization word (Coalition,
Alliance, Association, Citizens, Neighbors, Society, Conservancy, Committee,
Council, Group, League, Network, Federation, Foundation, Preservation,
Advocates, Defenders, Watch) or opens with a cause word (Save, Stop,
Protect, Preserve, Keep, No, Friends of). Names that config/
opposition_tracking.json not_groups marks as a public body, a utility or a
business are left out, as are government bodies (opposition_groups.GOVERNMENT)
and generic labels (group_registry.is_generic). A name already on the
record, in group_candidates.csv or held in group_review.csv is not a lead.
A lead can still be a national organization or a body that supports a
project; the reading agent decides from the source, and only an opponent is
written.

Output (rewritten on every build by build_seed_outputs.py):
  data/review/group_worklist.csv  one row per (project, name), the projects
                                  with the most leads first

Usage
  python scripts/group_leads.py              rebuild from the published files
  python scripts/group_leads.py --selftest
"""
from __future__ import annotations

import json
import re
import sys

import group_registry as gr
import opposition_groups as og
from common import PROCESSED_DIR, REVIEW_DIR, ROOT, read_csv, write_csv

OUT = REVIEW_DIR / "group_worklist.csv"
CONFIG = ROOT / "config" / "opposition_tracking.json"
FIELDS = ["source_record_id", "id", "project_name", "state", "county_fips", "group_name", "excerpt",
          "record_source_url", "leads_on_project"]

ORG_WORDS = r"(?:Coalition|Alliance|Association|Citizens|Neighbors|Neighbours|Society|Conservancy|Committee|" \
            r"Council|Group|League|Network|Federation|Foundation|Preservation|Advocates|Defenders|Watch)"
CAUSE_START = re.compile(r"^(?:Save|Stop|Protect|Preserve|Keep|No|Friends of)\b")
_CONNECT = {"of", "for", "the", "and", "on", "in", "to", "&", "against"}
_WORD = re.compile(r"[A-Z][\w'’.-]*|&|of|for|the|and|on|in|to|against")
_LEAD_NOISE = re.compile(r"^(?:The|In|On|By|After|When|While|A|An|Local|Several|Some|Many|Two|Three|Nonprofit|"
                         r"January|February|March|April|May|June|July|August|September|October|November|"
                         r"December|\S+-based)\s+")
_ACRONYM = re.compile(r"\s+[A-Z]{3,6}$")


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def not_group_patterns(cfg: dict | None = None) -> list[re.Pattern]:
    if cfg is None:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    return [re.compile(p, re.I) for p in cfg.get("not_groups", [])]


def _runs(text: str):
    """Runs of capitalized words joined by connectors, with their sentence."""
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"])", text):
        tokens = re.finditer(r"\S+", sent)
        run = []
        for m in tokens:
            raw = m.group(0)
            word = raw.strip("“”\"(),;:")
            end = raw[-1] in ".,;:)”\"" if raw else False
            if word and (word[0].isupper() or (run and word in _CONNECT)) and _WORD.fullmatch(word.rstrip(".")):
                run.append(word.rstrip("."))
            else:
                if run:
                    yield run, sent
                run = []
                continue
            if end:
                yield run, sent
                run = []
        if run:
            yield run, sent


def candidates(text: str, patterns=()) -> list[tuple[str, str]]:
    """[(name, sentence)] organization-shaped names in text."""
    out, seen = [], set()
    for run, sent in _runs(_s(text)):
        while run and run[-1] in _CONNECT:
            run = run[:-1]
        while run and run[0].lower() in _CONNECT:
            run = run[1:]
        name = re.sub(r"[’']s$", "", " ".join(run))
        while _LEAD_NOISE.match(name) or name.split(" ", 1)[0].lower() in _CONNECT:
            name = name.split(" ", 1)[1] if " " in name else ""
        if len(name.split()) >= 3:
            name = _ACRONYM.sub("", name)  # "Preserve Knox County PKC"
        first = name.split()[0] if name else ""
        if len(name.split()) >= 3 and name.split()[-1] == first:
            name = name.rsplit(" ", 1)[0]  # "Friends of Maine Mountains Friends"
        if len(name.split()) < 2:
            continue
        if not (re.search(r"\b" + ORG_WORDS + r"\b", name) or CAUSE_START.search(name)):
            continue
        if not og.is_group(name) or any(p.search(name) for p in patterns):
            continue
        k = gr.key(name)
        if k in seen:
            continue
        seen.add(k)
        out.append((name, sent.strip()[:300]))
    return out


def build(projects, group_candidates, held, patterns) -> list[dict]:
    on_record = {}
    for r in group_candidates:
        on_record.setdefault(_s(r.get("source_record_id")), set()).add(gr.key(r.get("group_name")))
    for r in held:
        on_record.setdefault(_s(r.get("record")), set()).add(gr.key(r.get("group_name")))
    out = []
    for p in projects:
        sid, pid = _s(p.get("source_record_id")), _s(p.get("id"))
        known = {gr.key(g) for g in gr.split(p.get("opposition_groups"))}
        known |= on_record.get(sid, set()) | on_record.get(pid, set())
        text = " ".join(_s(p.get(c)) for c in ("description", "long_description"))
        found = [(n, s) for n, s in candidates(text, patterns)
                 if gr.key(n) not in known and not any(gr.key(n) in k or k in gr.key(n) for k in known if k)]
        for n, s in found:
            out.append({"source_record_id": sid, "id": pid, "project_name": _s(p.get("project_name")),
                        "state": _s(p.get("state")), "county_fips": _s(p.get("county_fips")), "group_name": n,
                        "excerpt": s, "record_source_url": _s(p.get("source_url")),
                        "leads_on_project": len(found)})
    out.sort(key=lambda r: (-r["leads_on_project"], r["state"], r["project_name"], r["group_name"]))
    return out


def run(projects, write=True) -> int:
    rows = build(projects, read_csv(gr.CANDIDATES_PATH), read_csv(gr.REVIEW_PATH), not_group_patterns())
    if write:
        write_csv(OUT, rows, FIELDS)
    return len(rows)


def selftest() -> int:
    pats = not_group_patterns({"not_groups": [r"\b(?:town|city|county) council\b", r"\bsiting council\b"]})
    text = ("Residents formed Save Our Rural Town and filed suit. The Acton Town Council voted. "
            "Friends of Livermore asserted that the project violated Alameda County rules. "
            "The Connecticut Siting Council approved it. In July the Kentucky Resources Council objected. "
            "Local residents spoke.")
    names = [n for n, _ in candidates(text, pats)]
    projects = [{"id": "p1", "source_record_id": "REC-1", "state": "CA", "description": text,
                 "opposition_groups": "Kentucky Resources Council", "source_url": "https://r.example/1"}]
    rows = build(projects, [{"source_record_id": "REC-1", "group_name": "Friends of Livermore"}], [], pats)
    checks = [
        ("cause name found and trimmed", "Save Our Rural Town" in names),
        ("Friends of name stops at the verb", "Friends of Livermore" in names),
        ("town council left out", not any("Town Council" in n for n in names)),
        ("siting council left out", not any("Siting" in n for n in names)),
        ("leading connector words dropped", "Kentucky Resources Council" in names),
        ("generic residents not a lead", not any("residents" in n.lower() for n in names)),
        ("name on the record not a lead", not any(r["group_name"] == "Kentucky Resources Council" for r in rows)),
        ("name in group_candidates not a lead", not any(r["group_name"] == "Friends of Livermore" for r in rows)),
        ("lead keeps the record's source", rows and rows[0]["record_source_url"] == "https://r.example/1"),
    ]
    bad = [c for c, ok in checks if not ok]
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed  {names}")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    n = run(read_csv(PROCESSED_DIR / "contested_projects.csv"))
    print(f"Group leads: {n} name(s) written to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
