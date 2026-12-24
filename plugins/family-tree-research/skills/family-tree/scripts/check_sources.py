#!/usr/bin/env python3
"""check_sources.py — the independent check of a round's sources, done by another agent than the one that searched.

  records <rounds> <tree.ged> --rounds 12-15    fetch every Open Archives record these rounds cite and lay it next to the
                                                round: does it exist, does the date agree, are the people in it, is it
                                                the right person's record? Prints what to look at (--report writes it).
  sheet <rounds> <tree.ged> --rounds 12-15      a random pick of parent links to read again, WITHOUT what the round says:
        --n 12 --out sheet.md --key key.json    read the records first, write down what you see, then open the key.
  done <rounds> --rounds 12-15 --by <who>       record that these rounds were checked, after the mistakes were fixed
        --read 12 --errors 2 --note "..."       (goes into <rounds>/checks.json)
  status <rounds>                               which rounds nobody checked yet, or changed since their check
                                                (exit code 1 if there are any)

Dutch names also work: archiefstukken, leeslijst, klaar; --rondes, --lijst, --sleutel, --door, --gelezen, --fouten, --notitie.
What `records` lists is something to look at, not yet a mistake: an index has its own errors, a birth date is not a
baptism date, and Theodorus is Dirk. Look at the scan before you change anything. Records elsewhere than Open Archives
are counted, not fetched: those only get checked by reading them.
Standard library only; Python 3.8+. Fetched records are kept in the system's temp folder.
"""
import argparse
import concurrent.futures
import datetime
import difflib
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archives as ar  # noqa: E402
import gedcom_tool as gt  # noqa: E402

g = gt.g
OA_URL = re.compile(r"open(?:archieven|arch)\.(?:nl|eu|com)/(?:[a-z]{2}/)?([a-z][a-z0-9]{1,5}:[0-9A-Za-z{}_-]+)")
CACHE = os.path.join(tempfile.gettempdir(), "family-tree-research-records")
DOUBT = re.compile(r"probabl|possibl|namesake|uncertain|waarschijnlijk|mogelijk|misschien|naamgeno|onzeker|vermoedelijk", re.I)

T = {
    "en": {"title": "Source check, rounds {r}", "sum": "{n} citations of {u} Open Archives records checked, {o} citations elsewhere (only checked by reading).",
           "none": "Nothing stands out.", "look": "To look at",
           "missing": "record not found or empty", "failed": "could not be fetched, try again", "date": "date: the round has {a}, the record {b}",
           "name": "not in the record: {a}", "person": "is this the right record? {a} is not in it",
           "only": "only the name ties this record to {a} (no age, partner or parents); the round's reason: {b}",
           "sheet": "Read again, rounds {r}",
           "how": "Read each record yourself (the scan where there is one) and write down the date, the child, the father, the mother, the witnesses "
                  "and what ties them to the family. Only then open the key.",
           "item": "{c}, {y}: who are the parents?", "nolink": "no link; where to look", "item2": "What does this record say, and about whom?", "else": "Elsewhere, read these yourself"},
    "nl": {"title": "Broncontrole, rondes {r}", "sum": "{n} verwijzingen naar {u} records van Open Archieven nagekeken, {o} verwijzingen naar elders (alleen te controleren door ze te lezen).",
           "none": "Niets opvallends.", "look": "Om te bekijken",
           "missing": "record niet gevonden of leeg", "failed": "niet op te halen, probeer het opnieuw", "date": "datum: de ronde heeft {a}, het record {b}",
           "name": "niet in het record: {a}", "person": "is dit de goede akte? {a} staat er niet in",
           "only": "alleen de naam verbindt deze akte met {a} (geen leeftijd, partner of ouders); reden in de ronde: {b}",
           "sheet": "Opnieuw lezen, rondes {r}",
           "how": "Lees elke akte zelf (de scan als die er is) en schrijf op: de datum, het kind, de vader, de moeder, de getuigen "
                  "en wat hen aan de familie verbindt. Open daarna pas de sleutel.",
           "item": "{c}, {y}: wie zijn de ouders?", "nolink": "geen link; hier moet je zoeken", "item2": "Wat staat er in deze bron, en over wie?", "else": "Elders, lees deze zelf"},
}

# The same first name in Latin, Dutch and everyday form: enough to keep the list short, not a dictionary.
SAME = [set(s.split()) for s in (
    "jan johannes joannes johan johann joes hans john jean", "dirk theodorus derk dirck derck diederik", "neeltje cornelia nelly neeltie neeltien",
    "trijntje catharina katharina trijn kaatje caatje catrina katrijn", "maagje magdalena maaijgje magje lena helena leentje",
    "cornelis cornelius kees cnelis", "gerrit gerardus gerhardus gerard garrit gert", "geertruida gertrudis geertruij geertje geertruijd gertrude",
    "willem wilhelmus guilielmus william", "willemina wilhelmina willemijn willemke guilielma mina", "hendrik henricus hendricus heinrich henry",
    "hendrika henrica hendrina hendrikje heijndrijntje henrika", "pieter petrus peter piter", "pieternella petronella pieternel petronilla",
    "elisabeth elizabeth lijsbeth liesbeth elsken betje elisabetha lijsje", "grietje margaretha margareta margrieta margrietje margriet",
    "anna antje annetje annigje hanna johanna joanna jannetje janna jannitje jane", "maria marijtje maartje marrigje mary marie mareitje",
    "jacob jacobus jakob jakobus jacques james", "adriaan adrianus arie arij ary ariaan arien", "adriana ariaantje arriaantje",
    "antonie antonius teunis anthonie anton antoon toon anthonij", "evert everardus eberhard", "machteld mechtildis magteld mechtilda matilde mechteld",
    "gijsbert gijsbertus gisbertus", "barend bernardus bernard berend bernhard", "aaltje alida aleidis aeltje aleida adelheid",
    "klaas nicolaas nicolaus claes claas", "jozef josephus joseph josef", "lambert lambertus", "gesina geesje gezina", "dorothea theodora dora doortje",
    "egbert egbertus", "rochus rokus", "goverardus govert godefridus", "aegidius gillis egidius", "bartholomeus meeuwis bart mees")]


# ---------------------------------------------------------------- names
def words(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return [w for w in re.findall(r"[a-z]+", s) if w not in ("van", "de", "der", "den", "ten", "ter", "la", "het", "t", "nn", "n", "von", "wed", "weduwe")]


def skel(w):
    for a, b in (("ij", "i"), ("y", "i"), ("ph", "f"), ("th", "t"), ("ck", "k"), ("c", "k"), ("z", "s"), ("ae", "a"), ("gh", "g"),
                 ("v", "f"), ("w", "f"), ("dt", "t"), ("j", "i"), ("x", "ks"), ("q", "k")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


def like(a, b):
    if any(a in s and b in s for s in SAME):
        return 1.0
    return difflib.SequenceMatcher(None, skel(a), skel(b)).ratio()


def first_like(a, b):
    """The first names agree (any of the given names in b; a may carry an alias in brackets). The last word is a
    surname or patronymic when there is more than one: a shared surname must not pass for a first name."""
    A, B = words(a), words(b)
    A, B = A[:-1] or A, B[:-1] or B
    return max((like(x, y) for x in A[:2] for y in B[:3]), default=0)


def full_like(a, b):
    """First name and one of the last names (or a patronymic) agree."""
    A, B = words(a), words(b)
    if not A or not B:
        return 0
    return min(first_like(a, b), max((like(x, y) for x in A[1:] or A for y in B[1:] or B), default=0))


# ---------------------------------------------------------------- the rounds and the tree
def pick(spec, have):
    if not spec:
        return []
    out = set()
    for part in str(spec).replace(" ", "").split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            sys.exit(f"--rounds: '{part}' is not a round number or a range (12 or 12-15)")
        lo, hi = int(m[1]), int(m[2] or m[1])
        out |= {n for n in have if lo <= n <= hi}
    if not out:
        sys.exit(f"No rounds {spec} found")
    return sorted(out)


def load(folder, spec):
    files = dict(gt.round_files(folder))
    out = []
    for n in pick(spec, files):
        with open(files[n], encoding="utf-8") as fh:
            out.append((n, json.load(fh)))
    return out


def cites(src):
    """[(text, url)] of a source in any of its forms."""
    if not src:
        return []
    if isinstance(src, list):
        return [c for s in src for c in cites(s)]
    if isinstance(src, dict):
        text, url = g(src, "text", "tekst", "title", "titel", default=""), g(src, "url", "link", default="")
    else:
        m = gt.URL_RE.search(str(src))
        text, url = str(src), m[0].rstrip(".,;)") if m else ""
    return [(str(text), str(url))]


class Tree:
    def __init__(self, path):
        self.names, self.kin, fams = {}, {}, []
        for rec in gt.records(gt.read(path)):
            x, tag = rec[0], rec[1]
            if tag == "INDI":
                self.names[x] = gt.values(rec, "NAME")[0].replace("/", " ") if gt.values(rec, "NAME") else "?"
            elif tag == "FAM":
                fams.append(gt.values(rec, "HUSB") + gt.values(rec, "WIFE") + gt.values(rec, "CHIL"))
        for f in fams:
            for p in f:
                self.kin.setdefault(p, set()).update(q for q in f if q != p)

    def of_round(self, n, data):
        """ref -> id for one round, and the names of people it adds (also when the tree wasn't rebuilt yet)."""
        refs, k = {}, 0
        for s in steps_of(data):
            if op_of(s) == "add":
                k += 1
                ref = str(g(s, "ref", default="") or k).strip()
                x = str(g(s, "id", default="") or f"@I{n}_{re.sub(r'[^A-Za-z0-9_]', '_', ref)}@")
                x = x if x.startswith("@") else f"@{x}@"
                refs[ref] = x
                self.names.setdefault(x, " ".join(str(g(s, *q, default="")) for q in (("given_names", "voornamen", "given"), ("surname", "achternaam"))))
        return lambda v: None if v in (None, "") else refs.get(str(v).strip()) or (str(v) if str(v).startswith("@") else f"@{str(v).strip('@')}@")

    def name(self, x):
        return re.sub(r"\s+", " ", self.names.get(x, "")).strip()


def steps_of(data):
    return (g(data, "steps", "stappen", default=[]) if isinstance(data, dict) else data) or []


def op_of(s):
    return gt.OPS.get(str(g(s, "op", "stap", default="")).lower(), "")


# ---------------------------------------------------------------- the records
def fetch(ref, again=False):
    """One Open Archives record: a dict, {} when there is nothing, None when it couldn't be fetched."""
    code, ident = ref.split(":", 1)
    path = os.path.join(CACHE, re.sub(r"[^\w-]", "_", ref) + ".json")
    if not again and os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except ValueError:
            pass
    url = ar.OA + "show.json?" + urllib.parse.urlencode({"archive": code, "identifier": ident.strip("{}"), "lang": "en"})
    for wait in (0, 3, 10):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "family-tree-research"}), timeout=60) as r:
                raw = r.read().decode("utf-8", "replace")
            d = json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return {}
            continue
        except (OSError, ValueError):
            continue
        d = d[0] if isinstance(d, list) and d else d
        d = d if isinstance(d, dict) and "a2a_Person" in d else {}
        if d:
            os.makedirs(CACHE, exist_ok=True)
            tmp = f"{path}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(d, fh)
            os.replace(tmp, path)
        return d
    return None


def digest(r):
    """What matters of a record: names, whether an age or birth date is given, and the date."""
    people = ar.as_list(r.get("a2a_Person"))
    ev = (ar.as_list(r.get("a2a_Event")) or [{}])[0]
    d = ev.get("a2a_EventDate") or {}
    num = [int(v) if str(v).isdigit() else 0 for v in (ar.flat(d.get(f"a2a_{k}", "")) if d.get(f"a2a_{k}") else "" for k in ("Day", "Month", "Year"))]
    return {"names": [n for n in (ar.pname(p).strip() for p in people) if n],
            "age": any(p.get("a2a_Age") or p.get("a2a_BirthDate") for p in people), "date": tuple(num)}


def dates_in(text):
    """Every full date in a text as (day, month, year), and every year."""
    t, out = str(text), set()
    for d, m, y in re.findall(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b", t):
        out.add((int(d), int(m), int(y)))
    for y, m, d in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t):
        out.add((int(d), int(m), int(y)))
    mon = lambda w: gt.MNUM.index(gt.MONTHS[w.lower()]) + 1 if w.lower() in gt.MONTHS else 0
    for d, w, y in re.findall(r"\b(\d{1,2})\s+([^\W\d_]+)\.?\s+(\d{4})\b", t):
        if mon(w):
            out.add((int(d), mon(w), int(y)))
    for w, d, y in re.findall(r"\b([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b", t):
        if mon(w):
            out.add((int(d), mon(w), int(y)))
    return out, {int(y) for y in re.findall(r"\b(1[4-9]\d\d|20\d\d)\b", t)}


def show_date(d):
    return "-".join(str(x) for x in d if x)


# ---------------------------------------------------------------- records
def cmd_records(a):
    t, tree, rounds = T[a.lang], Tree(a.tree), load(a.rounds_dir, a.rounds)
    todo, cited, elsewhere = [], {}, {}
    for n, data in rounds:
        idof = tree.of_round(n, data)
        default = g(data, "source", "bron") if isinstance(data, dict) else None
        for i, s in enumerate(steps_of(data), 1):
            own = g(s, "source", "bron")
            cs = cites(own or default)
            for k in ("source_father", "source_mother", "bron_vader", "bron_moeder"):
                cs += cites(s.get(k))
            refs = []
            for text, url in cs:
                m = OA_URL.search(url) or OA_URL.search(text)
                if m:
                    refs.append(m[1])
                    cited.setdefault((m[1], text), (n, i))
                elif own:
                    elsewhere.setdefault((url, text), (n, i))
            if refs:
                todo.append((n, i, s, idof, refs, own is not None, " ".join(c[0] for c in cs)))
    want = sorted({r for r, _ in cited})
    ar.live("read", source="Open Archives", q=f"source check, rounds {a.rounds}: {len(want)} records")
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        got = dict(zip(want, ex.map(lambda r: fetch(r, a.again), want)))
    dig = {r: digest(d) for r, d in got.items() if d}
    found = []  # (round, step, record, what)
    for (ref, text), (n, i) in cited.items():
        if got[ref] is None:
            found.append((n, i, ref, t["failed"], text))
        elif not got[ref]:
            found.append((n, i, ref, t["missing"], text))
        elif dig[ref]["date"][2]:
            d = dig[ref]["date"]
            full, years = dates_in(text)
            ok = d in full if full and all(d) else d[2] in years or not years
            if not ok:
                found.append((n, i, ref, t["date"].format(a=", ".join(map(show_date, sorted(full))) or ", ".join(map(str, sorted(years))), b=show_date(d)), text))
    for n, i, s, idof, refs, own, text in todo:
        ds = [dig[r] for r in refs if r in dig]
        if not ds or not own:
            continue
        op, names = op_of(s), [x for d in ds for x in d["names"]]
        if op in ("parents", "status"):
            miss = []
            child = tree.name(idof(g(s, "child", "kind")))
            if child and max((first_like(child, x) for x in names), default=0) < .6:
                miss.append(child)
            for keys in (("father", "vader"), ("mother", "moeder"), ("parent", "ouder")):
                p = tree.name(idof(g(s, *keys)))
                if p and max((full_like(p, x) for x in names), default=0) < .6:
                    miss.append(p)
            if miss:
                found.append((n, i, refs[0], t["name"].format(a=", ".join(miss)), text))
        elif op == "event":
            x = idof(g(s, "person", "persoon"))
            nm = tree.name(x)
            if not nm:
                continue
            if max((first_like(nm, y) for y in names), default=0) < .6:
                found.append((n, i, refs[0], t["person"].format(a=nm), text))
                continue
            tag = gt.EVENT_TAGS.get(str(g(s, "type", "soort", default="")).lower())
            if tag not in ("DEAT", "BURI", "CREM"):
                continue
            kin = [tree.name(q) for q in tree.kin.get(x, ())]
            if any(d["age"] for d in ds) or any(full_like(q, y) >= .6 for q in kin for y in names):
                continue
            said = " ".join(str(g(s, *k, default="")) for k in (("note", "notitie"), ("why", "waarom"), ("certainty", "zekerheid"), ("age", "leeftijd"))) + " " + text
            if not DOUBT.search(said) and not re.search(r"\b\d+\s*(?:years?|jaar|months?|maand|weeks?|weken|days?|dagen)", said):
                found.append((n, i, refs[0], t["only"].format(a=nm, b=ar.clip(str(g(s, "note", "notitie", "opmerking", default="") or "-"), 160)), text))
    found.sort(key=lambda f: (f[0], f[1]))
    lines = [f"# {t['title'].format(r=a.rounds)}", "", t["sum"].format(n=len(cited), u=len(want), o=len(elsewhere)), ""]
    lines += [f"## {t['look']} ({len(found)})", ""] if found else [t["none"]]
    lines += [f"- **{n}, {i}**: {what}. {ar.clip(re.sub(chr(10), ' ', text), 220)} https://www.openarchieven.nl/{ref}" for n, i, ref, what, text in found]
    if elsewhere:
        lines += ["", f"## {t['else']} ({len(elsewhere)})", ""]
        lines += [f"- {n}, {i}: {ar.clip(re.sub(chr(10), ' ', text), 160)} {url}" for (url, text), (n, i) in elsewhere.items()]
    out = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"{lines[2]}\n{len(found)} to look at -> {a.report}")
    else:
        print(out)


# ---------------------------------------------------------------- the blind sheet
def cmd_sheet(a):
    t, tree, links, rest = T[a.lang], Tree(a.tree), [], {}
    for n, data in load(a.rounds_dir, a.rounds):
        idof = tree.of_round(n, data)
        for i, s in enumerate(steps_of(data), 1):
            if op_of(s) != "parents":
                for x, u in cites(g(s, "source", "bron")) if op_of(s) != "status" else []:
                    if u:
                        r = rest.setdefault(u, {"source": [{"text": x, "url": u}], "steps": []})
                        r["steps"].append({"round": n, "step": s, "no": i})
                continue
            cs = [c for k in ("source", "bron", "source_father", "source_mother", "bron_vader", "bron_moeder") for c in cites(s.get(k))]
            cs = cs or cites(g(data, "source", "bron") if isinstance(data, dict) else None)
            links.append({"round": n, "step": i, "child": tree.name(idof(g(s, "child", "kind"))),
                          "father": tree.name(idof(g(s, "father", "vader"))), "mother": tree.name(idof(g(s, "mother", "moeder"))),
                          "status": g(s, "status", "zekerheid", default=""), "why": g(s, "note", "why", "waarom", "opmerking", "notitie", default=""),
                          "source": [{"text": x, "url": u} for x, u in cs]})
    some = links if a.n >= len(links) else random.Random(a.seed or str(a.rounds)).sample(links, a.n)
    room = max(0, a.n - len(some))  # few parent links: other sources (events, stories in a note) fill the sheet
    more = list(rest.values()) if room >= len(rest) else random.Random(a.seed or str(a.rounds)).sample(list(rest.values()), room)
    out = [f"# {t['sheet'].format(r=a.rounds)}", "", t["how"], ""]
    for k, x in enumerate(some, 1):
        years = sorted({y for c in x["source"] for y in dates_in(c["text"])[1]})
        first = (x["child"].split() or ["?"])[0]
        out.append(f"{k}. {t['item'].format(c=first, y=years[0] if years else '?')}")
        for c in x["source"]:
            out.append(f"   - {c['url'] or t['nolink'] + ': ' + c['text']}")
        x["no"] = k
    for k, x in enumerate(more, len(some) + 1):
        out += [f"{k}. {t['item2']}", f"   - {x['source'][0]['url']}"]
        x["no"] = k
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    with open(a.key, "w", encoding="utf-8") as fh:
        json.dump(some + more, fh, ensure_ascii=False, indent=1)
    print(f"{len(some)} of {len(links)} parent links, {len(more)} of {len(rest)} other sources -> {a.out}; what the rounds say -> {a.key} (open it after reading)")


# ---------------------------------------------------------------- which rounds were checked
def checks_path(folder):
    return os.path.join(folder, "checks.json")


def read_checks(folder):
    try:
        with open(checks_path(folder), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha1(fh.read().replace(b"\r\n", b"\n")).hexdigest()[:12]


def unchecked(folder):
    """(never checked, changed since the check). Without checks.json only the newest round counts: older rounds of an
    existing tree don't suddenly all need one. The first `done` sets where counting starts."""
    files = dict(gt.round_files(folder))
    if not files:
        return [], []
    c = read_checks(folder)
    seen, start = c.get("rounds", {}), c.get("from", max(files))
    todo = [n for n in sorted(files) if n >= start and str(n) not in seen]
    return todo, [n for n in sorted(files) if str(n) in seen and seen[str(n)] != sha(files[n])]


def cmd_done(a):
    files = dict(gt.round_files(a.rounds_dir))
    ns = pick(a.rounds, files)
    c = read_checks(a.rounds_dir)
    c["from"] = min(c.get("from", ns[0]), ns[0])
    c.setdefault("rounds", {}).update({str(n): sha(files[n]) for n in ns})
    c.setdefault("log", []).append({"rounds": a.rounds, "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "by": a.by,
                                    "read": a.read, "errors": a.errors, "note": a.note or ""})
    c["rounds"] = dict(sorted(c["rounds"].items(), key=lambda kv: int(kv[0])))
    with open(checks_path(a.rounds_dir), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    print(f"Checked: rounds {a.rounds}, by {a.by} ({a.read} read again, {a.errors} mistake(s)) -> {checks_path(a.rounds_dir)}")
    cmd_status(a, stop=False)


def cmd_status(a, stop=True):
    todo, changed = unchecked(a.rounds_dir)
    if not todo and not changed:
        print("Every round was checked by another agent.")
        return
    if todo:
        print("Not checked by another agent yet: round(s) " + ", ".join(map(str, todo)))
    if changed:
        print("Changed since their check: round(s) " + ", ".join(map(str, changed)))
    if stop:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, alias, fn, tree=True, rounds=True):
        p = sub.add_parser(name, aliases=[alias] if alias else [])
        p.add_argument("rounds_dir", metavar="rounds", help="folder with the round files")
        if tree:
            p.add_argument("tree", help="the working version (tree.ged)")
            p.add_argument("--lang", "--taal", dest="lang", choices=["en", "nl"], default="en")
        if rounds:
            p.add_argument("--rounds", "--rondes", dest="rounds", required=True, help="12, 12-15 or 12,14-16")
        p.set_defaults(func=fn)
        return p

    p = cmd("records", "archiefstukken", cmd_records)
    p.add_argument("--report", "--rapport", dest="report", help="write the list to this Markdown file")
    p.add_argument("--again", "--opnieuw", dest="again", action="store_true", help="fetch records again, not from the temp folder")
    p = cmd("sheet", "leeslijst", cmd_sheet)
    p.add_argument("--n", type=int, default=12, help="how many links (default 12)")
    p.add_argument("--seed", help="another random pick")
    p.add_argument("--out", "--lijst", dest="out", required=True)
    p.add_argument("--key", "--sleutel", dest="key", required=True)
    p = cmd("done", "klaar", cmd_done, tree=False)
    p.add_argument("--by", "--door", dest="by", required=True, help="who checked (the checking agent, not the one that searched)")
    p.add_argument("--read", "--gelezen", dest="read", type=int, required=True, help="how many records were read again")
    p.add_argument("--errors", "--fouten", dest="errors", type=int, required=True, help="how many mistakes were found (and fixed)")
    p.add_argument("--note", "--notitie", dest="note")
    cmd("status", None, cmd_status, tree=False, rounds=False)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
