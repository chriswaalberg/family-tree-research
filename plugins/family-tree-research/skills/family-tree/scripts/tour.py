#!/usr/bin/env python3
"""tour.py — the narrated Tour: find what's remarkable, and give the stops a voice.

  candidates  data.json → a list of facts worth telling, per start person (Markdown; Claude picks and writes the tour)
  voice       tour.json → one audio file per stop and language (ElevenLabs, or the Mac's own voice for free)
  voices      list the ElevenLabs voices this key can use (name, id, accent, language)
  sample      one short test clip, to hear a voice before making a whole tour
  loudness    make voice files made earlier equally loud (ffmpeg), without a new voice

Examples:
  python3 -I tour.py candidates data/data.json --start @I1@ > tour-candidates.md
  python3 -I tour.py voice data/tour.json --dry                       # what it would make, characters and an estimate
  python3 -I tour.py voice data/tour.json --provider elevenlabs --voice <id>
  python3 -I tour.py voice data/tour.json --provider mac              # free, Mac only, sounds like a computer
  python3 -I tour.py sample "Dit is de stamboom van Femke." --voice <id> --out /tmp/proef.mp3

The ElevenLabs key comes from the environment: STAMBOOM_ELEVENLABS_API_KEY, FTR_ELEVENLABS_API_KEY or ELEVENLABS_API_KEY
(in that order). It needs the permissions Text to Speech and Voices (read). Format and costs: references/tour.md.
Voices differ in loudness by up to 20 dB; with ffmpeg installed every file is brought to -16 LUFS. Dutch aliases: kandidaten, stem, stemmen, proef, luidheid.
"""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request

KEY_ENVS = ("STAMBOOM_ELEVENLABS_API_KEY", "FTR_ELEVENLABS_API_KEY", "ELEVENLABS_API_KEY")
API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_multilingual_v2"   # 1 credit per character on a plan, about $0.08 per 1,000 characters pay-as-you-go
FORMAT = "mp3_44100_64"            # 64 kbit/s: a 5-minute tour is about 2.4 MB, small enough to bake into the standalone file
KBPS = 64
MAX_CHARS = 20000                  # one run never sends more than this without --max-chars
OUT_SUB = "media/tour"             # next to data.json (or the tour file); standalone_viewer.py --media bakes them in
MAC_VOICES = {"nl": ("Xander", "Ellen", "Claire"), "en": ("Daniel", "Samantha", "Alex")}
SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.15, "use_speaker_boost": True}


def text_hash(text):
    """Same as make_viewer_data.tour_hash: the text a voice file was made for (whitespace does not count)."""
    return hashlib.sha1(" ".join(str(text).split()).encode("utf-8")).hexdigest()[:12]


def get(d, *keys, default=None):
    for k in keys:
        if isinstance(d, dict) and k in d: return d[k]
    return default


def api_key():
    for k in KEY_ENVS:
        if os.environ.get(k, "").strip(): return os.environ[k].strip()
    sys.exit("No ElevenLabs key found. Put it in the environment as STAMBOOM_ELEVENLABS_API_KEY (or ELEVENLABS_API_KEY); "
             "see references/tour.md. Or use --provider mac (free).")


def api(path, body=None, accept="application/json"):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": api_key(), "Content-Type": "application/json", "Accept": accept},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")[:400]
        if e.code in (401, 403):
            sys.exit(f"ElevenLabs refused the key ({e.code}): {msg}\nDoes the key have the permission this needs "
                     f"(Text to Speech for voice/sample, Voices read for voices)?")
        sys.exit(f"ElevenLabs error {e.code}: {msg}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach ElevenLabs: {e.reason}")


def eleven(text, voice, model, lang, prev="", nxt=""):
    body = {"text": text, "model_id": model, "voice_settings": SETTINGS}
    if prev: body["previous_text"] = prev[-600:]
    if nxt: body["next_text"] = nxt[:600]
    if lang and model != "eleven_multilingual_v2": body["language_code"] = lang  # v2 reads the language from the text
    return api(f"/text-to-speech/{voice}?output_format={FORMAT}", body, accept="audio/mpeg")


LOUD = -16.0   # LUFS: every stop and every voice equally loud (voices differ by 20 dB as they come); podcast level
PEAK = -1.5    # dBTP


def normalize(path):
    """Two-pass EBU R128 loudness normalisation with ffmpeg (optional, like Pillow elsewhere). True = done."""
    ff = shutil.which("ffmpeg")
    if not ff: return False
    flt = f"loudnorm=I={LOUD}:TP={PEAK}:LRA=11"
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", path, "-af", flt + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not m: return False
    j = json.loads(m.group(0))
    lin = (f"{flt}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
           f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    ext = os.path.splitext(path)[1].lower()
    codec = ["-c:a", "libmp3lame", "-b:a", f"{KBPS}k"] if ext == ".mp3" else ["-c:a", "aac", "-b:a", f"{KBPS}k"]
    tmp = path + ".norm" + ext
    r = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-af", lin, "-ar", "44100"] + codec + [tmp],
                       capture_output=True, text=True)
    if r.returncode or not os.path.isfile(tmp): return False
    os.replace(tmp, path)
    return True


NORM_WARNED = []


def norm_or_warn(path):
    if normalize(path): return True
    if not NORM_WARNED:
        NORM_WARNED.append(1)
        print("  note: ffmpeg not found, so the voices are not made equally loud (some voices come out much softer). "
              "Install ffmpeg (Mac: brew install ffmpeg) and run again with --force to fix that.", file=sys.stderr)
    return False


def mac_voice(lang, want=None):
    if not shutil.which("say"): sys.exit("--provider mac needs a Mac (the 'say' command).")
    have = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    names = {ln.split()[0] for ln in have.splitlines() if ln.split()}
    if want:
        if want not in names: sys.exit(f"The Mac has no voice called {want}. Dutch voices: "
                                       + ", ".join(n for n in sorted(names) if re.search(rf"^{re.escape(n)}\s+nl_", have, re.M)))
        return want
    for n in MAC_VOICES.get(lang, ()):
        if n in names: return n
    loc = re.findall(rf"^(\S+)\s+{lang}_", have, re.M)
    if loc: return loc[0]
    sys.exit(f"The Mac has no voice for '{lang}'. Add one in System Settings → Accessibility → Spoken Content → System voice → Manage voices.")


def mac_say(text, voice, out):
    with tempfile.TemporaryDirectory() as td:
        aiff = os.path.join(td, "v.aiff")
        subprocess.run(["say", "-v", voice, "-o", aiff, text], check=True)
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", aiff, out], check=True)
    info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
    m = re.search(r"estimated duration:\s*([\d.]+)", info)
    return float(m.group(1)) if m else None


# ---------------------------------------------------------------- voice
def load_tour(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_tour(path, raw):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(raw, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def mvd():
    """make_viewer_data.py, loaded by path: one place for filling in {rel} and {start}."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("make_viewer_data", os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_viewer_data.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def load_data(a):
    f = a.data or os.path.join(os.path.dirname(os.path.abspath(a.tour)), "data.json")
    if not os.path.isfile(f): return None
    with open(f, encoding="utf-8") as fh: d = json.load(fh)
    mvd().refs_to_index(d)  # positions, whatever the file's version
    return d


def stop_texts(raw, data, M):
    """[(stop id, lang, text as spoken, variant?)] in tour order (stops of no tour last), each distinct spoken text once.
    A text with {rel} or {start} is filled in per tour (variant = True): one voice per distinct filled-in sentence."""
    stops = get(raw, "stops", "haltes", default={}) or {}
    tours = get(raw, "tours", "rondleidingen", "tochten", default=[]) or []
    P = (data or {}).get("personen") or []
    idx = {p["id"]: i for i, p in enumerate(P)}
    starts = (data or {}).get("startpersonen") or []
    lang0 = get(raw, "lang", "taal", default=(data or {}).get("taal", "nl"))
    plan = [(get(t, "start", "startpersoon"), sid) for t in tours for sid in get(t, "stops", "haltes", default=[]) or []]
    plan += [(None, sid) for sid in stops if sid not in {x[1] for x in plan} and not str(sid).startswith("_")]
    out, seen = [], set()
    for who, sid in plan:
        st = stops.get(sid)
        if not isinstance(st, dict): continue
        t = get(st, "text", "tekst", default="")
        t = {lang0: t} if isinstance(t, str) else (t or {})
        u = get(st, "spoken", "uitspraak", "speech", default=None)  # what the voice says, when it differs from the caption
        u = ({l: u for l in t} if isinstance(u, str) else (u or {})) if u else {}
        for l, txt in t.items():
            txt = str(u.get(l) or txt).strip()
            if not txt: continue
            var = bool(M.TOUR_PH.search(txt))
            if var:
                if data is None: sys.exit(f"Stop \"{sid}\" has {{rel}}/{{start}}: give --data data.json (the built viewer data) so they can be filled in.")
                si = idx.get(str(who or "").strip().strip("@"))
                if si is None: continue  # a stop with placeholders outside a tour: nothing to fill in
                pid = str(get(st, "person", "persoon", default="") or "").strip().strip("@")
                txt = M.tour_fill(txt, l, si, idx.get(pid), P, starts, idx)
            txt = M.tour_say(txt, l)  # Dutch years in words
            key = (sid, l, text_hash(txt))
            if key in seen: continue
            seen.add(key); out.append((sid, l, txt, var))
    return out


def cmd_voice(a):
    raw = load_tour(a.tour)
    M = mvd()
    cfg = get(raw, "voice", "stem", default={}) or {}
    prov = a.provider or get(cfg, "provider", default=None) or "elevenlabs"
    if prov not in ("elevenlabs", "mac"): sys.exit("--provider is elevenlabs or mac")
    model = a.model or get(cfg, "model", default=MODEL)
    vid = get(cfg, "id", "voice", default=None)
    def voice_for(l):
        if a.voice: return a.voice
        if isinstance(vid, dict): return vid.get(l) or vid.get("all")
        return vid
    root = a.media_root or os.path.dirname(os.path.abspath(a.tour))
    audio = raw.setdefault("audio", raw.pop("geluid", {}) if "geluid" in raw else {})
    items = stop_texts(raw, load_data(a), M)
    if a.lang != "all": items = [x for x in items if x[1] == a.lang]
    if a.only: items = [x for x in items if x[0] in set(a.only.split(","))]
    todo = []
    for k, (sid, l, txt, var) in enumerate(items):
        cur = M.tour_audio((audio.get(sid) or {}).get(l), text_hash(txt)) or {}
        f = cur.get("file")
        fresh = f and os.path.isfile(os.path.join(root, f)) and cur.get("provider", prov) == prov
        if fresh and not a.force: continue
        todo.append((k, sid, l, txt, var))
    n = sum(len(x[3]) for x in todo)
    est = f"about {n} credits, or about ${n * 0.08 / 1000:.2f} pay-as-you-go" if prov == "elevenlabs" else "free"
    nv = sum(1 for x in todo if x[4])
    print(f"{len(todo)} of {len(items)} spoken text(s) need a voice{f' ({nv} filled in per tour)' if nv else ''}: {n} characters ({est}).")
    if a.dry or not todo:
        for _, sid, l, txt, var in todo: print(f"  {l} {sid}: {len(txt)} chars" + (f"  \"{txt[:70]}…\"" if var else ""))
        return
    if prov == "elevenlabs" and n > a.max_chars:
        sys.exit(f"That is more than --max-chars {a.max_chars}. Run again with a higher --max-chars if this is what you want.")
    if prov == "elevenlabs" and not any(voice_for(x[2]) for x in todo):
        sys.exit("Which voice? Give --voice <id> (see: tour.py voices), or put \"voice\": {\"id\": \"…\"} in the tour file.")
    os.makedirs(os.path.join(root, OUT_SUB), exist_ok=True)
    done = 0
    for k, sid, l, txt, var in todo:
        h = text_hash(txt)
        safe = re.sub(r"[^A-Za-z0-9_-]+", "-", sid).strip("-") or "stop"
        if prov == "elevenlabs":
            v = voice_for(l)
            if not v: print(f"  {l} {sid}: no voice for '{l}', skipped", file=sys.stderr); continue
            prev = next((x[2] for x in reversed(items[:k]) if x[1] == l), "")
            nxt = next((x[2] for x in items[k + 1:] if x[1] == l), "")
            rel = f"{OUT_SUB}/{l}-{safe}-{h[:6]}.mp3"
            data = eleven(txt, v, model, l, prev, nxt)
            with open(os.path.join(root, rel), "wb") as fh: fh.write(data)
            norm_or_warn(os.path.join(root, rel))
            sec = round(os.path.getsize(os.path.join(root, rel)) * 8 / (KBPS * 1000), 2)
            entry = {"file": rel, "text": h, "sec": sec, "provider": prov, "voice": v, "model": model}
        else:
            v = mac_voice(l, a.voice)
            rel = f"{OUT_SUB}/{l}-{safe}-{h[:6]}.m4a"
            sec = mac_say(txt, v, os.path.join(root, rel))
            norm_or_warn(os.path.join(root, rel))
            entry = {"file": rel, "text": h, "sec": round(sec, 2) if sec else None, "provider": prov, "voice": v}
        entry = {k2: v2 for k2, v2 in entry.items() if v2 is not None}
        slot = audio.setdefault(sid, {})
        if var:
            if "file" in (slot.get(l) or {}): slot[l] = {}  # was one text for every tour, now one per filled-in sentence
            old = (slot.setdefault(l, {}).get(h) or {}).get("file")
            slot[l][h] = entry
        else:
            old = (slot.get(l) or {}).get("file")
            for e in ([] if "file" in (slot.get(l) or {}) else (slot.get(l) or {}).values()):  # variants of a text that lost its placeholders
                if isinstance(e, dict) and e.get("file") and os.path.isfile(os.path.join(root, e["file"])): os.remove(os.path.join(root, e["file"]))
            slot[l] = entry
        if old and old != rel and os.path.isfile(os.path.join(root, old)): os.remove(os.path.join(root, old))  # the voice of the old text
        save_tour(a.tour, raw)  # after every file: an interrupted run keeps what it made
        done += 1
        print(f"  {l} {sid}: {rel} ({entry.get('sec') or '?'} s)")
    # variants no tour says any more (a tour or a text changed): their files go
    if not a.only and a.lang == "all":
        want = {(x[0], x[1], text_hash(x[2])) for x in items}
        for sid, per in audio.items():
            for l, e in (per or {}).items():
                if not isinstance(e, dict) or "file" in e: continue
                for h in [h for h in e if (sid, l, h) not in want]:
                    f = (e[h] or {}).get("file")
                    if f and os.path.isfile(os.path.join(root, f)): os.remove(os.path.join(root, f))
                    del e[h]
        save_tour(a.tour, raw)
    if prov == "elevenlabs" and not cfg:
        raw["voice"] = {"provider": "elevenlabs", "id": a.voice, "model": model}; save_tour(a.tour, raw)
    print(f"Made {done} voice file(s) in {os.path.join(root, OUT_SUB)}. Build the viewer data again (--tour) to use them.")


def cmd_voices(a):
    d = json.loads(api("/voices"))
    for v in sorted(d.get("voices", []), key=lambda v: v.get("name", "")):
        lab = v.get("labels") or {}
        langs = ",".join(sorted({x.get("language", "") for x in v.get("verified_languages") or [] if x.get("language")}))
        print(f"{v.get('voice_id')}  {v.get('name')}  ({', '.join(x for x in (lab.get('gender'), lab.get('age'), lab.get('accent'), lab.get('description') or lab.get('descriptive')) if x)})"
              + (f"  [{langs}]" if langs else ""))


def cmd_sample(a):
    if a.provider == "mac":
        sec = mac_say(a.text, mac_voice(a.lang, a.voice), a.out); norm_or_warn(a.out)
        print(f"{a.out}: {sec or '?'} s (Mac voice, free)"); return
    if not a.voice: sys.exit("Give --voice <id> (see: tour.py voices).")
    data = eleven(a.text, a.voice, a.model, a.lang)
    with open(a.out, "wb") as fh: fh.write(data)
    norm_or_warn(a.out)
    print(f"{a.out}: {len(data) * 8 / (KBPS * 1000):.1f} s, {len(a.text)} characters (about {len(a.text)} credits)")


def cmd_loudness(a):
    if not shutil.which("ffmpeg"): sys.exit("This needs ffmpeg (Mac: brew install ffmpeg).")
    for f in a.files:
        print(f"  {f}: {'equally loud now' if normalize(f) else 'could not be read'}")


# ---------------------------------------------------------------- candidates
WARS = [("the First World War", 1914, 1918), ("the Second World War", 1940, 1945), ("the Spanish flu", 1918, 1919),
        ("the Napoleonic era", 1795, 1813)]  # not where they were: check the place before telling it


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def cmd_candidates(a):
    d = json.load(open(a.data, encoding="utf-8"))
    mvd().refs_to_index(d)
    P = d["personen"]
    idx = {p["id"]: i for i, p in enumerate(P)}
    co = d.get("coordinaten") or {}
    starts = [s["persoon"] for s in d.get("startpersonen", [])]
    if a.start:
        starts = []
        for s in a.start:
            k = s.strip().strip("@")
            if k not in idx: sys.exit(f"Unknown start person {s}")
            starts.append(idx[k])
    nm = lambda i: f"{P[i]['n']} ({P[i].get('by') or '?'}–{P[i].get('dy') or ('' if P[i].get('levend') else '?')}, @{P[i]['id']}@)"
    for r in starts:
        # ancestors with every path (pedigree collapse = reached more than once)
        paths, gen = {}, {}
        st = [(r, 0)]
        while st:
            i, g = st.pop()
            for q in (P[i]["f"], P[i]["m"]):
                if q is not None and q >= 0:
                    paths[q] = paths.get(q, 0) + 1
                    gen[q] = min(gen.get(q, 99), g + 1)
                    st.append((q, g + 1))
        anc = sorted(paths, key=lambda q: (gen[q], P[q].get("by") or 0))
        dead = [q for q in anc if not P[q].get("levend")]
        out = [f"# Tour candidates for {nm(r)}", "",
               f"- {len(anc)} ancestors over {max(gen.values()) if gen else 0} generations; "
               f"{sum(1 for q in anc if P[q].get('verhaal'))} with an own story."]
        early = sorted((q for q in anc if P[q].get("by")), key=lambda q: P[q]["by"])[:3]
        if early: out.append("- Earliest born: " + "; ".join(nm(q) for q in early))
        life = sorted((q for q in dead if P[q].get("by") and P[q].get("dy")), key=lambda q: P[q]["dy"] - P[q]["by"])
        if life:
            out.append("- Oldest: " + "; ".join(f"{nm(q)}, {P[q]['dy'] - P[q]['by']} years" for q in life[::-1][:3]))
            young = [q for q in life if P[q]["dy"] - P[q]["by"] < 45][:3]
            if young: out.append("- Died young: " + "; ".join(f"{nm(q)}, {P[q]['dy'] - P[q]['by']}" for q in young))
        kids = sorted(anc, key=lambda q: -len(P[q].get("ch") or []))[:3]
        if kids and len(P[kids[0]].get("ch") or []) > 2:
            out.append("- Most children: " + "; ".join(f"{nm(q)}, {len(P[q].get('ch') or [])}" for q in kids))
        dup = [q for q in anc if paths[q] > 1]
        if dup: out.append("- Pedigree collapse (in the tree more than once): " + "; ".join(f"{nm(q)}, {paths[q]}×" for q in dup[:5]))
        # places: countries, the farthest birthplace from the start person's
        ctry = {}
        for q in anc:
            pl = P[q].get("bplac") or ""
            if pl: ctry.setdefault(pl.split(",")[-1].strip(), []).append(q)
        if ctry: out.append("- Born in: " + "; ".join(f"{c} ({len(v)})" for c, v in sorted(ctry.items(), key=lambda x: -len(x[1]))))
        home = co.get(P[r].get("bplac") or "")
        if home:
            far = sorted(((km(home, co[P[q]["bplac"]]), q) for q in anc if P[q].get("bplac") in co), reverse=True)[:3]
            if far: out.append("- Born farthest away: " + "; ".join(f"{nm(q)} in {P[q]['bplac'].split(',')[0]}, {d0:.0f} km" for d0, q in far))
        moves = []
        for q in dead:
            w = P[q].get("woon") or []
            if len(w) > 1 and w[0][0] in co and w[-1][0] in co:
                moves.append((km(co[w[0][0]], co[w[-1][0]]), q, w[0][0].split(",")[0], w[-1][0].split(",")[0]))
        moves.sort(reverse=True)
        if moves and moves[0][0] > 50:
            out.append("- Longest moves in one life: " + "; ".join(f"{nm(q)}, {a0} → {b0} ({d0:.0f} km)" for d0, q, a0, b0 in moves[:3]))
        em = [q for q in anc if P[q].get("weg")]
        if em: out.append("- Lived abroad: " + "; ".join(nm(q) for q in em[:5]))
        occ = {}
        for q in anc:
            for o in P[q].get("beroep") or []:
                occ.setdefault(str(o[0] if isinstance(o, list) else o).lower(), []).append(q)
        if occ: out.append("- Occupations: " + "; ".join(f"{o} ({len(v)})" for o, v in sorted(occ.items(), key=lambda x: -len(x[1]))[:8]))
        names = {}
        for q in anc:
            g0 = (P[q].get("g") or "").split(" ")[0]
            if g0: names.setdefault(g0, set()).add(gen[q])
        rep = sorted(((len(v), n) for n, v in names.items() if len(v) > 2), reverse=True)[:5]
        if rep: out.append("- First names that come back: " + "; ".join(f"{n} in {c} generations" for c, n in rep))
        for war, y0, y1 in WARS:
            w = [q for q in anc if P[q].get("by") and P[q]["by"] <= y1 and (P[q].get("dy") or 9999) >= y0]
            kids_then = [q for q in w if y0 - P[q]["by"] < 16]
            if w: out.append(f"- Lived through {war} ({y0}–{y1}): {len(w)}"
                             + (f", as children: " + "; ".join(nm(q) for q in kids_then[:3]) if kids_then else ""))
        weak = []
        for q in [r] + anc:
            for side, par in (("f", P[q]["f"]), ("m", P[q]["m"])):
                c = (P[q].get("c") or {}).get(side)
                if par is not None and par >= 0 and c and c[0] not in ("zeker",):
                    weak.append((c[0], q, par))
        if weak: out.append("- Links that are not certain: " + "; ".join(f"{P[p]['n']} as parent of {P[q]['n']}: {s}" for s, q, p in weak[:6]))
        sto = sorted((q for q in anc if P[q].get("verhaal")), key=lambda q: -len(json.dumps(P[q]["verhaal"], ensure_ascii=False)))
        if sto: out.append("- Own stories, longest first: " + "; ".join(nm(q) for q in sto[:8]))
        live = [q for q in anc if P[q].get("levend")]
        if live: out.append(f"- Living ({len(live)}): leave them out of the tour, or keep it to their name.")
        print("\n".join(out) + "\n")


def main():
    alias = {"kandidaten": "candidates", "stem": "voice", "stemmen": "voices", "proef": "sample", "luidheid": "loudness"}
    if len(sys.argv) > 1 and sys.argv[1] in alias: sys.argv[1] = alias[sys.argv[1]]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates", help="facts worth telling, per start person")
    c.add_argument("data"); c.add_argument("--start", action="append", help="GEDCOM id (default: every start person)")
    v = sub.add_parser("voice", help="make the voice files for a tour file")
    v.add_argument("tour")
    v.add_argument("--provider", choices=["elevenlabs", "mac"])
    v.add_argument("--voice", "--stem", dest="voice", help="ElevenLabs voice id (or Mac voice name)")
    v.add_argument("--model", help=f"ElevenLabs model (default {MODEL})")
    v.add_argument("--lang", "--taal", dest="lang", default="all", help="nl, en or all (default)")
    v.add_argument("--only", help="only these stop ids (comma-separated)")
    v.add_argument("--force", action="store_true", help="make them again even when the text did not change")
    v.add_argument("--dry", action="store_true", help="only show what it would make and the characters")
    v.add_argument("--max-chars", type=int, default=MAX_CHARS)
    v.add_argument("--data", help="the built data.json, to fill in {rel} and {start} (default: data.json next to the tour file)")
    v.add_argument("--media-root", help="folder that gets media/tour/ (default: next to the tour file; use the folder of data.json)")
    n = sub.add_parser("loudness", help="make existing voice files equally loud (ffmpeg); no new voice, no credits")
    n.add_argument("files", nargs="+")
    sub.add_parser("voices", help="list ElevenLabs voices")
    s = sub.add_parser("sample", help="one test clip")
    s.add_argument("text"); s.add_argument("--out", required=True)
    s.add_argument("--voice", "--stem", dest="voice"); s.add_argument("--model", default=MODEL)
    s.add_argument("--lang", "--taal", dest="lang", default="nl"); s.add_argument("--provider", choices=["elevenlabs", "mac"], default="elevenlabs")
    a = ap.parse_args()
    {"candidates": cmd_candidates, "voice": cmd_voice, "voices": cmd_voices, "sample": cmd_sample, "loudness": cmd_loudness}[a.cmd](a)


if __name__ == "__main__":
    main()
