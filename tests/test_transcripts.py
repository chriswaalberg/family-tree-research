"""Transcriptions of scans: media.csv ("transcript") -> GEDCOM (_TRAN) -> data.json ("transcriptie"). No network.
Run: python3 -I tests/test_transcripts.py"""
import csv, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "plugins/family-tree-research/skills/family-tree")
GED = os.path.join(S, "examples/example.ged")
bad = 0


def ok(what, cond, extra=""):
    global bad
    print(("ok    " if cond else "FAIL  ") + what + ("" if cond else f"  {extra}"))
    bad += not cond


def run(script, *args):
    r = subprocess.run([sys.executable, "-I", os.path.join(S, "scripts", script), *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as T:
    os.makedirs(T + "/data"); os.makedirs(T + "/scans")

    def put(name, raw):
        with open(f"{T}/scans/{name}", "wb") as fh: fh.write(raw)

    def link(text, src=GED, column="transcript"):
        """media.csv with one scan of Pieter -> (exit code, output, the lines of the new GEDCOM)"""
        with open(T + "/data/media.csv", "w", newline="", encoding="utf-8") as fh:
            c = csv.writer(fh); c.writerow(["person", "file", "title", "type", column]); c.writerow(["@I4@", "scans/a.jpg", "Birth", "scan", text])
        code, out = run("gedcom_tool.py", "media", src, T + "/data/media.csv", T + "/out.ged")
        return code, out, open(T + "/out.ged", encoding="utf-8").read().split("\n") if code == 0 else []

    def said():
        """what the viewer gets"""
        code, out = run("make_viewer_data.py", T + "/out.ged", T + "/d.json", "--updated", "none")
        with open(T + "/d.json", encoding="utf-8") as fh:
            return [m.get("transcriptie") for p in json.load(fh)["personen"] for m in p.get("media") or [] if m["bestand"].endswith("a.jpg")]

    link("Line one\n\n  line three <b>"); ok("text in the cell, line breaks and spaces kept", said() == ["Line one\n\n  line three <b>"], said())
    link("Regel", column="transcriptie"); ok("the Dutch column name", said() == ["Regel"], said())
    want = "Fran\u00e7ois, n\u00e9 \u00e0 Orl\u00e9ans\nle 3 mars"
    for name, raw in (("utf8", want.encode()), ("utf8-bom", want.encode("utf-8-sig")), ("windows", want.replace("\n", "\r\n").encode("cp1252")), ("utf16", want.encode("utf-16"))):
        put(name + ".txt", raw)
        code, out, _ = link(f"scans/{name}.txt"); ok(f"a .txt file: {name}", code == 0 and said() == [want], out[-200:])
    link("one\x0ctwo\u2028three\x85four"); ok("odd line breaks don't cut the text off", said() == ["one\ntwo\nthree\nfour"], said())
    code, out, _ = link("scans/none.txt"); ok("a missing file is named, the scan still linked", code == 0 and "scans/none.txt" in out and said() == [None], out)

    link("First version\nline two"); os.replace(T + "/out.ged", T + "/in.ged"); before = open(T + "/in.ged", encoding="utf-8").read()
    _, _, a = link("First version\nline two", T + "/in.ged"); ok("running it again changes nothing", "\n".join(a) == before)
    _, _, a = link("", T + "/in.ged"); ok("an empty cell leaves the text alone", "\n".join(a) == before)
    link("Better", T + "/in.ged"); ok("a corrected text replaces the old one", said() == ["Better"], said())

print("\nAll good" if not bad else f"\n{bad} failed"); sys.exit(bool(bad))
