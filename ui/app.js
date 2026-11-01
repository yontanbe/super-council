// Super Council console. Plain ES modules, no build step, served by council/web.py.
import { md, esc, setSectionHints } from "./md.js";
import { BANNER, BANNER_NARROW } from "./banner.js";

// ------------------------------------------------------------------ vocabulary
const MODES = {
  debate: { key: "d", desc: "every seat answers alone, cross examines a neighbour, revises; the chair rules" },
  swarm: { key: "s", desc: "the question splits into sub questions, many workers research in parallel, red team review" },
  deep: { key: "D", desc: "a swarm maps the ground, then the full council debates the findings" },
  research: { key: "r", desc: "evidence pack only: search, pages, stock data, SEC, news. no models" },
};
const DOMAINS = { general: "general", stock: "stock", longterm: "long term", product: "product" };
const ROLE_SHORT = (r) => (r || "").replace(/^asks /, "asks ").replace(/^replies to /, "replies to ");

// model families: color per lab so a seat is recognisable at a glance
const FAM = {
  claude: "#e08a5e", openai: "#22c39a", kimi: "#9b8cff", glm: "#3cc6e8", deepseek: "#6d8bff", nvidia: "#86d01c",
  google: "#f2b33d", qwen: "#c084fc", xai: "#c9ced8", meta: "#4b8ff7", mistral: "#ff8a3d", perplexity: "#2bc4d8",
};
const PREFIX = {
  openai: "openai", moonshotai: "kimi", "z-ai": "glm", zai: "glm", thudm: "glm", deepseek: "deepseek", "deepseek-ai": "deepseek",
  nvidia: "nvidia", google: "google", qwen: "qwen", "x-ai": "xai", "meta-llama": "meta", mistralai: "mistral", perplexity: "perplexity", anthropic: "claude",
};
function family(provider, model) {
  if (provider === "claude_cli" || provider === "anthropic") return "claude";
  if (provider === "gemini") return "google";
  if (["openai", "xai", "deepseek", "mistral", "perplexity"].includes(provider)) return provider;
  const m = (model || "").toLowerCase();
  if (m.includes("/")) { const p = PREFIX[m.split("/")[0]]; if (p) return p; }
  for (const [k, f] of [["kimi", "kimi"], ["glm", "glm"], ["nemotron", "nvidia"], ["deepseek", "deepseek"], ["qwen", "qwen"], ["llama", "meta"],
    ["gemma", "google"], ["gemini", "google"], ["gpt", "openai"], ["mistral", "mistral"], ["grok", "xai"], ["sonar", "perplexity"]]) if (m.includes(k)) return f;
  return null;
}
function hashColor(s) { let h = 0; for (const c of s || "?") h = (h * 31 + c.charCodeAt(0)) >>> 0; return `hsl(${h % 360} 62% 64%)`; }
function seatFromId(id) { const i = (id || "").indexOf(":"); return i < 0 ? { provider: id || "", model: "" } : { provider: id.slice(0, i), model: id.slice(i + 1) }; }
function colorOf(seat) { const s = typeof seat === "string" ? seatFromId(seat) : seat; const f = family(s.provider, s.model); return f ? FAM[f] : hashColor(s.model || s.provider); }
const sq = (seat) => `<span class="sq" style="--c:${colorOf(seat)}"></span>`;
const seatLabel = (id) => { const s = seatFromId(id); return `${s.provider}/${(s.model || "").split("/").pop()}`; };
function bar(v, width = 10) {
  if (v == null) return `<span class="bar"><i>${"·".repeat(width)}</i><b>?</b></span>`;
  const n = Math.max(0, Math.min(width, Math.round((v / 10) * width)));
  return `<span class="bar">${"█".repeat(n)}<i>${"░".repeat(width - n)}</i><b>${v}</b></span>`;
}
const fmtTime = (sec) => { sec = Math.max(0, Math.round(sec)); return `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`; };

// ------------------------------------------------------------------ state
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const S = {
  status: null, templates: [], tpl: {}, settings: null, draft: null, runs: null,
  jobs: new Map(),
  ui: { tabs: {}, open: new Set(), evFilter: "", runsFilter: "", runsMode: "all", doctorScrapers: true, doctorJob: null,
    tplInputs: store.get("council-tpl-inputs", {}), tplOpts: {}, preview: {}, models: {}, bootSeen: false },
  hist: store.get("council-history", []),
};
const F = Object.assign({ mode: "debate", domain: "general", question: "", tickers: "", urls: "", rounds: 2, workers: 8, cross_exam: true, review: true, research: true, depth: "" },
  store.get("council-form", {}));
const saveForm = () => store.set("council-form", F);
const saveInputs = () => store.set("council-tpl-inputs", S.ui.tplInputs);

async function api(path, opts = {}) {
  const init = { headers: { "X-Council": "1" }, ...opts };
  if (opts.json !== undefined) { init.method = init.method || "POST"; init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.json); }
  const r = await fetch(path, init);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}
function toast(msg, bad = false) {
  const t = document.getElementById("toast");
  t.textContent = (bad ? "error: " : "› ") + msg;
  t.className = "toast on" + (bad ? " bad" : "");
  clearTimeout(toast._t); toast._t = setTimeout(() => (t.className = "toast"), 3400);
}
async function loadStatus() { try { S.status = await api("/api/status"); } catch (e) { toast("server not reachable: " + e.message, true); } }
async function loadTemplates() {
  try {
    S.templates = await api("/api/templates");
    S.tpl = Object.fromEntries(S.templates.map((t) => [t.key, t]));
    setSectionHints(S.templates.flatMap((t) => t.verdict_sections));
  } catch { /* older server */ }
}

// ------------------------------------------------------------------ jobs and reducer
const newStage = () => ({ roster: null, mode: null, cursor: null, seats: {}, order: [], rounds: {}, cross: [], plan: [], reports: {}, reviews: {}, chairOn: false, synthesis: "" });
const newModel = () => ({ logs: [], stages: {}, stageOrder: [], stage: null, evidence: null, evidenceState: null, result: null, error: null, doctor: [] });
function stageOf(m) { const k = m.stage || "main"; if (!m.stages[k]) { m.stages[k] = newStage(); m.stageOrder.push(k); } return m.stages[k]; }
function reduce(job, ev) {
  const m = job.model;
  switch (ev.type) {
    case "log": m.logs.push(ev); break;
    case "stage": m.stage = ev.name; stageOf(m); break;
    case "roster": {
      const s = stageOf(m); s.roster = ev; s.mode = ev.mode;
      for (const seat of ev.seats) { s.seats[seat.seat] = { ...seat, role: ev.roles ? ev.roles[seat.seat] : "", state: "idle", conf: [], tasks: 0, done: 0 }; s.order.push(seat.seat); }
      break;
    }
    case "phase": {
      if (ev.name === "evidence") { m.evidenceState = "running"; break; }
      const s = stageOf(m);
      s.cursor = ev.name === "round" ? `round:${ev.round}` : ev.name;
      if (ev.name === "round") { s.rounds[ev.round] = s.rounds[ev.round] || []; for (const id of s.order) if (s.seats[id].state !== "fail" || ev.round === 1) s.seats[id].state = "thinking"; }
      if (ev.name === "cross_exam") for (const id of s.order) if (s.seats[id].state === "ok") s.seats[id].state = "thinking";
      if (ev.name === "chair") { s.chairOn = true; for (const id of s.order) if (s.seats[id].state === "thinking") s.seats[id].state = "ok"; }
      break;
    }
    case "evidence": m.evidence = ev; m.evidenceState = "done"; break;
    case "evidence_add": {
      const add = ev.blocks.map((b) => ({ ...b, followup: true }));
      if (!m.evidence) m.evidence = { chars: 0, blocks: [], notes: "" };
      m.evidence = { ...m.evidence, chars: m.evidence.chars + ev.chars, blocks: [...m.evidence.blocks, ...add],
        notes: [m.evidence.notes, ev.notes].filter(Boolean).join("\n") };
      m.followupQueries = ev.queries || [];
      break;
    }
    case "plan": { const s = stageOf(m); s.plan = ev.subqs; for (const p of ev.subqs) if (s.seats[p.seat]) { s.seats[p.seat].tasks++; s.seats[p.seat].state = "thinking"; } break; }
    case "turn": {
      const s = stageOf(m), t = ev.turn, seat = s.seats[t.seat];
      if (t.phase === "answer") { (s.rounds[t.round] = s.rounds[t.round] || []).push(t); if (seat) { seat.state = t.ok ? "ok" : "fail"; seat.conf[t.round - 1] = t.confidence; seat.last = t; } }
      else if (t.phase === "question" || t.phase === "reply") { s.cross.push(t); if (seat && t.phase === "reply") seat.state = "ok"; }
      else if (t.phase === "report") { s.reports[t.topic] = t; if (seat) { seat.done++; seat.last = t; seat.state = !t.ok ? "fail" : seat.done >= seat.tasks ? "ok" : "thinking"; } }
      else if (t.phase === "review") s.reviews[t.topic] = t;
      break;
    }
    case "swarm_done": { const s = m.stages.swarm; if (s) { s.synthesis = ev.synthesis; s.chairOn = false; s.cursor = "done"; } break; }
    case "doctor_seat": m.doctor.push(ev.row); break;
    case "result": job.status = "done"; m.result = ev.result; for (const s of Object.values(m.stages)) { s.chairOn = false; s.cursor = "done"; } break;
    case "error": job.status = "error"; m.error = ev.msg; break;
    case "cancelled": job.status = "cancelled"; break;
  }
}
function ensureJob(sm) {
  let job = S.jobs.get(sm.id);
  if (!job) { job = { id: sm.id, kind: sm.kind, params: sm.params || {}, status: sm.status, created: sm.created, events: [], model: newModel(), es: null, loaded: false }; S.jobs.set(job.id, job); }
  else job.status = sm.status;
  return job;
}
async function openJob(id) {
  let job = S.jobs.get(id);
  if (!job || !job.loaded) {
    const snap = await api(`/api/run/${id}`);
    job = ensureJob(snap); job.params = snap.params || job.params; job.events = []; job.model = newModel();
    for (const ev of snap.events_list) { job.events.push(ev); reduce(job, ev); }
    job.status = snap.status; job.loaded = true;
  }
  if (job.status === "running" && !job.es) connect(job);
  return job;
}
function connect(job) {
  const es = new EventSource(`/api/run/${job.id}/events?from=${job.events.length}`);
  job.es = es;
  es.onmessage = (e) => {
    const ev = JSON.parse(e.data);
    if (ev.i < job.events.length) return;
    job.events.push(ev); reduce(job, ev);
    if (ev.type === "result") { toast(job.kind === "doctor" ? "health check finished" : `run ${job.id.slice(0, 6)} finished. verdict ready`); S.runs = null; }
    if (ev.type === "error") toast(`run ${job.id.slice(0, 6)} failed: ${ev.msg}`, true);
    schedule();
  };
  es.addEventListener("end", () => { es.close(); job.es = null; schedule(); });
  es.onerror = () => { if (job.status !== "running") { es.close(); job.es = null; } };
}
async function startJob(params) {
  const sm = await api("/api/run", { json: params });
  const job = ensureJob(sm); job.params = sm.params || params; job.loaded = true; connect(job);
  return job;
}

// ------------------------------------------------------------------ routing and chrome
const $ = (id) => document.getElementById(id);
function route() { const h = location.hash.replace(/^#\/?/, ""); const [name, ...rest] = h.split("/"); return { name: name || "home", arg: decodeURIComponent(rest.join("/")) }; }
let pending = false;
function schedule() { if (pending) return; pending = true; requestAnimationFrame(() => { pending = false; render(true); }); }
const readyOf = (d = "general") => { const r = S.status?.rosters?.[d]; return r ? r.seats.filter((s) => s.ready).length : 0; };
const running = () => [...S.jobs.values()].filter((j) => j.status === "running");

function renderTop() {
  const st = S.status, g = st?.rosters?.general;
  const chair = g?.chair?.seat || "first working seat";
  const search = (st?.search || []).filter((x) => x.ready).map((x) => x.name).join(st?.defaults?.search_mode === "first" ? " › " : " + ") || "none";
  const run = running().length;
  $("top").innerHTML = `
    <button class="menu" data-act="menu" aria-label="menu">≡</button>
    <span class="seg brand">❯ <b>SUPER</b>COUNCIL</span>
    <span class="seg opt">seats <b class="${readyOf() ? "green" : "red"}">${readyOf()}</b><span class="dim">/${g?.seats.length || 0}</span></span>
    <span class="seg opt">chair <span class="amber">${esc(chair)}</span></span>
    <span class="seg opt">search <span class="cyan">${esc(search)}</span></span>
    <span class="seg">${run ? `<span class="spin"></span><span class="amber">${run} running</span>` : '<span class="dim">idle</span>'}</span>
    <span class="seg grow"></span>
    <span class="seg opt dim" id="clock">${new Date().toLocaleTimeString("en-GB")}</span>
    <button class="opt" data-act="crt" title="scanlines">crt</button>
    <button data-act="theme" title="theme">${document.documentElement.dataset.theme === "light" ? "dark" : "light"}</button>`;
}
function renderTree() {
  const r = route();
  const on = (n, a = "") => (r.name === n && (a === "" || r.arg === a) ? "on" : "");
  const jobs = [...S.jobs.values()].sort((a, b) => b.created - a.created).slice(0, 8);
  const glyph = (j) => (j.status === "running" ? '<span class="spin"></span>' : j.status === "done" ? '<span class="green">✓</span>' : '<span class="red">✗</span>');
  const tplRows = S.templates.map((t, i) => `<a href="#/t/${t.key}" class="${on("t", t.key)}"><span class="k">${i + 1}</span><span class="ell">${esc(t.title)}</span><span class="x">/${esc(t.command)}</span></a>`).join("");
  $("tree").innerHTML = `
    <div class="path">~/<b>super-council</b></div>
    <a href="#/" class="${on("home")}"><span class="k">g</span><span>home</span><span class="x"></span></a>
    <h6>templates</h6>${tplRows}
    <h6>modes</h6>
    ${Object.entries(MODES).map(([k, m]) => `<a href="#/new" data-act="setmode" data-v="${k}" class="${r.name === "new" && F.mode === k ? "on" : ""}"><span class="k">${m.key}</span><span>${k}</span><span class="x"></span></a>`).join("")}
    ${jobs.length ? `<h6>session</h6>${jobs.map((j) => `<a href="#/live/${j.id}" class="job ${on("live", j.id)}"><span class="g">${glyph(j)}</span><span class="ell">${esc(j.kind === "doctor" ? "health check" : j.params.title || j.params.question || "")}</span>
      <small>${esc(j.id.slice(0, 6))} · ${esc(j.params.template ? "tpl " + j.params.template : j.kind)}</small></a>`).join("")}` : ""}
    <h6>system</h6>
    <a href="#/runs" class="${on("runs")}"><span class="k">h</span><span>history</span><span class="x">${S.runs ? S.runs.length : ""}</span></a>
    <a href="#/roster" class="${on("roster")}"><span class="k">k</span><span>roster &amp; keys</span><span class="x"></span></a>
    <a href="#/doctor" class="${on("doctor")}"><span class="k">x</span><span>doctor</span><span class="x"></span></a>
    <a href="#/help" class="${on("help")}"><span class="k">?</span><span>help</span><span class="x"></span></a>
    <h6>views</h6>
    <a href="/"><span class="k">↗</span><span>chat view</span><span class="x"></span></a>`;
}
function renderKeys() {
  const r = route();
  const k = (key, label) => `<span><b>${key}</b>${label}</span>`;
  let keys;
  if (r.name === "live") keys = [k("v", "verdict"), k("t", "transcript"), k("q", "cross-exam"), k("c", "confidence"), k("b", "board"), k("e", "evidence"), k("l", "log"), k("^C", "stop")];
  else if (r.name === "t" || r.name === "new") keys = [k("^⏎", "run"), k("esc", "leave field"), k("/", "command"), k("g", "home")];
  else keys = [k("1-5", "templates"), k("n", "free question"), k("h", "history"), k("k", "roster"), k("x", "doctor"), k("?", "help"), k("/", "command")];
  $("keys").innerHTML = keys.join("") + `<span class="r">v${esc(S.status?.version || "")} · 127.0.0.1 only</span>`;
  const path = r.name === "home" ? "~" : `~/${r.name}${r.arg ? "/" + r.arg.slice(0, 18) : ""}`;
  $("ps").innerHTML = `council@local:<i>${esc(path)}</i><b> ❯</b>`;
}
function render(fromStream = false) {
  const a = document.activeElement;
  renderTop(); renderTree(); renderKeys();
  if (fromStream && a && $("view").contains(a) && /INPUT|TEXTAREA|SELECT/.test(a.tagName)) return;
  const r = route();
  const views = { home: viewHome, t: () => viewTemplate(r.arg), new: viewNew, live: () => viewLive(r.arg), runs: () => (r.arg ? viewRun(r.arg) : viewRuns()), roster: viewRoster, doctor: viewDoctor, help: viewHelp };
  (views[r.name] || viewHome)();
}

// ------------------------------------------------------------------ home
function bootLines() {
  const st = S.status;
  if (!st) return [["fail", "server not reachable"]];
  const L = [];
  const g = st.rosters.general;
  const ready = g.seats.filter((s) => s.ready).length;
  L.push([ready ? "ok" : "fail", `roster general      ${ready}/${g.seats.length} seats ready`]);
  const reasons = {};
  for (const s of g.seats) if (!s.ready) (reasons[s.reason] = reasons[s.reason] || []).push(s.label);
  for (const [why, list] of Object.entries(reasons)) L.push(["warn", `${list.length} skipped           ${why}`]);
  for (const d of ["stock", "longterm", "product"]) if (st.rosters[d].sources.seats !== g.sources.seats) L.push(["ok", `roster ${d.padEnd(12)} ${st.rosters[d].seats.filter((s) => s.ready).length}/${st.rosters[d].seats.length} seats (own list)`]);
  L.push([g.chair ? (g.chair.ready ? "ok" : "warn") : "ok", `chair               ${g.chair ? g.chair.seat + (g.chair.ready ? "" : " (not ready)") : "first working seat"}`]);
  const chain = st.search.map((x) => x.name + (x.ready ? "" : "?")).join(st.defaults.search_mode === "all" ? " + " : " › ");
  const all = st.defaults.search_mode === "all";
  L.push(["ok", `search engines      ${chain} ${all ? "(all at once, merged)" : "(first that answers)"}`]);
  L.push(["ok", `research depth      ${st.defaults.depth} (quick · standard · deep)`]);
  L.push([st.scrapers.edgar ? (st.scrapers.edgar_agent ? "ok" : "warn") : "warn", `sec edgar           ${st.scrapers.edgar ? "on" : "off"}${st.scrapers.edgar_agent ? "" : " (set EDGAR_USER_AGENT)"}`]);
  L.push(["ok", `google news         ${st.scrapers.news ? "on" : "off"}`]);
  L.push(["ok", `cross examination   ${st.defaults.cross_exam ? "on by default" : "per run"}`]);
  L.push(["ok", `templates           ${S.templates.length} loaded`]);
  return L;
}
function viewHome() {
  const tag = { ok: "[  OK  ]", warn: "[ WARN ]", fail: "[ FAIL ]" };
  const recent = (S.runs || []).slice(0, 7);
  if (!S.runs) api("/api/runs").then((r) => { S.runs = r; if (route().name === "home") viewHome(); renderTree(); }).catch(() => {});
  $("view").innerHTML = `
    <pre class="banner wide" aria-label="Super Council">${esc(BANNER)}</pre><pre class="banner narrow" aria-hidden="true">${esc(BANNER_NARROW)}</pre>
    <div class="sub">מועצת העל · <b>multi-model research council</b> · v${esc(S.status?.version || "")} · <span class="dim">claude · openai · kimi · glm · deepseek · nemotron · and more</span></div>
    <div class="box" style="margin-top:22px"><span class="t"><b>templates</b> · pick a brief, fill a few fields, the council does the rest</span>
      <div class="tpls">${S.templates.map((t, i) => `
        <button class="tpl" data-act="tpl" data-v="${t.key}">
          <div class="hd"><span class="k">${i + 1}</span><span class="cmdn">/${esc(t.command)}</span><span class="sp"></span><span class="tag">${esc(t.default_mode)}</span></div>
          <div class="nm">${esc(t.title)}</div><p>${esc(t.tagline)}</p>
          <div class="ft"><span>roster ${esc(t.roster_domain)}</span><span>${t.roles.length} roles</span><span>${t.verdict_sections.length} verdict sections</span>${t.privacy_note ? '<span class="amber">private</span>' : ""}</div>
        </button>`).join("")}
        <button class="tpl free" data-act="go" data-href="#/new">
          <div class="hd"><span class="k">n</span><span class="cmdn">/debate · /swarm · /deep</span></div>
          <div class="nm">Free question</div><p>Any question, any mode. Or just type it in the command line below and press Enter.</p>
          <div class="ft"><span>general · stock · long term · product</span></div>
        </button></div></div>
    <div class="cols c2" style="margin-top:8px">
      <div class="box"><span class="t"><b>system</b> · boot</span><span class="tr"><a href="#/doctor">doctor ›</a></span>
        <div class="boot ${S.ui.bootSeen ? "seen" : ""}">${bootLines().map(([k, line], i) => `<div style="--i:${i}"><span class="${k}">${tag[k]}</span> ${esc(line)}</div>`).join("")}
        <div style="--i:12" class="dim">ready. type a question below<span class="blink amber">▊</span></div></div></div>
      <div class="box"><span class="t"><b>recent runs</b></span><span class="tr"><a href="#/runs">all ›</a></span>
        ${recent.length ? `<table class="ls"><tbody>${recent.map((r) => `<tr class="click" data-act="go" data-href="#/runs/${encodeURIComponent(r.name)}"><td class="dim nowrap">${esc((r.date || "").slice(5, 16))}</td><td class="amber nowrap">${esc(r.mode || "")}</td><td class="q"><div class="ell" dir="auto">${esc(r.question || r.name)}</div></td></tr>`).join("")}</tbody></table>` : `<div class="empty">no runs yet. the first verdict will show up here.</div>`}
      </div></div>`;
  S.ui.bootSeen = true;
}

// ------------------------------------------------------------------ seats, roles and estimates
function rosterRows(domain, roles, mode) {
  const r = S.status?.rosters?.[domain];
  if (!r) return `<div class="dim">loading…</div>`;
  const seats = mode === "swarm" ? r.swarm : r.seats;
  const rows = seats.map((s, i) => `<div><span>${s.ready ? sq(s) : '<span class="red">✗</span>'}</span><span class="ell ${s.ready ? "hi" : "dim"}">${esc(s.label)}</span><span class="ell ${s.ready ? "dim2" : "red"}">${esc(s.ready ? (mode === "swarm" ? "worker" : roles[i % roles.length] || "") : s.reason)}</span></div>`);
  if (r.chair) rows.push(`<div><span class="amber">♛</span><span class="ell amber">${esc(r.chair.label)}</span><span class="dim2">chair${r.chair.ready ? "" : ", not ready"}</span></div>`);
  else rows.push(`<div><span class="amber">♛</span><span class="dim">first working seat</span><span class="dim2">chair</span></div>`);
  return `<div class="roles">${rows.join("")}</div>`;
}
function estimate(mode, domain, rounds, workers, cross, review) {
  const r = S.status?.rosters?.[domain];
  const n = r ? r.seats.filter((s) => s.ready).length : 0;
  const debate = n * rounds + (cross ? 2 * n : 0) + 1;
  const swarm = 1 + workers + (review ? workers : 0) + 1;
  return mode === "debate" ? debate : mode === "swarm" ? swarm : mode === "deep" ? swarm + debate : 0;
}
const chipsHtml = (act, options, cur, extra = "") => `<div class="chips">${options.map(([v, label]) => `<button class="chip ${cur === v ? "on" : ""}" data-act="${act}" data-v="${esc(v)}" ${extra}>${esc(label)}</button>`).join("")}</div>`;
const num = (act, value, min, max) => `<span class="num"><button data-act="${act}" data-d="-1" ${value <= min ? "disabled" : ""}>−</button><output>${value}</output><button data-act="${act}" data-d="1" ${value >= max ? "disabled" : ""}>+</button></span>`;
const tog = (key, on, label, sub, scope) => `<label class="tog"><input type="checkbox" data-opt="${key}" data-scope="${scope}" ${on ? "checked" : ""}><span class="b"></span><span>${label} <small>${sub}</small></span></label>`;
const DEPTH_DESC = {
  quick: "1 query, a few pages. fast and cheap",
  standard: "up to 4 queries from different angles, 8 pages",
  deep: "up to 8 queries, 16 pages, full page text from Exa, then a second search on the gaps the seats report",
};
const depthOf = (O) => (O.mode === "deep" ? "deep" : O.depth || S.status?.defaults?.depth || "standard");
function researchLine(O) {
  if (!O.research) return `<span class="dim">research off</span>`;
  const d = depthOf(O), D = S.status?.depths?.[d];
  const engines = (S.status?.search || []).filter((x) => x.ready).map((x) => x.name);
  const all = (S.status?.defaults?.search_mode || "all") === "all";
  const n = all ? engines.length : 1;
  return `<span class="dim">research ≈ <b class="hi">${D ? D.queries : "?"}</b> queries × <b class="hi">${n}</b> engine${n === 1 ? "" : "s"}${engines.length ? ` (<span class="cyan">${esc(all ? engines.join(" + ") : engines[0])}</span>)` : ""}, ${D ? D.pages : "?"} pages${d === "deep" && O.mode !== "swarm" ? " + gap search" : ""}</span>`;
}
function runOptions(O, scope, domain) {
  const est = estimate(O.mode, domain, O.rounds, O.workers, O.cross_exam, O.review);
  const d = depthOf(O);
  return `
    <div class="field"><label>--mode</label>${chipsHtml("optmode", Object.keys(MODES).map((k) => [k, k]), O.mode, `data-scope="${scope}"`)}</div>
    <div class="dim" style="margin:-2px 0 6px 182px;font-size:12px">${esc(MODES[O.mode].desc)}</div>
    ${O.mode === "debate" || O.mode === "deep" ? `<div class="field"><label>--rounds</label><div>${num(`optnum" data-k="rounds" data-scope="${scope}`, O.rounds, 1, 4)}</div></div>` : ""}
    ${O.mode === "swarm" || O.mode === "deep" ? `<div class="field"><label>--workers</label><div>${num(`optnum" data-k="workers" data-scope="${scope}`, O.workers, 2, 24)}</div></div>` : ""}
    <div class="field"><label>flags</label><div style="display:grid;gap:6px">
      ${O.mode === "debate" || O.mode === "deep" ? tog("cross_exam", O.cross_exam, "--cross-exam", "each seat questions its neighbour", scope) : ""}
      ${O.mode === "swarm" || O.mode === "deep" ? tog("review", O.review, "--red-team", "another seat attacks every report", scope) : ""}
      ${tog("research", O.research, "--research", "search, pages, data and news before the models start", scope)}
    </div></div>
    ${O.research ? `<div class="field"><label>--depth</label><div>${O.mode === "deep" ? '<span class="tag amber">deep</span> <span class="dim">deep mode always researches deep</span>'
      : chipsHtml("optdepth", [["quick", "quick"], ["standard", "standard"], ["deep", "deep"]], d, `data-scope="${scope}"`)}
      <div class="dim" style="font-size:12px;margin-top:4px">${esc(DEPTH_DESC[d])}</div></div></div>` : ""}
    <div class="row" style="margin-top:12px"><button class="btn go" data-act="run" data-scope="${scope}">⏎ CONVENE THE COUNCIL <span class="kb">ctrl+enter</span></button><span class="sp"></span>
      <span style="display:grid;justify-items:end;gap:2px">${O.mode !== "research" ? `<span class="dim">≈ <b class="hi">${est}</b> model calls</span>` : `<span class="dim">no model calls</span>`}${researchLine(O)}</span></div>`;
}

// ------------------------------------------------------------------ templates
function tplState(key) {
  const t = S.tpl[key];
  if (!S.ui.tplInputs[key]) S.ui.tplInputs[key] = Object.fromEntries(t.fields.map((f) => [f.key, f.default || (f.kind === "select" && f.required ? f.options[0] : "")]));
  if (!S.ui.tplOpts[key]) S.ui.tplOpts[key] = { mode: t.default_mode, rounds: t.default_rounds, workers: 6, cross_exam: true, review: true, research: t.research_default, depth: "" };
  return [t, S.ui.tplInputs[key], S.ui.tplOpts[key]];
}
const flag = (k) => "--" + k.replace(/_/g, "-");
function fieldHtml(f, v) {
  const lab = `<label for="f-${f.key}">${flag(f.key)}${f.required ? ' <span class="req">*</span>' : ""}<small>${esc(f.label)}</small></label>`;
  let ctl;
  if (f.kind === "select" && f.options.length <= 8 && f.options.every((o) => o.length <= 22)) ctl = chipsHtml("fchip", f.options.map((o) => [o, o]), v, `data-k="${f.key}"`);
  else if (f.kind === "select") ctl = `<select class="sel" id="f-${f.key}" data-f="${f.key}">${f.options.map((o) => `<option ${o === v ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>`;
  else if (f.kind === "textarea") ctl = `<textarea class="ta" id="f-${f.key}" data-f="${f.key}" dir="auto" placeholder="${esc(f.placeholder)}">${esc(v)}</textarea>`;
  else ctl = `<input class="inp" id="f-${f.key}" data-f="${f.key}" dir="auto" ${f.kind === "number" ? 'inputmode="decimal"' : ""} placeholder="${esc(f.placeholder)}" value="${esc(v)}">`;
  return `<div class="field">${lab}<div>${ctl}${f.help ? `<div class="dim" style="font-size:11.5px;margin-top:3px">${esc(f.help)}</div>` : ""}</div></div>`;
}
function cmdPreview(t, I, O) {
  const q = (v) => { const s = String(v).replace(/\s+/g, " "); return /\s|"/.test(s) ? `"${s.replace(/"/g, '\\"').slice(0, 64)}${s.length > 64 ? "…" : ""}"` : s; };
  const lines = [`<span class="c">$</span> council template <span class="s">${esc(t.key)}</span> \\`];
  for (const f of t.fields) if (I[f.key]) lines.push(`    <span class="f">${esc(flag(f.key))}</span> ${esc(q(I[f.key]))} \\`);
  const tail = [`<span class="f">--mode</span> ${O.mode}`];
  if (O.mode !== "swarm" && O.mode !== "research") tail.push(`<span class="f">--rounds</span> ${O.rounds}`);
  if (O.mode !== "debate" && O.mode !== "research") tail.push(`<span class="f">--workers</span> ${O.workers}`);
  if (O.cross_exam && O.mode !== "swarm" && O.mode !== "research") tail.push(`<span class="f">--cross-exam</span>`);
  if (O.review && (O.mode === "swarm" || O.mode === "deep")) tail.push(`<span class="f">--red-team</span>`);
  tail.push(`<span class="f">--research</span> ${O.research ? "on" : "off"}`);
  if (O.research) tail.push(`<span class="f">--depth</span> ${depthOf(O)}`);
  lines.push("    " + tail.join(" "));
  return lines.join("\n");
}
let previewTimer = null;
function refreshPreview(key) {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(async () => {
    const [t, I, O] = tplState(key);
    try {
      const p = await api(`/api/templates/${key}/preview`, { json: { inputs: I } });
      S.ui.preview[key] = p;
      const el = $("pv-q"); if (el) el.textContent = p.question;
      const ms = $("pv-missing"); if (ms) ms.innerHTML = p.missing.length ? `<span class="red">missing: ${esc(p.missing.join(", "))}</span>` : `<span class="green">✓ ready</span>`;
      const go = document.querySelector('[data-act="run"]'); if (go) go.disabled = p.missing.length > 0;
      const sr = $("pv-search"); if (sr) sr.textContent = O.research ? p.search : "(research off)";
    } catch { /* ignore */ }
    const c = $("pv-cmd"); if (c) c.innerHTML = cmdPreview(t, I, O);
  }, 180);
}
function viewTemplate(key) {
  if (!S.tpl[key]) { $("view").innerHTML = `<div class="empty">unknown template: ${esc(key)}. try /help</div>`; return; }
  const [t, I, O] = tplState(key);
  const idx = S.templates.findIndex((x) => x.key === key) + 1;
  const p = S.ui.preview[key];
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">template ${idx}</span><span class="hi">/${esc(t.command)}</span><span class="dim">roster ${esc(t.roster_domain)} · evidence ${esc(t.evidence_domain)} · ${t.roles.length} roles</span></div>
    <div class="question" style="font-size:22px">${esc(t.title)}</div>
    <div class="dim2" style="font-family:var(--sans);margin:2px 0 6px">${esc(t.tagline)}</div>
    <div class="cols c-main">
      <div>
        <div class="box focus"><span class="t"><b>parameters</b></span><span class="tr" id="pv-missing"></span>
          ${t.fields.map((f) => fieldHtml(f, I[f.key] || "")).join("")}</div>
        ${t.privacy_note ? `<div class="privacy" style="margin-top:14px">🔒 ${esc(t.privacy_note)}</div>` : ""}
        <div class="box"><span class="t"><b>run</b></span>${runOptions(O, "tpl:" + key, t.roster_domain)}</div>
      </div>
      <div>
        <div class="box"><span class="t"><b>command</b></span><pre class="code" id="pv-cmd">${cmdPreview(t, I, O)}</pre></div>
        <div class="box"><span class="t"><b>prompt</b> · what every seat receives</span><pre class="code preview" id="pv-q" dir="auto">${esc(p?.question || "…")}</pre>
          <div class="dim" style="margin-top:8px;font-size:12px">evidence search › <span class="cyan" id="pv-search">${esc(O.research ? p?.search || "" : "(research off)")}</span></div></div>
        <div class="box"><span class="t"><b>seats &amp; roles</b></span>${rosterRows(t.roster_domain, t.roles, O.mode)}</div>
        <div class="box"><span class="t"><b>verdict sections</b></span><div class="roles">${t.verdict_sections.map((v, i) => `<div><span class="dim">${String(i + 1).padStart(2, "0")}</span><span style="grid-column:span 2" class="dim2">${esc(v)}</span></div>`).join("")}</div></div>
      </div>
    </div>`;
  refreshPreview(key);
}

// ------------------------------------------------------------------ free question
function viewNew() {
  const roles = S.status?.rosters?.[F.domain]?.roles || [];
  const showT = F.domain === "stock" || F.domain === "longterm";
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">free question</span><span class="hi">/${esc(F.mode)}</span><span class="dim">${esc(MODES[F.mode].desc)}</span></div>
    <div class="cols c-main" style="margin-top:6px">
      <div>
        <div class="box focus"><span class="t"><b>question</b></span>
          <div class="field"><label>--domain</label>${chipsHtml("domain", Object.entries(DOMAINS), F.domain)}</div>
          <div class="field"><label>--question <span class="req">*</span></label><textarea class="ta big" id="q" dir="auto" placeholder="Ask anything. Hebrew or English.">${esc(F.question)}</textarea></div>
          ${showT ? `<div class="field"><label>--tickers<small>comma separated</small></label><input class="inp" id="tickers" placeholder="NVDA, TEVA.TA" value="${esc(F.tickers)}"></div>` : ""}
          <div class="field"><label>--urls<small>pages to read</small></label><input class="inp" id="urls" placeholder="https://..." value="${esc(F.urls)}"></div>
        </div>
        <div class="box"><span class="t"><b>run</b></span>${runOptions(F, "free", F.domain)}</div>
      </div>
      <div>
        <div class="box"><span class="t"><b>seats &amp; roles</b> · ${esc(DOMAINS[F.domain])}</span>${rosterRows(F.domain, roles, F.mode)}</div>
        <div class="box flat"><span class="t">tip</span><div class="dim2" style="font-family:var(--sans)">Templates give the council sharper roles and verdict sections for common jobs: <a href="#/t/idea">idea</a>, <a href="#/t/position">position</a>, <a href="#/t/personal">finances</a>, <a href="#/t/viral">viral claim</a>, <a href="#/t/aijob">AI and my job</a>.</div></div>
      </div>
    </div>`;
  const q = $("q");
  q.addEventListener("input", () => { F.question = q.value; saveForm(); });
  for (const id of ["tickers", "urls"]) { const el = $(id); if (el) el.addEventListener("input", () => { F[id] = el.value; saveForm(); }); }
}

async function runScope(scope) {
  try {
    let job;
    if (scope.startsWith("tpl:")) {
      const key = scope.slice(4), [, I, O] = tplState(key);
      job = await startJob({ mode: O.mode, template: key, inputs: I, rounds: O.rounds, workers: O.workers, cross_exam: O.cross_exam, review: O.review, research: O.research, depth: depthOf(O) });
    } else {
      if (!F.question.trim()) { toast("the question is empty", true); $("q")?.focus(); return; }
      const p = { mode: F.mode, question: F.question.trim(), domain: F.domain, research: F.research, urls: F.urls, rounds: F.rounds, cross_exam: F.cross_exam, workers: F.workers, review: F.review, depth: depthOf(F) };
      if (F.domain === "stock" || F.domain === "longterm") p.tickers = F.tickers;
      job = await startJob(p);
    }
    location.hash = `#/live/${job.id}`;
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ live run
function stepsFor(job) {
  const p = job.params, m = job.model, k = job.kind, steps = [];
  const deb = (pre, st) => {
    steps.push([`${pre}round:1`, "round 1"]);
    if (st?.roster?.cross_exam ?? p.cross_exam !== false) steps.push([`${pre}cross_exam`, "x-exam"]);
    if (st?.roster ? st.roster.followup : (k === "deep" || p.depth === "deep") && p.research !== false && +(p.rounds || 2) > 1) steps.push([`${pre}research2`, "gap search"]);
    for (let r = 2; r <= +(p.rounds || 2); r++) steps.push([`${pre}round:${r}`, `round ${r}`]);
    steps.push([`${pre}chair`, "chair"]);
  };
  const sw = (pre) => {
    steps.push([`${pre}plan`, "plan"]);
    if (p.research !== false) steps.push([`${pre}research`, "research"]);
    steps.push([`${pre}workers`, "workers"]);
    if (p.review) steps.push([`${pre}review`, "red team"]);
    steps.push([`${pre}chair`, "chair"]);
  };
  if (k !== "swarm" || p.tickers || p.urls) steps.push(["evidence", "evidence"]);
  if (k === "debate") deb("", m.stages.main);
  if (k === "swarm") sw("");
  if (k === "deep") { sw("swarm/"); deb("debate/", m.stages.debate); }
  let cur = m.evidenceState === "running" ? "evidence" : null;
  for (const key of m.stageOrder) { const s = m.stages[key]; if (s.cursor && s.cursor !== "done") cur = (key === "main" ? "" : key + "/") + s.cursor; }
  const idx = steps.findIndex((s) => s[0] === cur);
  return steps.map(([key, label], i) => ({ label: (key.startsWith("debate/") && label === "round 1" ? "debate · " : key.startsWith("swarm/") && label === "plan" ? "swarm · " : "") + label,
    state: job.status === "done" ? "done" : idx < 0 ? (m.evidenceState === "done" && key === "evidence" ? "done" : "") : i < idx ? "done" : i === idx ? "now" : "" }));
}
function seatsTable(s) {
  if (!s?.roster) return "";
  const chairId = s.roster.chair;
  const rows = s.order.map((id) => {
    const x = s.seats[id], c = x.conf.filter((v) => v != null).pop();
    const g = x.state === "thinking" ? '<span class="spin"></span>' : x.state === "ok" ? '<span class="green">✓</span>' : x.state === "fail" ? '<span class="red">✗</span>' : '<span class="dim">○</span>';
    const role = s.mode === "swarm" ? `${x.done}/${x.tasks} sub questions` : x.role;
    return `<div class="r ${x.state === "thinking" ? "think" : ""}">${g}<span class="nm">${sq(x)}<span class="ell">${esc(x.label)}</span></span><span class="ell dim2">${esc(role || "")}</span>${s.mode === "swarm" ? "<span></span>" : bar(c)}<span class="dim">${x.last ? x.last.seconds + "s" : x.state === "thinking" ? "…" : ""}</span></div>`;
  });
  if (chairId) rows.push(`<div class="r chair ${s.chairOn ? "think" : ""}"><span class="amber">♛</span><span class="nm">${sq(chairId)}<span class="ell">${esc(seatLabel(chairId))}</span></span><span class="dim2">chair</span><span class="${s.chairOn ? "amber" : "dim"}">${s.chairOn ? '<span class="spin"></span> writing verdict' : s.cursor === "done" ? "✓ ruled" : "waits for the council"}</span><span></span></div>`);
  const skipped = (s.roster.skipped || []).map((x) => `<span class="tag red" title="${esc(x.reason)}">✗ ${esc(seatLabel(x.seat))}</span>`).join(" ");
  return `<div class="seats"><div class="r h"><span></span><span>seat</span><span>${s.mode === "swarm" ? "progress" : "role"}</span><span>${s.mode === "swarm" ? "" : "confidence"}</span><span>time</span></div>${rows.join("")}</div>${skipped ? `<div class="row" style="margin-top:8px"><span class="dim">skipped</span>${skipped}</div>` : ""}`;
}
function turnHtml(t, extraRole) {
  const id = `t:${t.seat}:${t.round}:${t.phase}:${(t.topic || "").slice(0, 24)}`;
  const open = S.ui.open.has(id), long = (t.text || "").length > 1100;
  return `<div class="turn ${t.ok ? "" : "fail"}" style="--c:${colorOf(t)}"><div class="th"><span class="nm">${esc(t.label)}</span><span>${esc(extraRole || ROLE_SHORT(t.role))}</span><span class="dim">${t.seconds}s</span>${t.confidence != null ? `<span>conf <span class="amber">${t.confidence}/10</span></span>` : ""}</div>
    <div class="body ${long && !open ? "clip" : ""} ${open ? "open" : ""}">${t.ok ? `<div class="prose" dir="auto">${md(t.text)}</div>` : `<span class="red">${esc(t.text)}</span>`}</div>
    ${long ? `<button class="more" data-act="expand" data-id="${esc(id)}">${open ? "[−] collapse" : "[+] expand"}</button>` : ""}</div>`;
}
function transcriptView(s, live) {
  const rs = Object.keys(s.rounds).map(Number).sort((a, b) => a - b);
  if (!rs.length) return `<div class="empty"><span class="spin"></span> waiting for round 1…</div>`;
  return rs.map((r) => {
    const turns = s.rounds[r], got = new Set(turns.map((t) => t.seat));
    const wait = live && s.cursor === `round:${r}` ? s.order.filter((id) => !got.has(id)).map((id) => `<div class="turn wait" style="--c:${colorOf(s.seats[id])}"><div class="th"><span class="nm">${esc(s.seats[id].label)}</span><span>${esc(s.seats[id].role || "")}</span></div><div class="body"><span class="spin"></span> thinking…</div></div>`).join("") : "";
    return `<div class="rule">round ${r} · ${r === 1 ? "independent answers" : "revision after reading everyone"}<span class="n">${turns.length}/${s.order.length}</span></div>${turns.map((t) => turnHtml(t)).join("")}${wait}`;
  }).join("");
}
function crossView(s) {
  const qs = s.cross.filter((t) => t.phase === "question");
  if (!qs.length) return `<div class="empty">${s.roster?.cross_exam === false ? "cross examination is off for this run" : "cross examination starts after round 1"}</div>`;
  const reps = s.cross.filter((t) => t.phase === "reply");
  return qs.map((q) => {
    const rep = reps.find((r) => r.label === q.topic && r.topic === q.label);
    const target = Object.values(s.seats).find((x) => x.label === q.topic);
    const tc = target ? colorOf(target) : "var(--dim)";
    const qt = q.text.replace(/^\s*QUESTION TO [^:\n]+:\s*/i, "");
    return `<div class="xq"><div class="ln"><b style="--c:${colorOf(q)}">${esc(q.label)}</b> <span class="dim">──▶</span> <b style="--c:${tc}">${esc(q.topic)}</b></div>
      <div class="q" style="--c:${colorOf(q)}"><span class="prose" dir="auto">${q.ok ? md(qt) : esc(q.text)}</span></div>
      ${rep ? `<div class="a" style="--c:${tc}"><span class="prose" dir="auto">${rep.ok ? md(rep.text) : esc(rep.text)}</span></div>` : q.ok ? `<div class="a dim" style="--c:${tc}"><span class="spin"></span> ${esc(q.topic)} is answering…</div>` : ""}</div>`;
  }).join("");
}
function confView(s) {
  const seats = s.order.map((id) => s.seats[id]).filter((x) => x.conf.some((v) => v != null));
  if (!seats.length) return `<div class="empty">no confidence votes yet. every seat ends its answer with CONFIDENCE: n/10.</div>`;
  const R = Math.max(...seats.map((x) => x.conf.length));
  const final = seats.map((x) => x.conf.filter((v) => v != null).pop());
  const sorted = [...final].sort((a, b) => a - b);
  const median = sorted.length % 2 ? sorted[(sorted.length - 1) / 2] : (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2;
  const mean = final.reduce((a, b) => a + b, 0) / final.length, spread = Math.max(...final) - Math.min(...final);
  return `<div class="conf" style="--n:${R}"><div class="r h"><span>seat</span>${Array.from({ length: R }, (_, i) => `<span>round ${i + 1}</span>`).join("")}<span>Δ</span></div>
    ${seats.map((x) => { const v = x.conf.filter((c) => c != null), d = v.length > 1 ? v[v.length - 1] - v[0] : 0; return `<div class="r"><span class="nm row" style="gap:8px">${sq(x)}<span class="ell">${esc(x.label)}</span></span>${Array.from({ length: R }, (_, i) => bar(x.conf[i])).join("")}<span class="${d > 0 ? "green" : d < 0 ? "red" : "dim"}">${d > 0 ? "+" : ""}${d}</span></div>`; }).join("")}
    <div class="sum"><span class="tag">median ${median}</span><span class="tag">mean ${mean.toFixed(1)}</span><span class="tag ${spread >= 4 ? "red" : "green"}">spread ${spread}${spread >= 4 ? " · the council is split" : ""}</span></div></div>`;
}
function evidenceView(ev, state) {
  if (!ev) return `<div class="empty">${state === "running" ? '<span class="spin"></span> gathering evidence…' : "no shared evidence pack in this run"}</div>`;
  const f = S.ui.evFilter.trim().toLowerCase();
  const blocks = ev.blocks.filter((b) => !f || (b.title + " " + b.body).toLowerCase().includes(f));
  return `<div class="row" style="margin:6px 0 10px"><span class="amber">grep ›</span><input class="inp" id="evf" style="max-width:320px" value="${esc(S.ui.evFilter)}" placeholder="filter sources"><span class="dim">${ev.blocks.length} sources · ${(ev.chars / 1000).toFixed(1)}K chars</span></div>
    ${ev.notes ? `<div class="box bad"><span class="t">scraper notes · things that failed</span><pre class="code dim2">${esc(ev.notes)}</pre></div>` : ""}
    <div class="ev">${blocks.map((b) => `<details id="ev-${esc(b.id)}" data-tog="ev-${esc(b.id)}" ${S.ui.open.has("ev-" + b.id) ? "open" : ""}><summary><span class="id">[${esc(b.id)}]</span><span class="ell hi">${b.followup ? '<span class="tag amber" style="margin-right:6px">gap search</span>' : ""}${esc(b.title)}</span><span class="sz">${(b.body.length / 1000).toFixed(1)}K</span></summary><pre>${esc(b.body)}</pre></details>`).join("")}</div>`;
}
function logView(m) {
  if (!m.logs.length) return `<div class="empty">log is empty</div>`;
  const cls = (msg) => (/fail|error/i.test(msg) ? "fail" : /started|cross examination|chair|planner|deep mode|gathering|phase/i.test(msg) ? "phase" : / ok /.test(msg) ? "ok" : "");
  return `<div class="log">${m.logs.map((l) => `<div><span class="t">${fmtTime(l.t)}</span><span class="${cls(l.msg)}">${esc(l.msg)}</span></div>`).join("")}</div>`;
}
function boardView(s, live) {
  if (!s?.plan?.length) return `<div class="empty">${live ? '<span class="spin"></span> the chair is splitting the question…' : "no sub questions"}</div>`;
  return `<div class="board">${s.plan.map((p, i) => {
    const rep = s.reports[p.topic], rev = s.reviews[p.topic];
    const st = rep ? (rep.ok ? '<span class="green">✓ done</span>' : '<span class="red">✗ failed</span>') : s.cursor === "workers" ? '<span class="spin"></span> working' : '<span class="dim">queued</span>';
    return `<div class="box ${!rep && s.cursor === "workers" ? "focus" : ""}"><span class="t"><b>${String(i + 1).padStart(2, "0")}</b> · ${esc(p.label)}</span><span class="tr">${st}</span>
      <div class="hi" dir="auto" style="font-family:var(--sans);font-weight:600;margin-bottom:6px">${esc(p.topic)}</div>
      ${rep ? `<div class="prose" dir="auto">${rep.ok ? md(rep.text) : esc(rep.text)}</div>` : ""}
      ${rev ? `<div class="rev"><b>red team · ${esc(rev.label)}</b><div class="prose" dir="auto" style="font-size:12.5px">${md(rev.text)}</div></div>` : ""}</div>`;
  }).join("")}</div>`;
}
const numsBox = (list) => (list?.length ? `<div class="box bad"><span class="t">!! numbers not found in the evidence pack</span><div class="dim2" style="font-family:var(--sans)">The seats used these, but no source in the pack contains them. Treat them as unverified.</div><div class="nums">${list.map((u) => `<span class="tag red">${esc(u)}</span>`).join("")}</div></div>` : "");
function verdictBox(title, text, chair, saved) {
  return `<div class="box focus verdict"><span class="t"><b>${esc(title)}</b>${chair ? ` · chair ${esc(seatLabel(chair))}` : ""}</span><span class="tr"><button class="btn sm" data-act="copy" data-text="${esc(text)}">copy</button></span>
    <div class="prose" dir="auto">${md(text, { sections: true })}</div>
    ${saved ? `<div class="row" style="margin-top:12px;font-size:12px"><span class="dim">saved →</span><a href="#/runs/${encodeURIComponent(saved)}">runs/${esc(saved)}</a></div>` : ""}</div>`;
}
function verdictView(job) {
  const m = job.model, res = m.result;
  if (job.status === "error") return `<div class="box bad"><span class="t">run failed</span><pre class="code red">${esc(m.error)}</pre></div>`;
  if (job.status === "cancelled") return `<div class="box warn"><span class="t">cancelled</span>whatever arrived is in the other tabs.</div>`;
  if (!res) {
    const sw = m.stages.swarm;
    const turns = Object.values(m.stages).reduce((a, s) => a + Object.values(s.rounds).reduce((x, r) => x + r.length, 0) + Object.keys(s.reports).length, 0);
    return `${sw?.synthesis ? verdictBox("swarm synthesis · phase 1", sw.synthesis, sw.roster?.chair) : ""}
      <div class="box"><span class="t">verdict</span><span class="spin"></span> the chair has not ruled yet · <span class="hi">${turns}</span> answers in so far. follow the transcript meanwhile.</div>`;
  }
  if (res.mode === "research") return `<div class="box"><span class="t">evidence ready</span>${res.evidence.blocks.length} sources. see the evidence tab.</div>`;
  if (res.mode === "deep") return verdictBox("final verdict", res.debate.synthesis, m.stages.debate?.roster?.chair, res.saved) + numsBox(res.debate.unverified)
    + `<details class="box"><summary class="t" style="cursor:pointer">swarm synthesis · phase 1</summary><div class="prose" dir="auto" style="margin-top:6px">${md(res.swarm.synthesis, { sections: true })}</div></details>`;
  return verdictBox("verdict", res.synthesis || "the chair returned no synthesis.", m.stages.main?.roster?.chair, res.saved) + numsBox(res.unverified);
}
function viewLive(id) {
  const job = S.jobs.get(id);
  if (!job || !job.loaded) {
    $("view").innerHTML = `<div class="empty"><span class="spin"></span> attaching to run ${esc(id)}…</div>`;
    openJob(id).then(() => render()).catch((e) => { $("view").innerHTML = `<div class="box bad"><span class="t">run not found</span>${esc(e.message)}. live runs exist only while the UI server runs; finished runs are in <a href="#/runs">history</a>.</div>`; });
    return;
  }
  if (job.kind === "doctor") { location.hash = "#/doctor"; return; }
  const m = job.model, p = job.params, live = job.status === "running";
  const main = m.stages.main, deb = job.kind === "deep" ? m.stages.debate : main, swm = job.kind === "deep" ? m.stages.swarm : main;
  const tabs = [];
  if (job.kind === "research") tabs.push(["e", "evidence", m.evidence?.blocks.length], ["l", "log", m.logs.length]);
  else {
    tabs.push(["v", "verdict"]);
    if (job.kind !== "swarm") tabs.push(["t", "transcript", deb ? Object.values(deb.rounds).reduce((a, r) => a + r.length, 0) : 0], ["q", "cross-exam", deb ? deb.cross.filter((t) => t.phase === "question").length : 0], ["c", "confidence"]);
    if (job.kind !== "debate") tabs.push(["b", "board", swm?.plan.length]);
    tabs.push(["e", "evidence", m.evidence?.blocks.length], ["l", "log", m.logs.length]);
  }
  let tab = S.ui.tabs[id] || (job.kind === "research" ? "evidence" : live ? (job.kind === "debate" ? "transcript" : job.kind === "deep" && m.stage === "debate" ? "transcript" : "board") : "verdict");
  if (!tabs.some((t) => t[1] === tab)) tab = tabs[0][1];
  const body = {
    verdict: () => verdictView(job), transcript: () => (deb ? transcriptView(deb, live) : `<div class="empty">the debate starts after the swarm</div>`),
    "cross-exam": () => (deb ? crossView(deb) : ""), confidence: () => (deb ? confView(deb) : ""), board: () => boardView(swm, live),
    evidence: () => evidenceView(m.evidence, m.evidenceState), log: () => logView(m),
  }[tab]();
  const tableStage = job.kind === "deep" ? (m.stages.debate || m.stages.swarm) : main;
  const stLabel = live ? `<span class="st-run"><span class="spin"></span> RUNNING</span>` : job.status === "done" ? `<span class="st-done">✓ DONE</span>` : `<span class="st-bad">✗ ${esc(job.status.toUpperCase())}</span>`;
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">run ${esc(job.id.slice(0, 6))}</span><span class="hi">${esc(job.kind)}</span>
      ${p.template ? `<span class="tag cyan">template ${esc(p.template)}</span>` : `<span class="tag">${esc(DOMAINS[p.domain] || p.domain || "")}</span>`}
      ${p.tickers ? `<span class="tag">${esc(Array.isArray(p.tickers) ? p.tickers.join(",") : p.tickers)}</span>` : ""}
      <span class="dim" ${live ? `data-since="${job.created}"` : ""}>${fmtTime(live ? Date.now() / 1000 - job.created : (job.events.at(-1)?.t || 0))}</span>${stLabel}<span class="sp"></span>
      ${live ? `<button class="btn danger" data-act="stop" data-id="${job.id}">■ stop <span class="kb">^C</span></button>` : `<button class="btn" data-act="rerun" data-id="${job.id}">↻ run again</button>`}</div>
    <div class="question" dir="auto">${esc(p.title || p.question || "")}</div>
    ${job.kind !== "research" ? `<div class="pipe">${stepsFor(job).map((s) => `<span class="${s.state}">${s.state === "done" ? "✓" : s.state === "now" ? "●" : "○"} ${esc(s.label)}</span>`).join("<i>──</i>")}</div>` : ""}
    ${tableStage?.roster ? `<div class="box"><span class="t"><b>council</b>${job.kind === "deep" ? ` · ${m.stage === "debate" ? "phase 2 debate" : "phase 1 swarm"}` : ""}</span>${seatsTable(tableStage)}</div>` : ""}
    <div class="tabs">${tabs.map(([k, name, n]) => `<button class="${tab === name ? "on" : ""}" data-act="tab" data-id="${job.id}" data-v="${name}"><span class="k">[${k}]</span> ${name}${n ? `<span class="n">${n}</span>` : ""}</button>`).join("")}</div>
    <div class="tabbody">${body}</div>`;
  const evf = $("evf");
  if (evf) evf.addEventListener("input", () => { S.ui.evFilter = evf.value; const pos = evf.selectionStart; render(); const n = $("evf"); n.focus(); n.setSelectionRange(pos, pos); });
}

// ------------------------------------------------------------------ history
async function viewRuns() {
  if (!S.runs) { $("view").innerHTML = `<div class="empty"><span class="spin"></span> ls runs/…</div>`; try { S.runs = await api("/api/runs"); } catch (e) { S.runs = []; toast(e.message, true); } renderTree(); }
  const f = S.ui.runsFilter.trim().toLowerCase();
  const rows = S.runs.filter((r) => (S.ui.runsMode === "all" || r.mode === S.ui.runsMode) && (!f || `${r.question} ${r.domain} ${r.name}`.toLowerCase().includes(f)));
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">history</span><span class="dim">every run is saved in runs/ with its evidence pack</span></div>
    <div class="box"><span class="t"><b>$ ls runs/</b></span><span class="tr">${rows.length}/${S.runs.length}</span>
      <div class="row" style="margin-bottom:10px"><span class="amber">grep ›</span><input class="inp" id="rf" style="max-width:300px" value="${esc(S.ui.runsFilter)}" placeholder="filter">
        ${chipsHtml("runsmode", [["all", "all"], ["debate", "debate"], ["swarm", "swarm"], ["deep", "deep"]], S.ui.runsMode)}<span class="sp"></span><button class="btn sm" data-act="reloadruns">↻ refresh</button></div>
      ${rows.length ? `<table class="ls"><thead><tr><th>date</th><th>mode</th><th class="hide-m">brief</th><th>question</th><th class="hide-m">size</th></tr></thead><tbody>
        ${rows.map((r) => `<tr class="click" data-act="go" data-href="#/runs/${encodeURIComponent(r.name)}"><td class="dim nowrap">${esc(r.date || "")}</td><td class="amber">${esc(r.mode || "")}</td><td class="cyan hide-m nowrap">${esc(S.tpl[r.domain] ? "tpl " + r.domain : r.domain || "")}</td><td class="q"><div class="ell hi" dir="auto">${esc(r.question || r.name)}</div></td><td class="dim hide-m">${esc(r.kb)}K</td></tr>`).join("")}</tbody></table>`
        : `<div class="empty">${S.runs.length ? "no match" : "no runs yet"}</div>`}</div>`;
  const rf = $("rf");
  rf.addEventListener("input", () => { S.ui.runsFilter = rf.value; const pos = rf.selectionStart; viewRuns(); const n = $("rf"); n.focus(); n.setSelectionRange(pos, pos); });
}
const slug = (s) => "s-" + s.toLowerCase().replace(/[^\w]+/g, "-").slice(0, 40);
async function viewRun(name) {
  $("view").innerHTML = `<div class="empty"><span class="spin"></span> cat ${esc(name)}…</div>`;
  let d;
  try { d = await api(`/api/runs/${encodeURIComponent(name)}`); } catch (e) { $("view").innerHTML = `<div class="box bad"><span class="t">not found</span>${esc(e.message)}</div>`; return; }
  const parts = d.text.split(/^## /m), intro = parts.shift(), big = /^(evidence pack|worker evidence|worker reports \(full\))/i;
  const secs = parts.map((p) => { const nl = p.indexOf("\n"); return { title: p.slice(0, nl < 0 ? undefined : nl).trim(), body: nl < 0 ? "" : p.slice(nl + 1) }; });
  const h = d.header || {};
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">${esc(h.mode || "run")}</span>${S.tpl[h.domain] ? `<span class="tag cyan">template ${esc(h.domain)}</span>` : `<span class="tag">${esc(h.domain || "")}</span>`}<span class="dim">${esc(h.date || "")}</span><span class="sp"></span>
      <a class="btn sm" href="#/runs">← history</a>${h.question && !S.tpl[h.domain] ? `<button class="btn sm" data-act="reask" data-q="${esc(h.question)}" data-m="${esc(h.mode || "debate")}" data-d="${esc(h.domain || "general")}">↻ ask again</button>` : ""}</div>
    <div class="question" dir="auto">${esc(h.question || name)}</div>
    <div class="viewer" style="margin-top:14px"><nav class="toc">${secs.map((s) => `<a href="javascript:void 0" data-act="scroll" data-v="${slug(s.title)}">${esc(s.title)}</a>`).join("")}</nav>
      <div>${intro.trim() ? `<div class="box"><span class="t">header</span><pre class="code dim2">${esc(intro.replace(/^# .*\n/, "").trim())}</pre></div>` : ""}
      ${secs.map((s) => big.test(s.title)
        ? `<details class="box" id="${slug(s.title)}"><summary class="t" style="cursor:pointer">${esc(s.title)} · ${(s.body.length / 1000).toFixed(1)}K</summary><pre class="code dim2" style="margin-top:6px">${esc(s.body)}</pre></details>`
        : `<div class="box ${/chair synthesis/i.test(s.title) ? "focus" : ""}" id="${slug(s.title)}"><span class="t"><b>${esc(s.title)}</b></span><div class="prose" dir="auto">${md(s.body, { shift: 1, sections: /synthesis/i.test(s.title) })}</div></div>`).join("")}</div></div>`;
}

// ------------------------------------------------------------------ roster and keys
const PACK = ["claude_cli:sonnet", "claude_cli:opus", "openrouter:openai/gpt-5.5", "openrouter:openai/gpt-5-mini", "openrouter:moonshotai/kimi-k2.6", "openrouter:moonshotai/kimi-k2-thinking",
  "openrouter:z-ai/glm-5.1", "openrouter:z-ai/glm-5.3", "openrouter:z-ai/glm-4.7-flash", "openrouter:deepseek/deepseek-v4-pro", "openrouter:deepseek/deepseek-v4-flash", "openrouter:deepseek/deepseek-r1",
  "openrouter:nvidia/nemotron-3-super-120b-a12b", "openrouter:nvidia/nemotron-3-super-120b-a12b:free", "openrouter:nvidia/nemotron-3-ultra-550b-a55b", "openrouter:google/gemini-2.5-pro",
  "openrouter:qwen/qwen3-235b-a22b", "perplexity:sonar-pro", "gemini:gemini-2.5-pro", "ollama:llama3.1"];
const parseList = (v) => (v || "").split(/[,\n]/).map((x) => x.trim()).filter((x) => x.includes(":"));
const providerReady = (p) => { const r = S.status?.providers?.find((x) => x.provider === p); return r ? r.ready : p === "mock"; };
function seatEditor(key) {
  const items = parseList(S.draft[key]);
  return `<div class="seatchips">${items.map((id, i) => `<span class="sc ${providerReady(seatFromId(id).provider) ? "" : "off"}" title="${providerReady(seatFromId(id).provider) ? "ready" : "no key for this provider"}">${sq(id)}${esc(id)}
      ${i > 0 ? `<button data-act="mv" data-k="${key}" data-i="${i}" data-d="-1" title="move left">‹</button>` : ""}${i < items.length - 1 ? `<button data-act="mv" data-k="${key}" data-i="${i}" data-d="1" title="move right">›</button>` : ""}<button class="x" data-act="rm" data-k="${key}" data-i="${i}" title="remove">×</button></span>`).join("")
      || `<span class="dim">${key === "COUNCIL_SEATS" ? "empty: add seats" : "empty: uses the main council"}</span>`}</div>
    <div class="adder"><select class="sel" id="prov-${key}">${(S.status?.providers || []).map((p) => `<option value="${esc(p.provider)}">${esc(p.provider)}${p.ready ? "" : " (no key)"}</option>`).join("")}</select>
      <input class="inp" id="model-${key}" list="dl-${key}" placeholder="model id or provider:model"><datalist id="dl-${key}">${(S.ui.models[key] || PACK).map((x) => `<option value="${esc(x)}">`).join("")}</datalist>
      <button class="btn sm" data-act="loadmodels" data-k="${key}">list models</button><button class="btn sm" data-act="add" data-k="${key}">+ add</button></div>`;
}
async function viewRoster() {
  if (!S.settings) { $("view").innerHTML = `<div class="empty"><span class="spin"></span> reading config…</div>`; try { S.settings = await api("/api/settings"); } catch (e) { toast(e.message, true); return; } }
  if (!S.draft) S.draft = { ...S.settings.settings };
  const D = S.draft, R = S.status?.rosters || {};
  const dirty = Object.keys(D).some((k) => (D[k] || "") !== (S.settings.settings[k] || ""));
  const dom = (d) => { const k = `COUNCIL_SEATS_${d.toUpperCase()}`, ck = `COUNCIL_CHAIR_${d.toUpperCase()}`;
    return `<div class="box"><span class="t"><b>${esc(DOMAINS[d])}</b> · ${k}</span><span class="tr">${D[k] ? `<button class="btn sm" data-act="clearlist" data-k="${k}">use main</button>` : `<button class="btn sm" data-act="copyshared" data-k="${k}">own roster</button>`}</span>
      <div class="dim2" style="font-size:12px;margin-bottom:6px">roles in order: ${esc((R[d]?.roles || []).join(" · "))}</div>${D[k] ? seatEditor(k) : `<div class="dim">uses the main council</div>`}
      <div class="field"><label>${ck.toLowerCase().replace("council_", "")}</label><input class="inp" data-set="${ck}" list="dl-chair" value="${esc(D[ck] || "")}" placeholder="${esc(D.COUNCIL_CHAIR || "main chair")}"></div></div>`; };
  const secrets = Object.keys(S.settings.secrets);
  const keyRow = (k) => { const set = S.settings.secrets[k]; return `<div class="k"><span class="ell ${set ? "hi" : "dim2"}">${esc(k)}</span><span class="tag ${set ? "green" : ""}">${set ? "set" : "unset"}</span><input class="inp" type="password" autocomplete="off" id="sec-${k}" placeholder="${set ? "replace" : "paste"}"><button class="btn sm" data-act="savekey" data-k="${k}">save</button></div>`; };
  $("view").innerHTML = `
    <datalist id="dl-chair">${PACK.map((x) => `<option value="${esc(x)}">`).join("")}</datalist>
    <div class="runhead"><span class="tag amber">config</span><span class="dim">writes to .env on this machine · keys are write only, the page never reads them back</span></div>
    ${!S.settings.env_file ? `<div class="box warn"><span class="t">no .env yet</span>the first save creates it. what you see now is the built in default roster.</div>` : ""}
    <div class="box focus"><span class="t"><b>main council</b> · COUNCIL_SEATS</span>
      <div class="dim2" style="font-size:12px;margin-bottom:6px;font-family:var(--sans)">Order decides each seat's role. One OpenRouter key opens OpenAI, Kimi, GLM, DeepSeek and Nemotron. claude_cli runs on your Claude subscription.</div>
      ${seatEditor("COUNCIL_SEATS")}<div class="field"><label>chair</label><input class="inp" data-set="COUNCIL_CHAIR" list="dl-chair" value="${esc(D.COUNCIL_CHAIR || "")}" placeholder="first working seat"></div></div>
    <div class="cols c2">${Object.keys(DOMAINS).map(dom).join("")}</div>
    <div class="cols c2">
      <div class="box"><span class="t"><b>swarm workers</b> · COUNCIL_SWARM_SEATS</span>${seatEditor("COUNCIL_SWARM_SEATS")}</div>
      <div class="box"><span class="t"><b>red team</b> · COUNCIL_REVIEW_SEATS</span>${seatEditor("COUNCIL_REVIEW_SEATS")}</div></div>
    <div class="box"><span class="t"><b>behavior</b></span><div class="cols c2"><div style="display:grid;gap:8px;align-content:start">
      ${[["COUNCIL_CROSS_EXAM", "cross examination by default", "also for calls from Claude Code", /^(1|true|yes|on)$/i.test(D.COUNCIL_CROSS_EXAM || "")],
         ["COUNCIL_CLAIM_CHECK", "claim check", "flag numbers no source contains", !/^(0|false|no|off)$/i.test(D.COUNCIL_CLAIM_CHECK || "")],
         ["COUNCIL_NEWS", "google news headlines", "stock, long term, product, templates", !/^(0|false|no|off)$/i.test(D.COUNCIL_NEWS || "")]]
        .map(([k, l, s, on]) => `<label class="tog"><input type="checkbox" data-setb="${k}" ${on ? "checked" : ""}><span class="b"></span><span>${l} <small>${s}</small></span></label>`).join("")}</div>
      <div><div class="field"><label>language<small>seats write in</small></label><select class="sel" data-set="COUNCIL_LANGUAGE">${["English", "Hebrew"].map((x) => `<option ${(D.COUNCIL_LANGUAGE || "English") === x ? "selected" : ""}>${x}</option>`).join("")}</select></div>
        <div class="field"><label>edgar agent<small>name and email</small></label><input class="inp" data-set="EDGAR_USER_AGENT" value="${esc(D.EDGAR_USER_AGENT || "")}" placeholder="Your Name you@email.com"></div>
        <div class="field"><label>search chain</label><input class="inp" data-set="COUNCIL_SEARCH_PROVIDERS" value="${esc(D.COUNCIL_SEARCH_PROVIDERS || "")}" placeholder="tavily,exa,composio,ddg"></div></div></div></div>
    <div class="box"><span class="t"><b>model keys</b></span><div class="envkeys">${secrets.filter((k) => !/TAVILY|EXA|FIRECRAWL|APIFY|COMPOSIO/.test(k)).map(keyRow).join("")}</div></div>
    <div class="box"><span class="t"><b>scraper keys</b> · all optional</span><div class="envkeys">${secrets.filter((k) => /TAVILY|EXA|FIRECRAWL|APIFY|COMPOSIO/.test(k)).map(keyRow).join("")}</div></div>
    ${dirty ? `<div class="savebar"><span class="amber">● unsaved changes</span><span class="sp"></span><button class="btn" data-act="discard">discard</button><button class="btn go" data-act="saveroster">write .env</button></div>` : ""}`;
}

// ------------------------------------------------------------------ doctor and help
function viewDoctor() {
  const job = S.ui.doctorJob ? S.jobs.get(S.ui.doctorJob) : null;
  const rows = job ? job.model.result?.seats || job.model.doctor : [];
  const res = job?.model.result, live = job?.status === "running";
  const max = Math.max(1, ...rows.filter((r) => r.status === "ok").map((r) => r.seconds));
  const g = (s) => (s === "ok" ? '<span class="green">✓</span>' : s === "FAIL" ? '<span class="red">✗</span>' : '<span class="dim">–</span>');
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">doctor</span><span class="dim">a tiny real prompt to every configured seat. finds wrong keys, renamed models and empty credit before a long run</span></div>
    <div class="box focus"><span class="t"><b>$ council doctor${S.ui.doctorScrapers ? " --scrapers" : ""}</b></span>
      <div class="row"><label class="tog"><input type="checkbox" id="dscr" ${S.ui.doctorScrapers ? "checked" : ""}><span class="b"></span><span>--scrapers <small>also test search, news and SEC</small></span></label><span class="sp"></span>
        <span class="dim">each ping is a real call · claude_cli counts against the subscription</span><button class="btn go" data-act="doctor" ${live ? "disabled" : ""}>${live ? '<span class="spin"></span> checking' : "▶ run check"}</button></div>
      ${rows.length ? `<div class="seats dr" style="margin-top:12px"><div class="r h"><span></span><span>seat</span><span>latency</span><span>detail</span></div>
        ${rows.map((r) => `<div class="r">${g(r.status)}<span class="nm">${sq(r.seat)}<span class="ell">${esc(r.seat)}</span></span><span class="lat">${r.status === "ok" ? `<span class="bar">${"█".repeat(Math.max(1, Math.round((r.seconds / max) * 10)))}<i>${"░".repeat(10 - Math.max(1, Math.round((r.seconds / max) * 10)))}</i><b>${r.seconds.toFixed(1)}s</b></span>` : ""}</span><span class="ell ${r.status === "FAIL" ? "red" : "dim2"}" title="${esc(r.note)}">${esc(r.note)}</span></div>`).join("")}</div>`
        : live ? `<div class="empty"><span class="spin"></span> pinging seats…</div>` : `<div class="empty">no check yet</div>`}</div>
    ${res?.hints?.length ? `<div class="box warn"><span class="t">hints</span>${res.hints.map((h) => `<div>› ${esc(h)}</div>`).join("")}</div>` : ""}
    ${res?.scrapers?.length ? `<div class="box"><span class="t"><b>scrapers</b></span>${res.scrapers.map((x) => `<div class="row" style="flex-wrap:nowrap">${g(x.status)}<span class="hi" style="min-width:130px">${esc(x.name)}</span><span class="ell ${x.status === "FAIL" ? "red" : "dim2"}">${esc(x.note)}</span></div>`).join("")}</div>` : ""}
    <div class="box"><span class="t"><b>system</b></span><div class="boot seen">${bootLines().map(([k, l]) => `<div><span class="${k}">${{ ok: "[  OK  ]", warn: "[ WARN ]", fail: "[ FAIL ]" }[k]}</span> ${esc(l)}</div>`).join("")}</div></div>`;
  $("dscr").addEventListener("change", (e) => { S.ui.doctorScrapers = e.target.checked; viewDoctor(); });
}
const COMMANDS = [
  ["help", "", "commands, hotkeys and agents", () => go("#/help")],
  ["home", "", "the start screen", () => go("#/")],
  ["debate", "<question>", "debate with cross examination (flags: --domain stock --tickers NVDA --depth deep)", (a) => free("debate", a)],
  ["swarm", "<question>", "many workers in parallel, red team review", (a) => free("swarm", a)],
  ["deep", "<question>", "swarm, then a full debate on the findings", (a) => free("deep", a)],
  ["research", "<question>", "evidence pack only, no models", (a) => free("research", a)],
  ["stock", "<TICKER> [question]", "debate in the stock domain", (a) => { const [t, ...q] = a.split(/\s+/); free("debate", `${q.join(" ") || "Business quality, valuation and main risks"} --domain stock --tickers ${t || ""}`); }],
  ["idea", "[description]", "template 1: evaluate a new mobile, web, Web3 or AI idea", (a) => tplCmd("idea", "idea", a, false)],
  ["position", "<TICKER>", "template 2: review a stock position you hold", (a) => tplCmd("position", "ticker", a, false)],
  ["finance", "", "template 3: your own financial situation", () => go("#/t/personal")],
  ["viral", "<claim>", "template 4: fact check a viral claim (runs right away)", (a) => tplCmd("viral", "claim", a, true)],
  ["aijob", "<job title>", "template 5: will AI replace my job (runs right away)", (a) => tplCmd("aijob", "job", a, true)],
  ["tpl", "<key>", "open a template form", (a) => go(`#/t/${a.trim() || "idea"}`)],
  ["runs", "[filter]", "saved runs", (a) => { S.ui.runsFilter = a; go("#/runs"); }],
  ["roster", "", "seats, chairs and keys", () => go("#/roster")],
  ["doctor", "[run]", "health check of every seat", async (a) => { go("#/doctor"); if (/run|now/.test(a)) ACT.doctor(); }],
  ["stop", "", "stop the run on screen", () => { const r = route(); if (r.name === "live") ACT.stop({ dataset: { id: r.arg } }); else toast("no run on screen", true); }],
  ["theme", "", "toggle light and dark", () => ACT.theme()],
  ["crt", "", "toggle scanlines", () => ACT.crt()],
  ["clear", "", "clear command history", () => { S.hist = []; store.set("council-history", []); toast("history cleared"); }],
];
function viewHelp() {
  $("view").innerHTML = `
    <div class="runhead"><span class="tag amber">help</span><span class="dim">anything that does not start with / is a question: Enter convenes a debate</span></div>
    <div class="cols c2"><div class="box"><span class="t"><b>commands</b></span><table class="ls"><tbody>${COMMANDS.map(([n, a, d]) => `<tr><td class="amber nowrap">/${n} <span class="dim">${esc(a)}</span></td><td class="dim2">${esc(d)}</td></tr>`).join("")}</tbody></table></div>
    <div><div class="box"><span class="t"><b>hotkeys</b></span><table class="ls"><tbody>${[["/ or ctrl+k", "focus the command line"], ["↑ ↓", "command history"], ["tab", "complete a command"], ["1 to 5", "open a template"], ["n", "free question"], ["g h k x ?", "home, history, roster, doctor, help"], ["v t q c b e l", "run tabs: verdict, transcript, cross-exam, confidence, board, evidence, log"], ["ctrl+enter", "run the form"], ["ctrl+c ctrl+c", "stop the run on screen"], ["esc", "leave a field"]].map(([k, d]) => `<tr><td class="amber nowrap">${k}</td><td class="dim2">${d}</td></tr>`).join("")}</tbody></table></div>
      <div class="box"><span class="t"><b>agents in claude code</b></span><div class="dim2" style="font-family:var(--sans);margin-bottom:8px">The same council is available to Claude Code as subagents and slash commands.</div>
        <table class="ls"><tbody>${[["/panel", "debate agent and swarm agent in parallel, then fact checker and red team, one verdict"], ["/verify", "fact check and red team the latest run"], ["council_template", "MCP tool: run any of the 5 templates from Claude Code"], ["/ui", "start this console"]].map(([k, d]) => `<tr><td class="amber nowrap">${k}</td><td class="dim2">${d}</td></tr>`).join("")}</tbody></table></div></div></div>`;
}

// ------------------------------------------------------------------ command line
const go = (h) => { if (location.hash === h) render(); else location.hash = h; };
function parseFlags(text) {
  const out = { rest: [] }, re = /--([\w-]+)(?:\s+("[^"]*"|\S+))?|("[^"]*"|\S+)/g;
  let m;
  while ((m = re.exec(text))) {
    if (m[1]) out[m[1].replace(/-/g, "_")] = (m[2] || "true").replace(/^"|"$/g, "");
    else out.rest.push(m[3].replace(/^"|"$/g, ""));
  }
  return out;
}
async function free(mode, arg) {
  const f = parseFlags(arg || "");
  const q = f.rest.join(" ").trim();
  const domain = { stocks: "stock", invest: "longterm", investing: "longterm", idea: "product" }[f.domain] || f.domain || "general";
  if (!q) { F.mode = mode; if (DOMAINS[domain]) F.domain = domain; saveForm(); go("#/new"); return; }
  try {
    const job = await startJob({ mode, question: q, domain: DOMAINS[domain] ? domain : "general", tickers: f.tickers || "", urls: f.urls || "", rounds: +(f.rounds || 2), workers: +(f.workers || 8), cross_exam: f.cross_exam !== "false", review: true, research: f.research !== "off", depth: mode === "deep" ? "deep" : f.depth || "" });
    go(`#/live/${job.id}`);
  } catch (e) { toast(e.message, true); }
}
async function tplCmd(key, field, arg, runNow) {
  const [t, I, O] = tplState(key);
  if (arg.trim()) { I[field] = arg.trim(); saveInputs(); }
  if (runNow && arg.trim() && !t.fields.some((f) => f.required && !I[f.key])) { await runScope("tpl:" + key); return; }
  go(`#/t/${key}`);
  setTimeout(() => { const first = t.fields.find((f) => f.required && !I[f.key]); if (first) $(`f-${first.key}`)?.focus(); }, 60);
}
async function execute(line) {
  line = line.trim();
  if (!line) return;
  S.hist = [line, ...S.hist.filter((x) => x !== line)].slice(0, 100); store.set("council-history", S.hist);
  if (!line.startsWith("/")) { await free("debate", line); return; }
  const [name, ...rest] = line.slice(1).split(/\s+/);
  const cmd = COMMANDS.find((c) => c[0] === name.toLowerCase()) || (S.tpl[name] ? [name, "", "", (a) => tplCmd(name, S.tpl[name].fields[0].key, a, false)] : null);
  if (!cmd) { toast(`unknown command /${name}. try /help`, true); return; }
  await cmd[3](rest.join(" "));
}
const CL = { sel: 0, items: [], histIdx: -1 };
function suggest() {
  const v = $("cmdin").value, box = $("suggest");
  if (!v.startsWith("/") || v.includes(" ")) { box.classList.add("hide"); CL.items = []; return; }
  const q = v.slice(1).toLowerCase();
  CL.items = COMMANDS.filter((c) => c[0].startsWith(q));
  if (!CL.items.length) { box.classList.add("hide"); return; }
  CL.sel = Math.min(CL.sel, CL.items.length - 1);
  box.innerHTML = CL.items.map((c, i) => `<div class="${i === CL.sel ? "on" : ""}" data-i="${i}"><b>/${c[0]} <i>${esc(c[1])}</i></b><span>${esc(c[2])}</span></div>`).join("");
  box.classList.remove("hide");
}
function setupCmd() {
  const inp = $("cmdin");
  $("cmdform").addEventListener("submit", async (e) => {
    e.preventDefault();
    let v = inp.value;
    if (CL.items.length && !v.includes(" ") && CL.items[CL.sel] && CL.items[CL.sel][0] !== v.slice(1)) v = "/" + CL.items[CL.sel][0];
    inp.value = ""; CL.histIdx = -1; suggest();
    await execute(v);
  });
  inp.addEventListener("input", () => { CL.sel = 0; suggest(); });
  inp.addEventListener("keydown", (e) => {
    if (CL.items.length && (e.key === "ArrowDown" || e.key === "ArrowUp")) { e.preventDefault(); CL.sel = (CL.sel + (e.key === "ArrowDown" ? 1 : -1) + CL.items.length) % CL.items.length; suggest(); return; }
    if (e.key === "Tab" && CL.items.length) { e.preventDefault(); inp.value = "/" + CL.items[CL.sel][0] + " "; suggest(); return; }
    if (e.key === "ArrowUp" && S.hist.length) { e.preventDefault(); CL.histIdx = Math.min(CL.histIdx + 1, S.hist.length - 1); inp.value = S.hist[CL.histIdx]; return; }
    if (e.key === "ArrowDown") { e.preventDefault(); CL.histIdx = Math.max(CL.histIdx - 1, -1); inp.value = CL.histIdx < 0 ? "" : S.hist[CL.histIdx]; return; }
    if (e.key === "Escape") { inp.value = ""; suggest(); inp.blur(); }
  });
  $("suggest").addEventListener("mousedown", (e) => { const d = e.target.closest("[data-i]"); if (d) { e.preventDefault(); inp.value = "/" + CL.items[+d.dataset.i][0] + " "; inp.focus(); suggest(); } });
  inp.addEventListener("blur", () => setTimeout(() => $("suggest").classList.add("hide"), 120));
}

// ------------------------------------------------------------------ actions
function optsFor(scope) { return scope.startsWith("tpl:") ? tplState(scope.slice(4))[2] : F; }
function rerenderScope(scope) { if (scope.startsWith("tpl:")) viewTemplate(scope.slice(4)); else { saveForm(); viewNew(); } renderTree(); }
let ctrlC = 0;
const ACT = {
  menu() { $("tree").classList.toggle("open"); },
  theme() { const n = document.documentElement.dataset.theme === "light" ? "dark" : "light"; document.documentElement.dataset.theme = n; try { localStorage.setItem("council-theme", n); } catch { /* */ } renderTop(); },
  crt() { const on = !document.documentElement.classList.contains("crt-on"); document.documentElement.classList.toggle("crt-on", on); try { localStorage.setItem("council-crt", on ? "1" : "0"); } catch { /* */ } },
  go(el) { go(el.dataset.href); },
  tpl(el) { go(`#/t/${el.dataset.v}`); },
  setmode(el) { F.mode = el.dataset.v; saveForm(); go("#/new"); },
  domain(el) { F.domain = el.dataset.v; saveForm(); viewNew(); },
  optmode(el) { optsFor(el.dataset.scope).mode = el.dataset.v; rerenderScope(el.dataset.scope); },
  optdepth(el) { optsFor(el.dataset.scope).depth = el.dataset.v; rerenderScope(el.dataset.scope); },
  optnum(el) { const O = optsFor(el.dataset.scope), k = el.dataset.k, lim = k === "rounds" ? [1, 4] : [2, 24]; O[k] = Math.max(lim[0], Math.min(lim[1], O[k] + +el.dataset.d)); rerenderScope(el.dataset.scope); },
  fchip(el) { const key = route().arg; tplState(key)[1][el.dataset.k] = el.dataset.v; saveInputs(); viewTemplate(key); },
  run(el) { runScope(el.dataset.scope); },
  tab(el) { S.ui.tabs[el.dataset.id] = el.dataset.v; render(); },
  expand(el) { const id = el.dataset.id; S.ui.open.has(id) ? S.ui.open.delete(id) : S.ui.open.add(id); render(); },
  async stop(el) { try { await api(`/api/run/${el.dataset.id}/cancel`, { json: {} }); toast("stopping run"); } catch (e) { toast(e.message, true); } },
  async rerun(el) { const j = S.jobs.get(el.dataset.id); try { const n = await startJob({ mode: j.kind, ...j.params }); go(`#/live/${n.id}`); } catch (e) { toast(e.message, true); } },
  reask(el) { F.question = el.dataset.q; F.mode = MODES[el.dataset.m] ? el.dataset.m : "debate"; F.domain = DOMAINS[el.dataset.d] ? el.dataset.d : "general"; saveForm(); go("#/new"); },
  copy(el) { navigator.clipboard?.writeText(el.dataset.text).then(() => toast("copied"), () => toast("copy failed", true)); },
  runsmode(el) { S.ui.runsMode = el.dataset.v; viewRuns(); },
  reloadruns() { S.runs = null; viewRuns(); },
  scroll(el) { document.getElementById(el.dataset.v)?.scrollIntoView({ behavior: "smooth", block: "start" }); },
  rm(el) { const k = el.dataset.k, l = parseList(S.draft[k]); l.splice(+el.dataset.i, 1); S.draft[k] = l.join(","); viewRoster(); },
  mv(el) { const k = el.dataset.k, l = parseList(S.draft[k]), i = +el.dataset.i, j = i + +el.dataset.d; [l[i], l[j]] = [l[j], l[i]]; S.draft[k] = l.join(","); viewRoster(); },
  add(el) {
    const k = el.dataset.k, prov = $(`prov-${k}`).value, model = $(`model-${k}`).value.trim();
    if (!model) { toast("type a model id", true); return; }
    const id = /^[a-z_]+:/.test(model) && !model.startsWith(prov + "/") ? model : `${prov}:${model}`;
    const l = parseList(S.draft[k]); if (l.includes(id)) { toast("seat already there", true); return; }
    l.push(id); S.draft[k] = l.join(","); viewRoster();
  },
  async loadmodels(el) {
    const k = el.dataset.k, prov = $(`prov-${k}`).value; el.disabled = true;
    try { const r = await api(`/api/models?provider=${encodeURIComponent(prov)}`); S.ui.models[k] = r.models; toast(`${r.models.length} models from ${prov}`); await viewRoster(); $(`prov-${k}`).value = prov; $(`model-${k}`).focus(); }
    catch (e) { toast(e.message, true); el.disabled = false; }
  },
  copyshared(el) { S.draft[el.dataset.k] = S.draft.COUNCIL_SEATS || (S.status?.rosters?.general?.seats || []).map((s) => s.seat).join(","); viewRoster(); },
  clearlist(el) { S.draft[el.dataset.k] = ""; viewRoster(); },
  discard() { S.draft = { ...S.settings.settings }; viewRoster(); },
  async saveroster() {
    const changed = {}; for (const [k, v] of Object.entries(S.draft)) if ((v || "") !== (S.settings.settings[k] || "")) changed[k] = v || "";
    try { await api("/api/settings", { json: { settings: changed } }); S.settings = await api("/api/settings"); S.draft = { ...S.settings.settings }; await loadStatus(); toast(".env written"); render(); }
    catch (e) { toast(e.message, true); }
  },
  async savekey(el) {
    const k = el.dataset.k, inp = $(`sec-${k}`);
    if (!inp.value.trim()) { toast("paste a value first", true); return; }
    try { await api("/api/settings", { json: { secrets: { [k]: inp.value.trim() } } }); inp.value = ""; S.settings = await api("/api/settings"); await loadStatus(); toast(`${k} saved`); render(); }
    catch (e) { toast(e.message, true); }
  },
  async doctor() { try { const j = await startJob({ mode: "doctor", scrapers: S.ui.doctorScrapers }); S.ui.doctorJob = j.id; viewDoctor(); } catch (e) { toast(e.message, true); } },
};

document.addEventListener("click", (e) => {
  const cite = e.target.closest(".cite");
  if (cite) {
    const r = route();
    if (r.name === "live") {
      S.ui.tabs[r.arg] = "evidence"; S.ui.open.add("ev-" + cite.dataset.cite); S.ui.evFilter = ""; render();
      const el = document.getElementById("ev-" + cite.dataset.cite);
      if (el) { el.scrollIntoView({ behavior: "smooth", block: "center" }); el.classList.add("flash"); } else toast("that source is not in the shared pack (swarm workers have their own)");
    } else { const sec = document.getElementById("s-evidence-pack"); if (sec) { sec.open = true; sec.scrollIntoView({ behavior: "smooth" }); } }
    return;
  }
  const a = e.target.closest("a[href^='#']");
  if (a && window.innerWidth <= 820) $("tree").classList.remove("open");
  const el = e.target.closest("[data-act]");
  if (el && ACT[el.dataset.act]) { if (el.tagName !== "A") e.preventDefault(); ACT[el.dataset.act](el); }
});
document.addEventListener("toggle", (e) => { const id = e.target.dataset?.tog; if (id) e.target.open ? S.ui.open.add(id) : S.ui.open.delete(id); }, true);
document.addEventListener("input", (e) => {
  const t = e.target;
  if (t.dataset.f) { const key = route().arg; tplState(key)[1][t.dataset.f] = t.value; saveInputs(); refreshPreview(key); }
  if (t.dataset.opt) { optsFor(t.dataset.scope)[t.dataset.opt] = t.checked; rerenderScope(t.dataset.scope); }
  if (t.dataset.set) { S.draft[t.dataset.set] = t.value; if (t.tagName === "SELECT" || !document.querySelector(".savebar")) { const k = t.dataset.set, pos = t.selectionStart; viewRoster().then(() => { const n = document.querySelector(`[data-set="${k}"]`); if (n && n.tagName !== "SELECT") { n.focus(); n.setSelectionRange(pos, pos); } }); } }
  if (t.dataset.setb) { S.draft[t.dataset.setb] = t.checked ? "1" : "0"; viewRoster(); }
});
document.addEventListener("keydown", (e) => {
  const a = document.activeElement, typing = a && /INPUT|TEXTAREA|SELECT/.test(a.tagName);
  const r = route();
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); $("cmdin").focus(); return; }
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && (r.name === "t" || r.name === "new")) { e.preventDefault(); runScope(r.name === "t" ? "tpl:" + r.arg : "free"); return; }
  if (e.key === "Enter" && a?.id?.startsWith("model-")) { e.preventDefault(); ACT.add({ dataset: { k: a.id.slice(6) } }); return; }
  if (e.ctrlKey && e.key.toLowerCase() === "c" && r.name === "live" && !String(window.getSelection())) {
    const job = S.jobs.get(r.arg);
    if (job?.status === "running") { if (Date.now() - ctrlC < 2000) { ACT.stop({ dataset: { id: job.id } }); ctrlC = 0; } else { ctrlC = Date.now(); toast("press ctrl+c again to stop the run"); } }
    return;
  }
  if (typing) { if (e.key === "Escape") a.blur(); return; }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === "/" || e.key === ":") { e.preventDefault(); $("cmdin").focus(); if (e.key === "/") { $("cmdin").value = "/"; suggest(); } return; }
  if (r.name === "live") {
    const map = { v: "verdict", t: "transcript", q: "cross-exam", c: "confidence", b: "board", e: "evidence", l: "log" };
    if (map[e.key]) { S.ui.tabs[r.arg] = map[e.key]; render(); return; }
  }
  if (/^[1-9]$/.test(e.key) && S.templates[+e.key - 1]) { go(`#/t/${S.templates[+e.key - 1].key}`); return; }
  const nav = { g: "#/", n: "#/new", h: "#/runs", k: "#/roster", x: "#/doctor", "?": "#/help" };
  if (nav[e.key]) go(nav[e.key]);
  if (MODES.debate && e.key === "d") { F.mode = "debate"; saveForm(); go("#/new"); }
  if (e.key === "s") { F.mode = "swarm"; saveForm(); go("#/new"); }
  if (e.key === "D") { F.mode = "deep"; saveForm(); go("#/new"); }
  if (e.key === "r") { F.mode = "research"; saveForm(); go("#/new"); }
});
setInterval(() => {
  const c = $("clock"); if (c) c.textContent = new Date().toLocaleTimeString("en-GB");
  for (const el of document.querySelectorAll("[data-since]")) el.textContent = fmtTime(Date.now() / 1000 - +el.dataset.since);
}, 1000);
window.addEventListener("hashchange", () => { $("pane").scrollTop = 0; render(); });

(async function boot() {
  setupCmd();
  renderTop(); renderTree(); renderKeys();
  await Promise.all([loadStatus(), loadTemplates()]);
  try { for (const s of await api("/api/jobs")) ensureJob(s); } catch { /* fresh server */ }
  render();
})();
