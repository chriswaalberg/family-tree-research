#!/usr/bin/env python3
"""The source check (scripts/check_sources.py) without a network: python3 -I tests/test_check_sources.py"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "family-tree-research")
SCRIPTS = os.path.join(PLUGIN, "skills", "family-tree", "scripts")
sys.path.insert(0, SCRIPTS)
import check_sources as cs  # noqa: E402

BAD = []


def ok(what, good):
    print(("ok   " if good else "FAIL ") + what)
    if not good:
        BAD.append(what)


def run(*args):
    out, code, old = io.StringIO(), 0, sys.argv
    sys.argv = ["check_sources.py", *map(str, args)]
    try:
        with contextlib.redirect_stdout(out):
            cs.main()
    except SystemExit as e:
        code = e.code or 0
    finally:
        sys.argv = old
    return code, out.getvalue()


def person(first, last, **more):
    return dict({"a2a_PersonName": {"a2a_PersonNameFirstName": {"a2a_PersonNameFirstName": first}, "a2a_PersonNameLastName": {"a2a_PersonNameLastName": last}}}, **more)


def record(day, month, year, *people):
    return {"a2a_Person": list(people), "a2a_Event": {"a2a_EventDate": {"a2a_Day": {"a2a_Day": str(day)}, "a2a_Month": {"a2a_Month": str(month)}, "a2a_Year": {"a2a_Year": str(year)}}}}


def url(ref):
    return "https://www.openarchives.nl/".replace("archives", "archieven") + ref


GED = """0 HEAD
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Theodorus /Visser/
0 @I2@ INDI
1 NAME Klaas /Visser/
0 @I3@ INDI
1 NAME Neeltje /Smit/
0 @F1@ FAM
1 HUSB @I2@
1 WIFE @I3@
1 CHIL @I1@
0 TRLR
"""
RECORDS = {
    "tst:good": record(3, 4, 1801, person("Dirk", "Visser"), person("Nicolaas", "Visscher"), person("Cornelia", "Smit")),
    "tst:date": record(3, 5, 1801, person("Dirk", "Visser"), person("Klaas", "Visser"), person("Neeltje", "Smit")),
    "tst:other": record(3, 4, 1801, person("Dirk", "Visser"), person("Hendrik", "Bakker"), person("Neeltje", "Smit")),
    "tst:burial": record(9, 9, 1850, person("Klaas", "Visser")),
    "tst:empty": {},
}


def parents(ref, text):
    return {"op": "parents", "child": "I1", "father": "I2", "mother": "I3", "status": "certain", "note": "SECRET", "source": {"text": text, "url": url(ref)}}


with tempfile.TemporaryDirectory() as d:
    rounds, tree = os.path.join(d, "rounds"), os.path.join(d, "tree.ged")
    os.mkdir(rounds)
    open(tree, "w").write(GED)

    def put(n, *steps):
        with open(os.path.join(rounds, f"{n:03d}-x.json"), "w") as fh:
            json.dump({"title": f"Round {n}", "steps": list(steps)}, fh)

    put(1, parents("tst:good", "Baptism 3-4-1801"))
    put(2, parents("tst:date", "Baptism 3-4-1801"))
    put(3, parents("tst:other", "Baptism 3 April 1801"))
    burial = {"op": "event", "person": "I2", "type": "burial", "date": "9 SEP 1850", "source": {"text": "Burial 9-9-1850", "url": url("tst:burial")}}
    put(4, burial)
    put(5, dict(burial, note="Probably this Klaas: only the name"))
    put(8, burial, dict(burial, note="his widow remarried in 1851"))
    put(6, parents("tst:empty", "Baptism 3-4-1801"))
    cs.fetch = lambda ref, again=False: RECORDS.get(ref)

    def rec(n, *more):
        return run("records", rounds, tree, "--rounds", n, *more)[1]

    ok("Dirk/Theodorus, Klaas/Nicolaas and Neeltje/Cornelia count as the same", "Nothing stands out" in rec(1))
    ok("another date is reported", "the round has 3-4-1801, the record 3-5-1801" in rec(2))
    ok("another father is reported, not the mother", "not in the record: Klaas Visser." in rec(3))
    ok("a burial on a name alone is reported", "only the name ties this record to Klaas Visser" in rec(4))
    ok("... with the reason the round gives", "remarried" in rec(8))
    os.remove(os.path.join(rounds, "008-x.json"))
    ok("... but not when the round says so", "Nothing stands out" in rec(5))
    ok("an empty record is reported", "not found or empty" in rec(6))
    ok("Dutch report", "Niets opvallends" in rec(1, "--taal", "nl"))

    sheet, key = os.path.join(d, "s.md"), os.path.join(d, "k.json")
    run("leeslijst", rounds, tree, "--rondes", "1-6", "--n", 2, "--lijst", sheet, "--sleutel", key)
    text, answers = open(sheet).read(), json.load(open(key))
    ok("the sheet has two links", len(answers) == 2 and text.count("who are the parents") == 2)
    ok("the sheet doesn't give the answers", not any(w in text for w in ("SECRET", "certain", "Klaas", "Neeltje", "Visser")))
    ok("the key does", answers[0]["father"] == "Klaas Visser" and answers[0]["why"] == "SECRET")

    run('sheet', rounds, tree, '--rounds', 4, '--out', sheet, '--key', key)
    ok('no parent links: the sheet offers the other sources, blind', 'What does this record say' in open(sheet).read() and 'Klaas' not in open(sheet).read())

    code, out = run("status", rounds)
    ok("without checks.json only the newest round waits", code == 1 and out.strip().endswith("round(s) 6"))
    run("done", rounds, "--rounds", "4-6", "--by", "checker", "--read", 3, "--errors", 1)
    ok("done: nothing waits", run("status", rounds)[0] == 0)
    put(5, burial)
    ok("a changed round is named", "Changed since their check: round(s) 5" in run("status", rounds)[1])
    put(7, burial)
    ok("a new round is named", "yet: round(s) 7" in run("status", rounds)[1])
    r = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "gedcom_tool.py"), "rebuild", tree, rounds, os.path.join(d, "out.ged")], capture_output=True, text=True)
    ok("rebuild names them and skips checks.json", r.returncode == 0 and "round(s) 5, 7" in r.stdout)

    json.dump({}, open(os.path.join(d, "family-tree.json"), "w"))
    env = dict(os.environ, TMPDIR=d, HOME=d)
    h = subprocess.run([sys.executable, "-I", os.path.join(PLUGIN, "hooks", "tree_hint.py"), "start"], input=json.dumps({"cwd": d}), capture_output=True, text=True, env=env)
    ok("the session hook names them", "round(s) 5, 7" in h.stdout)

print(f"\n{len(BAD)} failed" if BAD else "\nAll good")
sys.exit(1 if BAD else 0)
