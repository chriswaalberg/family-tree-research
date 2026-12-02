// The online Workshop: a relay on Cloudflare (one Worker + one Durable Object) for research that doesn't run next to a
// local Workshop, such as Claude Code threads in the cloud. Scripts POST their events here (live.py emit() with
// FTR_LIVE_URL + FTR_LIVE_KEY), and every thread PUTs its "layer": the people it added or changed, by GEDCOM id.
// Pages (viewer/live.html, served here) get the events over a WebSocket and lay the layers on the published tree.
//
// Routes (read = ?k=<READ_KEY> once, then a cookie; write = Authorization: Bearer <WRITE_KEY>):
//   GET  /                 live.html (read)                     GET  /ws?id=<page>       events, live (read)
//   GET  /data.json        the published tree, from SITE (read) GET  /version.json      SITE's version.json (read)
//   GET  /viewer/<path>    SITE's media (read)                  GET  /session           this session's events (read)
//   GET  /layers           every thread's layer, one JSON (read) GET /ping              who watches (read or write)
//   POST /event            one event (write)                    PUT  /layer/<thread>    a thread's layer, gzip JSON (write)
// The Durable Object hibernates between messages; every bit of state lives in its SQLite storage, never in memory.
// The same logic as Hub in scripts/live.py (bars that go grey, round steps shown once, the Changes list): keep both in step.
import LIVE_HTML from "../viewer/live.html";

const C = {
  HISTORY: 80,                  // events a page gets when it opens (the log)
  MAX_TIMELINE: 20000,          // events kept for the replay
  IDLE_NEW: 6 * 3600,           // seconds without an event: the next one starts a new session (like a Workshop that stopped)
  TASK_QUIET: 30 * 60,          // a bar without a step this long turns grey
  TASK_QUIET_GONE: 3 * 3600,    // ...and leaves this long after its last step
  TASK_STOPPED_GONE: 10 * 60,   // a bar stopped on purpose stays grey this long
  SWEEP: 30,                    // seconds between sweeps while bars are open
  BEAT_FRESH: 20,               // a "visible" report counts this long (pages report every few seconds)
  LAYER_DAYS: 7,                // a layer nobody updated this long is dropped (its thread's work is published or gone)
  LAYER_MAX: 20 * 1024 * 1024,  // bytes, gzip
  FOCUS_MAX: 10 * 60,
};
const STEP_CHANGES = ["event", "drop_event", "aka", "places", "note"];
const NOINDEX = { "X-Robots-Tag": "noindex, nofollow" };
const json = (o, s = 200, h = {}) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...NOINDEX, ...h } });
const text = (t, s = 200) => new Response(t, { status: s, headers: { "Content-Type": "text/plain; charset=utf-8", ...NOINDEX } });

function same(a, b) {  // constant time enough for keys
  if (!a || !b || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
const stable = v => Array.isArray(v) ? "[" + v.map(stable).join(",") + "]"
  : v && typeof v === "object" ? "{" + Object.keys(v).sort().map(k => JSON.stringify(k) + ":" + stable(v[k])).join(",") + "}" : JSON.stringify(v);
function cookie(req, name) {
  const m = (req.headers.get("Cookie") || "").match(new RegExp("(?:^|;\\s*)" + name + "=([^;]+)"));
  return m ? decodeURIComponent(m[1]) : null;
}

export default {
  async fetch(req, env) {
    const u = new URL(req.url), p = u.pathname;
    if (p === "/robots.txt") return text("User-agent: *\nDisallow: /\n");
    const bearer = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    const write = same(bearer, env.WRITE_KEY);
    const k = u.searchParams.get("k");
    const read = write || same(k, env.READ_KEY) || same(cookie(req, "ftrw"), env.READ_KEY);
    const stub = () => env.WORKSHOP.get(env.WORKSHOP.idFromName("main"));
    if (req.method === "POST" && p === "/event") return write ? stub().fetch(req) : text("needs the write key", 403);
    if (req.method === "PUT" && p.startsWith("/layer/")) return write ? stub().fetch(req) : text("needs the write key", 403);
    if (!read) return text("This Workshop needs its address with ?k=…", 403);
    if (p === "/" || p === "/index.html") {
      const h = { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", ...NOINDEX };
      if (k) h["Set-Cookie"] = `ftrw=${encodeURIComponent(k)}; Path=/; Max-Age=2592000; Secure; HttpOnly; SameSite=Lax`;
      // the page learns it is online from this line (REMOTE in live.html): events over a WebSocket, the tree from the site + layers
      const html = LIVE_HTML.replace("<head>", '<head><meta name="robots" content="noindex"><script>window.FTR_REMOTE=1</script>');
      return new Response(html, { headers: h });
    }
    if (p === "/ws" || p === "/session" || p === "/layers" || p === "/ping") return stub().fetch(req);
    if (p === "/data.json" || p === "/version.json" || p.startsWith("/viewer/")) {
      if (!env.SITE) return text("no SITE set for this relay", 404);
      const path = p.startsWith("/viewer/") ? p.slice("/viewer".length) : p;
      if (path.includes("..")) return text("not found", 404);
      const r = await fetch(env.SITE.replace(/\/$/, "") + path + (path.endsWith(".json") ? "?v=" + Date.now() : ""), { cf: { cacheTtl: 0 } });
      const h = new Headers(r.headers);
      for (const [a, b] of Object.entries(NOINDEX)) h.set(a, b);
      if (path.endsWith(".json")) h.set("Cache-Control", "no-store");
      return new Response(r.body, { status: r.status, headers: h });
    }
    return text("not found", 404);
  },
};

export class Workshop {
  constructor(ctx, env) {
    this.ctx = ctx;
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS ev (seq INTEGER PRIMARY KEY AUTOINCREMENT, t REAL, hist INTEGER, body TEXT);
      CREATE TABLE IF NOT EXISTS task (name TEXT PRIMARY KEY, body TEXT);
      CREATE TABLE IF NOT EXISTS seen (k TEXT PRIMARY KEY);
      CREATE TABLE IF NOT EXISTS chg (seq INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT);
      CREATE TABLE IF NOT EXISTS layer (thread TEXT PRIMARY KEY, t REAL, body BLOB);
      CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);`);
    // a ping from a page is answered without waking this object
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
  }

  meta(k, v) {
    if (v === undefined) {
      const r = this.sql.exec("SELECT v FROM meta WHERE k=?", k).toArray()[0];
      return r ? JSON.parse(r.v) : null;
    }
    this.sql.exec("INSERT OR REPLACE INTO meta (k, v) VALUES (?, ?)", k, JSON.stringify(v));
  }
  now() { return Date.now() / 1000; }

  // ---- who watches (the three states of live.py: open, in view)
  viewState() {
    const now = this.now(), pages = {};
    for (const ws of this.ctx.getWebSockets()) {
      const a = ws.deserializeAttachment() || {};
      const id = a.id || Math.random().toString(36);
      const o = pages[id] || (pages[id] = { visible: false, here: false, size: "", said: null });
      if (a.vis && now - (a.beat || 0) <= C.BEAT_FRESH) o.visible = true;
      if (a.size) o.size = a.size;
      if (a.beat) o.said = Math.round(now - a.beat);
    }
    const ps = Object.values(pages);
    return { viewers: ps.length, visible: ps.some(p => p.visible), visible_here: false, pages: ps };
  }

  broadcast(ev) {
    const s = JSON.stringify(ev);
    for (const ws of this.ctx.getWebSockets()) { try { ws.send(s); } catch (e) { } }
  }

  // ---- a new session after a long quiet: the log, the bars, the changes and the replay start fresh (layers stay)
  maybeNewSession(now) {
    const last = this.meta("last");
    if (last == null || now - last > C.IDLE_NEW) {
      this.sql.exec("DELETE FROM ev; DELETE FROM task; DELETE FROM seen; DELETE FROM chg;");
      this.meta("start", Math.round(now * 100) / 100);
    }
    this.meta("last", now);
  }

  tasks() { return this.sql.exec("SELECT body FROM task").toArray().map(r => JSON.parse(r.body)); }

  addChanges(t, items, title) {
    if (!items || !items.length) return null;
    const g = { t, items };
    if (title) g.title = title;
    this.sql.exec("INSERT INTO chg (body) VALUES (?)", JSON.stringify(g));
    return g;
  }

  stopTasks(task, who, why, now) {
    let n = 0;
    for (const e of this.tasks()) {
      if (e.stopped || (task != null && e.task !== task) || (who != null && e.who !== who)) continue;
      this.send({ ...e, t: Math.round(now * 100) / 100, stopped: why, last: e.t }, true, false);
      n++;
    }
    return n;
  }

  dropGrey() {
    for (const e of this.tasks()) if (e.stopped) this.send({ kind: "progress", t: this.now(), task: e.task, gone: true }, false, false);
  }

  sweep(now) {
    for (const e of this.tasks()) {
      if (!e.stopped) {
        if (now - (e.t || now) > C.TASK_QUIET) this.stopTasks(e.task, null, "quiet", now);
        continue;
      }
      const gone = e.stopped === "quiet" ? (e.last || e.t) + C.TASK_QUIET_GONE : e.t + C.TASK_STOPPED_GONE;
      if (now > gone) this.send({ kind: "progress", t: now, task: e.task, gone: true }, false, false);
    }
  }

  // Hub.send in live.py
  send(ev, keep = true, use = true) {
    const now = this.now();
    if (use) this.meta("last", now);
    if (ev.kind === "focus") { this.meta("focus", String(ev.person || "").trim() || null); this.meta("focus_t", now); }
    if (ev.kind === "stop") {
      if (ev.grey) this.dropGrey();
      else if (ev.task != null || ev.who) this.stopTasks(ev.task ?? null, ev.task == null ? ev.who : null, "stop", ev.t || now);
      return;
    }
    if (ev.kind === "steps") {
      const rnd = String(ev.round || ""), fresh = [];
      for (const st of ev.steps || []) {
        const k = rnd + stable(st);
        if (this.sql.exec("SELECT 1 FROM seen WHERE k=?", k).toArray().length) continue;
        this.sql.exec("INSERT INTO seen (k) VALUES (?)", k);
        fresh.push(st);
      }
      if (!fresh.length) return;
      ev = { ...ev, steps: fresh };
      const g = this.addChanges(ev.t || now, fresh.filter(s => STEP_CHANGES.includes(s.op)).map(s => ({ ...s, op: "step:" + s.op })), ev.title || ev.round);
      if (g) ev.ch = g;
    }
    if (ev.kind === "data") {  // a thread's layer changed: the producer sends what changed (tree_changes), we keep it for the Changes tab
      const g = this.addChanges(ev.t || now, ev.items, ev.title);
      delete ev.items;
      if (g) ev.ch = g;
      keep = false;
    }
    if (ev.kind === "progress") {
      const name = String(ev.task ?? "");
      const oldRow = this.sql.exec("SELECT body FROM task WHERE name=?", name).toArray()[0];
      const old = oldRow ? JSON.parse(oldRow.body) : null;
      const first = !old || !!old.stopped, done = ev.done === ev.total || !!ev.gone;
      if (done) this.sql.exec("DELETE FROM task WHERE name=?", name);
      else this.sql.exec("INSERT OR REPLACE INTO task (name, body) VALUES (?, ?)", name, JSON.stringify(ev));
      keep = keep && !ev.gone && (first || done || !!ev.stopped);
      if (!done) this.alarmSoon();
    }
    if (use && ev.kind !== "hello" && ev.kind !== "data") this.meta("work", now);
    const n = this.sql.exec("SELECT count(*) AS n FROM ev").one().n;
    if (n < C.MAX_TIMELINE) this.sql.exec("INSERT INTO ev (t, hist, body) VALUES (?, ?, ?)", ev.t || now, keep ? 1 : 0, JSON.stringify(ev));
    this.broadcast(ev);
  }

  async alarmSoon() {
    if (!(await this.ctx.storage.getAlarm())) await this.ctx.storage.setAlarm(Date.now() + C.SWEEP * 1000);
  }
  async alarm() {
    this.sweep(this.now());
    if (this.tasks().length) await this.ctx.storage.setAlarm(Date.now() + C.SWEEP * 1000);
  }

  hello() {
    const hist = this.sql.exec("SELECT body FROM ev WHERE hist=1 ORDER BY seq DESC LIMIT ?", C.HISTORY).toArray().reverse().map(r => JSON.parse(r.body));
    const changes = this.sql.exec("SELECT body FROM chg ORDER BY seq").toArray().map(r => JSON.parse(r.body));
    return { kind: "hello", history: hist, tasks: this.tasks(), changes };
  }

  async fetch(req) {
    const u = new URL(req.url), p = u.pathname, now = this.now();
    if (p === "/ws") {
      if (req.headers.get("Upgrade") !== "websocket") return text("expected a WebSocket", 426);
      const [client, server] = Object.values(new WebSocketPair());
      this.ctx.acceptWebSocket(server);
      server.serializeAttachment({ id: (u.searchParams.get("id") || "").slice(0, 40), vis: false, beat: 0 });
      server.send(JSON.stringify(this.hello()));
      return new Response(null, { status: 101, webSocket: client });
    }
    if (p === "/event" && req.method === "POST") {
      let ev;
      try { ev = await req.json(); if (!ev || typeof ev !== "object" || !ev.kind) throw 0; } catch (e) { return text("bad event", 400); }
      for (const k of Object.keys(ev)) if (typeof ev[k] === "string") ev[k] = ev[k].slice(0, 400);
      if (ev.kind !== "data") this.maybeNewSession(now);
      this.send(ev);
      return json({ ok: true, ...this.viewState() });
    }
    if (p.startsWith("/layer/") && req.method === "PUT") {
      const thread = decodeURIComponent(p.slice(7)).slice(0, 80);
      const body = await req.arrayBuffer();
      if (!thread || body.byteLength > C.LAYER_MAX) return text("bad layer", 400);
      this.maybeNewSession(now);
      this.sql.exec("INSERT OR REPLACE INTO layer (thread, t, body) VALUES (?, ?, ?)", thread, now, body);
      this.sql.exec("DELETE FROM layer WHERE t < ?", now - C.LAYER_DAYS * 86400);
      return json({ ok: true, ...this.viewState() });
    }
    if (p === "/layers") {
      // every layer as one JSON list; the bodies are gzip, so they are unpacked here (small: only changed people)
      const out = [];
      for (const r of this.sql.exec("SELECT thread, t, body FROM layer ORDER BY t").toArray()) {
        try {
          const s = new Response(new Blob([r.body]).stream().pipeThrough(new DecompressionStream("gzip")));
          out.push({ thread: r.thread, t: r.t, layer: await s.json() });
        } catch (e) { }
      }
      return json(out);
    }
    if (p === "/session") {
      const events = this.sql.exec("SELECT body FROM ev ORDER BY seq").toArray().map(r => JSON.parse(r.body));
      return json({ start: this.meta("start") || now, events });
    }
    if (p === "/ping") {
      const f = this.meta("focus"), ft = this.meta("focus_t") || 0;
      return json({ relay: true, start: this.meta("start"), work: this.meta("work"), focus: now - ft < C.FOCUS_MAX ? f : null, ...this.viewState() });
    }
    return text("not found", 404);
  }

  async webSocketMessage(ws, msg) {
    let r;
    try { r = JSON.parse(msg); } catch (e) { return; }
    if (r && r.seen) {  // the page says whether it is in view (POST /seen in live.py)
      const a = ws.deserializeAttachment() || {}, s = r.seen;
      a.vis = !!s.visible; a.beat = this.now();
      if (s.w) a.size = `${s.w}x${s.h} ${s.vs || ""}${s.fps != null ? ` ${s.fps} fps` : ""}`.trim();
      ws.serializeAttachment(a);
    }
  }
  async webSocketClose(ws) { try { ws.close(); } catch (e) { } }
  async webSocketError() { }
}
