// Super Council UI. No build step: plain ES modules served by council/web.py.
import { md, esc } from "./md.js";

// ------------------------------------------------------------------ icons
const P = (d, extra = "") =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${d}</svg>`;
const I = {
  debate: P('<path d="M21 11.5a7.5 7.5 0 0 1-10.9 6.7L4 19.5l1.4-5A7.5 7.5 0 1 1 21 11.5z"/><path d="M9 10h6M9 13.5h4"/>'),
  swarm: P('<circle cx="12" cy="12" r="2.4"/><circle cx="5" cy="5.5" r="1.9"/><circle cx="19" cy="5.5" r="1.9"/><circle cx="5" cy="18.5" r="1.9"/><circle cx="19" cy="18.5" r="1.9"/><path d="M6.6 7l3.6 3.4M17.4 7l-3.6 3.4M6.6 17l3.6-3.4M17.4 17l-3.6-3.4"/>'),
  deep: P('<path d="M12 2.5 2.5 7.5 12 12.5l9.5-5L12 2.5z"/><path d="m2.5 12 9.5 5 9.5-5"/><path d="m2.5 16.5 9.5 5 9.5-5"/>'),
  research: P('<circle cx="11" cy="11" r="6.5"/><path d="m20.5 20.5-4.8-4.8"/>'),
  history: P('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>'),
  roster: P('<circle cx="9" cy="8" r="3.4"/><path d="M2.8 20a6.2 6.2 0 0 1 12.4 0"/><path d="M15.5 4.8a3.4 3.4 0 0 1 0 6.4"/><path d="M21.2 20a6.2 6.2 0 0 0-3.7-5.7"/>'),
  doctor: P('<path d="M3 12h4l2.6-7 4.8 14 2.6-7h4"/>'),
  plus: P('<path d="M12 5v14M5 12h14"/>'),
  play: P('<path d="M7 4.5v15l12.5-7.5L7 4.5z" fill="currentColor"/>'),
  stop: P('<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/>'),
  check: P('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),
  x: P('<path d="M6 6l12 12M18 6 6 18"/>'),
  alert: P('<path d="M12 3.5 2.5 20h19L12 3.5z"/><path d="M12 10v4.5M12 17.5h.01"/>'),
  info: P('<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8h.01"/>'),
  sun: P('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'),
  moon: P('<path d="M20.5 13.2A8.5 8.5 0 1 1 10.8 3.5a6.6 6.6 0 0 0 9.7 9.7z"/>'),
  copy: P('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8"/>'),
  crown: P('<path d="M3 8.5l4.5 4L12 5l4.5 7.5 4.5-4-2 10H5l-2-10z"/>'),
  file: P('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>'),
  key: P('<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M17 6l3 3M14.5 8.5l2 2"/>'),
  reply: P('<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5V20"/>'),
  refresh: P('<path d="M20 11a8 8 0 0 0-14.6-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.6 4.5L20 16M20 20v-4h-4"/>'),
  chev: P('<path d="m15 6-6 6 6 6"/>'),
  shield: P('<path d="M12 3 4.5 6v6c0 4.4 3.2 8.2 7.5 9 4.3-.8 7.5-4.6 7.5-9V6L12 3z"/><path d="m9 12 2 2 4-4"/>'),
  scale: P('<path d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3.5 3.5 0 0 0 6 0L5 7zM19 7l-3 7a3.5 3.5 0 0 0 6 0l-3-7z"/>'),
};
const EMBLEM = `<svg viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f0d595"/><stop offset="1" stop-color="#b8913e"/></linearGradient></defs><circle cx="20" cy="20" r="18.5" fill="none" stroke="url(#g)" stroke-width="1.2" opacity=".55"/><circle cx="20" cy="20" r="5.2" fill="url(#g)"/>${[0, 60, 120, 180, 240, 300].map((a) => { const r = (a - 90) * Math.PI / 180; return `<circle cx="${(20 + 12.5 * Math.cos(r)).toFixed(2)}" cy="${(20 + 12.5 * Math.sin(r)).toFixed(2)}" r="2.6" fill="currentColor" opacity=".9"/>`; }).join("")}</svg>`;

// ------------------------------------------------------------------ vocabulary
const MODES = {
  debate: { he: "דיון", icon: "debate", sub: "עומק", desc: "כל מושב עונה לבד, חוקר את השכן שלו, ואז כולם מתקנים עמדה. היושב ראש כותב פסק דין." },
  swarm: { he: "נחיל", icon: "swarm", sub: "רוחב", desc: "השאלה מתפרקת לתתי שאלות, עובדים רבים חוקרים במקביל, ו red team תוקף כל דוח." },
  deep: { he: "עמוק", icon: "deep", sub: "רוחב ואז עומק", desc: "קודם נחיל שממפה את השטח, ואז כל המועצה מתווכחת על הממצאים." },
  research: { he: "ראיות", icon: "research", sub: "בלי מודלים", desc: "רק חבילת הראיות: חיפוש, דפים, נתוני מניה, SEC, חדשות וקהילות." },
  doctor: { he: "בדיקת בריאות", icon: "doctor" },
};
const DOMAINS = {
  general: { he: "כללי", tickers: false },
  stock: { he: "מניה", tickers: true },
  longterm: { he: "השקעה לטווח ארוך", tickers: true },
  product: { he: "רעיון למוצר", tickers: false },
};
const EXAMPLES = {
  general: [
    { q: "האם מחשוב קוונטי ישבור הצפנת RSA בעשור הקרוב, ומה הראיות בעד ונגד?" },
    { q: "מה באמת ידוע מהמחקר על צום לסירוגין ואריכות ימים?" },
  ],
  stock: [
    { q: "האם ההערכה הנוכחית מגלמת צמיחה שאפשר להצדיק?", t: "NVDA" },
    { q: "כמה מהסיכון הגאופוליטי כבר מתומחר במחיר?", t: "TSM" },
    { q: "מה מצב המאזן ומה הסיכון בחוב?", t: "TEVA" },
  ],
  longterm: [
    { q: "מדד S&P 500 מול מדד עולמי לאופק של 20 שנה: מה ההבדל בסיכון ובתשואה הצפויה?", t: "VOO, VT" },
    { q: "האם אגרות חוב צמודות מדד הן גידור טוב לאינפלציה לטווח ארוך?" },
  ],
  product: [
    { q: "אפליקציה שמסכמת קבוצות WhatsApp לבעלי עסקים קטנים בישראל" },
    { q: "כלי SaaS לניהול משמרות למסעדות, עם שיבוץ אוטומטי לפי AI" },
  ],
};
const ROLE_HE = {
  "Analyst": "אנליסט", "Skeptic": "ספקן", "First principles thinker": "חשיבה מעקרונות יסוד", "Pragmatist": "פרגמטיסט",
  "Contrarian": "קונטרריאן", "Bull case advocate": "תומך, התרחיש השורי", "Bear case advocate": "מתנגד, התרחיש הדובי",
  "Valuation analyst": "מעריך שווי", "Risk officer": "קצין סיכונים", "Macro and industry analyst": "מאקרו ותעשייה",
  "Narrative skeptic": "ספקן נרטיב", "Compounder analyst": "אנליסט צמיחה מצטברת", "Pre-mortem analyst": "ניתוח פרה מורטם",
  "Expected return analyst": "תשואה צפויה", "Portfolio risk analyst": "סיכון תיק", "Macro regime analyst": "משטרי מאקרו",
  "Behavior coach": "מאמן התנהגותי", "Market researcher": "חוקר שוק", "Customer advocate": "קול הלקוח",
  "Competitor analyst": "אנליסט מתחרים", "Failure analyst": "ניתוח כישלון", "Builder": "בונה", "Distribution strategist": "אסטרטג הפצה",
  "Monetization analyst": "מוניטיזציה", "Reviewer": "מבקר red team",
};
const roleHe = (r) => {
  if (!r) return "";
  if (r.startsWith("asks ")) return "שואל את " + r.slice(5);
  if (r.startsWith("replies to ")) return "עונה ל " + r.slice(11);
  if (r.startsWith("Reviewer (self")) return "ביקורת עצמית";
  return ROLE_HE[r] || r;
};
const PHASE_HE = {
  evidence: "איסוף ראיות", cross: "חקירה צולבת", chair: "יושב ראש", plan: "תכנון", research: "מחקר",
  workers: "עובדים", review: "Red team", done: "סיום",
};

// ------------------------------------------------------------------ model families
const FAM = {
  claude: ["#d97757", "C"], openai: ["#10a37f", "O"], kimi: ["#7c6cf2", "K"], glm: ["#1fa6c9", "Z"],
  deepseek: ["#4d6bfe", "D"], nvidia: ["#76b900", "N"], google: ["#e0a030", "G"], qwen: ["#a35bf0", "Q"],
  xai: ["#9aa3b2", "X"], meta: ["#2c7cf6", "L"], mistral: ["#ff7000", "M"], perplexity: ["#20b8cd", "P"],
};
const PREFIX = {
  openai: "openai", moonshotai: "kimi", "z-ai": "glm", zai: "glm", thudm: "glm", deepseek: "deepseek", "deepseek-ai": "deepseek",
  nvidia: "nvidia", google: "google", qwen: "qwen", "x-ai": "xai", "meta-llama": "meta", meta: "meta", mistralai: "mistral",
  perplexity: "perplexity", anthropic: "claude",
};
function family(provider, model) {
  if (provider === "claude_cli" || provider === "anthropic") return "claude";
  if (provider === "gemini") return "google";
  if (["openai", "xai", "deepseek", "mistral", "perplexity"].includes(provider)) return provider;
  const m = (model || "").toLowerCase();
  if (m.includes("/")) { const p = PREFIX[m.split("/")[0]]; if (p) return p; }
  const kw = [["kimi", "kimi"], ["glm", "glm"], ["nemotron", "nvidia"], ["deepseek", "deepseek"], ["qwen", "qwen"],
    ["llama", "meta"], ["gemma", "google"], ["gemini", "google"], ["gpt", "openai"], ["mistral", "mistral"], ["grok", "xai"], ["sonar", "perplexity"]];
  for (const [k, f] of kw) if (m.includes(k)) return f;
  return null;
}
function hashColor(s) {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return `hsl(${h % 360} 45% 52%)`;
}
function seatFromId(id) {
  const i = (id || "").indexOf(":");
  return i < 0 ? { provider: id, model: "" } : { provider: id.slice(0, i), model: id.slice(i + 1) };
}
function avatar(seat, cls = "") {
  const s = typeof seat === "string" ? seatFromId(seat) : seat;
  const f = family(s.provider, s.model);
  const [color, letter] = f ? FAM[f] : [hashColor(s.model || s.provider || "?"), (s.model || s.provider || "?").replace(/^.*\//, "").slice(0, 2).toUpperCase()];
  return `<span class="av ${cls}" style="--c:${color}" title="${esc((s.provider || "") + ":" + (s.model || ""))}">${esc(letter)}</span>`;
}
const seatLabel = (id) => { const s = seatFromId(id); return `${s.provider}/${(s.model || "").split("/").pop()}`; };

// ------------------------------------------------------------------ api
async function api(path, opts = {}) {
  const init = { headers: { "X-Council": "1" }, ...opts };
  if (opts.json !== undefined) {
    init.method = init.method || "POST";
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(opts.json);
  }
  const r = await fetch(path, init);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

// ------------------------------------------------------------------ state
const S = {
  status: null,
  settings: null,
  jobs: new Map(), // id -> job
  ui: { tabs: {}, open: new Set(), evFilter: "", runsFilter: "", runsMode: "all", doctorScrapers: true, doctorJob: null },
  runs: null,
  draft: null,
};
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const F = Object.assign({
  mode: "debate", domain: "general", question: "", tickers: "", urls: "", rounds: 2, workers: 8,
  cross_exam: true, review: true, research: true,
}, store.get("council-form", {}));
const saveForm = () => store.set("council-form", F);

function toast(msg, bad = false) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = "toast on" + (bad ? " bad" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.className = "toast"), 3200);
}

async function loadStatus() {
  try { S.status = await api("/api/status"); } catch (e) { toast("השרת לא זמין: " + e.message, true); }
}

// ------------------------------------------------------------------ jobs and reducer
function newStage() {
  return { roster: null, mode: null, cursor: null, seats: {}, order: [], rounds: {}, cross: [], plan: [], reports: {}, reviews: {}, chairOn: false, synthesis: "" };
}
function newModel() {
  return { logs: [], stages: {}, stageOrder: [], stage: null, evidence: null, evidenceState: null, result: null, error: null, doctor: [] };
}
function stageOf(m) {
  const key = m.stage || "main";
  if (!m.stages[key]) { m.stages[key] = newStage(); m.stageOrder.push(key); }
  return m.stages[key];
}
function reduce(job, ev) {
  const m = job.model;
  switch (ev.type) {
    case "log": m.logs.push(ev); break;
    case "stage": m.stage = ev.name; stageOf(m); break;
    case "roster": {
      const s = stageOf(m);
      s.roster = ev; s.mode = ev.mode;
      for (const seat of ev.seats) {
        s.seats[seat.seat] = { ...seat, role: ev.roles ? ev.roles[seat.seat] : "", state: "idle", conf: [], tasks: 0, done: 0 };
        s.order.push(seat.seat);
      }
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
    case "plan": {
      const s = stageOf(m);
      s.plan = ev.subqs;
      for (const p of ev.subqs) if (s.seats[p.seat]) s.seats[p.seat].tasks++;
      break;
    }
    case "turn": {
      const s = stageOf(m);
      const t = ev.turn;
      const seat = s.seats[t.seat];
      if (t.phase === "answer") {
        (s.rounds[t.round] = s.rounds[t.round] || []).push(t);
        if (seat) { seat.state = t.ok ? "ok" : "fail"; seat.conf[t.round - 1] = t.confidence; seat.last = t; }
      } else if (t.phase === "question" || t.phase === "reply") {
        s.cross.push(t);
        if (seat && t.phase === "reply") seat.state = "ok";
      } else if (t.phase === "report") {
        s.reports[t.topic] = t;
        if (seat) { seat.done++; seat.state = seat.done >= seat.tasks ? "ok" : "thinking"; if (!t.ok) seat.state = "fail"; }
      } else if (t.phase === "review") {
        s.reviews[t.topic] = t;
      }
      break;
    }
    case "swarm_done": { const s = m.stages.swarm; if (s) { s.synthesis = ev.synthesis; s.chairOn = false; s.cursor = "done"; } break; }
    case "doctor_seat": m.doctor.push(ev.row); break;
    case "result": job.status = "done"; m.result = ev.result; for (const s of Object.values(m.stages)) { s.chairOn = false; s.cursor = "done"; } break;
    case "error": job.status = "error"; m.error = ev.msg; break;
    case "cancelled": job.status = "cancelled"; break;
  }
}
function ensureJob(summary) {
  let job = S.jobs.get(summary.id);
  if (!job) {
    job = { id: summary.id, kind: summary.kind, params: summary.params || {}, status: summary.status, created: summary.created, events: [], model: newModel(), es: null, loaded: false };
    S.jobs.set(job.id, job);
  } else job.status = summary.status;
  return job;
}
async function openJob(id) {
  let job = S.jobs.get(id);
  if (!job || !job.loaded) {
    const snap = await api(`/api/run/${id}`);
    job = ensureJob(snap);
    job.events = []; job.model = newModel();
    for (const ev of snap.events_list) { job.events.push(ev); reduce(job, ev); }
    job.status = snap.status;
    job.loaded = true;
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
    job.events.push(ev);
    reduce(job, ev);
    if (ev.type === "result") { toast(job.kind === "doctor" ? "הבדיקה הסתיימה" : "המועצה סיימה. פסק הדין מוכן"); S.runs = null; }
    if (ev.type === "error") toast("הריצה נכשלה: " + ev.msg, true);
    schedule();
  };
  es.addEventListener("end", () => { es.close(); job.es = null; schedule(); });
  es.onerror = () => { if (job.status !== "running") { es.close(); job.es = null; } };
}
async function startJob(params) {
  const summary = await api("/api/run", { json: params });
  const job = ensureJob(summary);
  job.loaded = true;
  connect(job);
  return job;
}

// ------------------------------------------------------------------ rendering core
let pending = false;
function schedule() {
  if (pending) return;
  pending = true;
  requestAnimationFrame(() => { pending = false; render(true); });
}
const $view = () => document.getElementById("view");
function route() {
  const h = location.hash.replace(/^#\/?/, "");
  const [name, ...rest] = h.split("/");
  return { name: name || "new", arg: decodeURIComponent(rest.join("/")) };
}
function fmtTime(sec) {
  sec = Math.max(0, Math.round(sec));
  const m = Math.floor(sec / 60), s = sec % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}
function readyCount(domain = "general") {
  const r = S.status?.rosters?.[domain];
  return r ? r.seats.filter((s) => s.ready).length : 0;
}

function renderSide() {
  const r = route();
  const jobs = [...S.jobs.values()].sort((a, b) => b.created - a.created).slice(0, 8);
  const nav = [
    ["new", "plus", "מועצה חדשה"], ["runs", "history", "היסטוריה"], ["roster", "roster", "הרכב ומפתחות"], ["doctor", "doctor", "בדיקת בריאות"],
  ];
  const theme = document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  document.getElementById("side").innerHTML = `
    <div class="brand">${EMBLEM}<div><b>מועצת העל</b><span>SUPER COUNCIL</span></div></div>
    <nav class="nav">${nav.map(([k, ic, he]) => `<a href="#/${k}" class="${r.name === k || (k === "runs" && r.name === "run") ? "on" : ""}">${I[ic]}<span class="label">${he}</span>${k === "runs" && S.runs ? `<span class="count">${S.runs.length}</span>` : ""}</a>`).join("")}</nav>
    ${jobs.length ? `<div><h6>ריצות בסשן הזה</h6><div class="jobs">${jobs.map((j) => `
      <a href="#/live/${j.id}" class="${r.name === "live" && r.arg === j.id ? "on" : ""}">
        <span class="dot ${j.status}"></span><span class="q">${esc(j.kind === "doctor" ? "בדיקת בריאות" : j.params.question || "")}</span>
        <span class="sub">${esc(MODES[j.kind]?.he || j.kind)}${j.params.domain ? " · " + esc(DOMAINS[j.params.domain]?.he || "") : ""}</span>
      </a>`).join("")}</div></div>` : ""}
    <div class="side-foot"><span>גרסה ${esc(S.status?.version || "")}</span>
      <button class="btn ghost icon-btn" data-act="theme" title="מצב תצוגה">${theme === "light" ? I.moon : I.sun}</button></div>`;
}

function renderTop(title, crumbs = "") {
  const ready = readyCount();
  const total = S.status?.rosters?.general?.seats.length || 0;
  document.getElementById("top").innerHTML = `
    <div><h1>${title}</h1>${crumbs ? `<div class="crumbs">${crumbs}</div>` : ""}</div><div class="grow"></div>
    ${S.status ? `<a class="pill ${ready ? "ok" : "bad"}" href="#/roster">${I.roster}${ready} מתוך ${total} מושבים מוכנים</a>` : ""}`;
}

function render(fromStream = false) {
  const r = route();
  const active = document.activeElement;
  if (fromStream && active && $view().contains(active) && /INPUT|TEXTAREA|SELECT/.test(active.tagName)) {
    renderSide();
    return; // do not steal focus while typing; the next event renders
  }
  renderSide();
  if (r.name === "new") return viewNew();
  if (r.name === "live") return viewLive(r.arg);
  if (r.name === "runs") return r.arg ? viewRun(r.arg) : viewRuns();
  if (r.name === "roster") return viewRoster();
  if (r.name === "doctor") return viewDoctor();
  location.hash = "#/new";
}

// ------------------------------------------------------------------ composer
function estimate() {
  const n = readyCount(F.domain) || 0;
  const rs = S.status?.rosters?.[F.domain];
  const w = Math.max(1, rs ? rs.swarm.filter((s) => s.ready).length : n);
  const debate = n * F.rounds + (F.cross_exam ? 2 * n : 0) + 1;
  const swarm = 1 + F.workers + (F.review ? F.workers : 0) + 1;
  if (F.mode === "debate") return { calls: debate, seats: n };
  if (F.mode === "swarm") return { calls: swarm, seats: w };
  if (F.mode === "deep") return { calls: swarm + debate, seats: n };
  return { calls: 0, seats: 0 };
}
function viewNew() {
  renderTop("מועצה חדשה", "שאלה אחת, כמה מודלים שונים, ופסק דין אחד");
  const dom = DOMAINS[F.domain];
  const rs = S.status?.rosters?.[F.domain];
  const est = estimate();
  const seatsForMode = F.mode === "swarm" ? rs?.swarm : rs?.seats;
  const roles = rs?.roles || [];
  const chair = rs?.chair;
  $view().innerHTML = `
  <div class="hero"><h2>מה המועצה תחקור היום?</h2>
    <p>כל מושב הוא מודל אחר עם תפקיד אחר. הם עונים לבד, חוקרים אחד את השני, מתקנים עמדה, והיושב ראש כותב פסק דין עם רשימת מחלוקות ובדיקת מספרים מול הראיות.</p></div>
  <div class="modes">${["debate", "swarm", "deep", "research"].map((k) => `
    <button class="mode ${F.mode === k ? "on" : ""}" data-act="mode" data-v="${k}">
      <span class="ic">${I[MODES[k].icon]}</span><b>${MODES[k].he}<small>${MODES[k].sub}</small></b><p>${MODES[k].desc}</p>
    </button>`).join("")}</div>
  <div class="compose">
    <div class="stack">
      <div class="seg" role="tablist">${Object.entries(DOMAINS).map(([k, d]) => `<button class="${F.domain === k ? "on" : ""}" data-act="domain" data-v="${k}">${d.he}</button>`).join("")}</div>
      <div class="qbox"><textarea class="textarea" id="q" placeholder="כתוב את השאלה. אפשר בעברית או באנגלית." dir="auto">${esc(F.question)}</textarea>
        <div class="examples">${(EXAMPLES[F.domain] || []).map((e, i) => `<button data-act="example" data-i="${i}">${esc(e.t ? e.t + ": " : "")}${esc(e.q.length > 58 ? e.q.slice(0, 56) + "…" : e.q)}</button>`).join("")}</div></div>
      <div class="grid" style="grid-template-columns:${dom.tickers ? "1fr 1fr" : "1fr"}">
        ${dom.tickers ? `<div class="field"><label>טיקרים</label><input class="input ltr" id="tickers" placeholder="NVDA, TEVA.TA" value="${esc(F.tickers)}"></div>` : ""}
        <div class="field"><label>קישורים לקריאה (לא חובה)</label><input class="input ltr" id="urls" placeholder="https://..." value="${esc(F.urls)}"></div>
      </div>
      <div class="go-row">
        <button class="btn primary" data-act="go" ${est.seats || F.mode === "research" ? "" : "disabled"}>${I.play}כנס את המועצה</button>
        <span class="kbd">Ctrl Enter</span><div class="spacer"></div>
        ${F.mode !== "research" ? `<div class="estimate">${I.scale}<span>בערך <b>${est.calls}</b> קריאות למודלים, <b>${est.seats}</b> מושבים</span></div>` : ""}
      </div>
    </div>
    <div class="stack">
      ${F.mode !== "research" ? `<div class="card pad opts">
        <div><h3>הגדרות הריצה</h3><p class="hint">${MODES[F.mode].he}: ${MODES[F.mode].sub}</p></div>
        ${F.mode !== "swarm" ? `<div class="field"><label>סבבי דיון</label><div class="range"><input type="range" min="1" max="4" value="${F.rounds}" data-in="rounds"><output>${F.rounds}</output></div></div>` : ""}
        ${F.mode !== "debate" ? `<div class="field"><label>עובדים בנחיל</label><div class="range"><input type="range" min="2" max="24" value="${F.workers}" data-in="workers"><output>${F.workers}</output></div></div>` : ""}
        <div class="sep"></div>
        ${F.mode !== "swarm" ? sw("cross_exam", "חקירה צולבת", "כל מושב שואל את השכן שלו שאלה חדה") : ""}
        ${F.mode !== "debate" ? sw("review", "Red team", "מושב אחר תוקף כל דוח של עובד") : ""}
        ${sw("research", "מחקר ברשת", "חיפוש, דפים, חדשות ונתונים לפני שהמודלים מתחילים")}
      </div>
      <div class="card pad"><div class="row"><h3>${F.mode === "swarm" ? "העובדים" : "המושבים"} בתחום ${dom.he}</h3><div class="spacer"></div><a class="btn ghost sm" href="#/roster">עריכה</a></div>
        <div class="roster-preview">${(seatsForMode || []).map((s, i) => `
          <div class="rp-seat ${s.ready ? "" : "off"}">${avatar(s)}<div><div class="nm">${esc(s.label)}</div>
            <div class="rl">${s.ready ? esc(F.mode === "swarm" ? "עובד" : roleHe(roles[i % roles.length])) : "מדולג: " + esc(s.reason)}</div></div>
            ${s.ready ? `<span class="pill ok">${I.check}</span>` : `<span class="pill bad">${I.x}</span>`}</div>`).join("") || `<p class="muted">טוען…</p>`}
          ${chair ? `<div class="rp-seat ${chair.ready ? "" : "off"}">${avatar(chair)}<div><div class="nm">${esc(chair.label)}</div><div class="rl">יושב ראש</div></div><span class="pill gold">${I.crown}</span></div>` : ""}
        </div></div>` : `<div class="card pad"><h3>מצב ראיות בלבד</h3><p class="hint">שום מודל לא נקרא. מקבלים את חבילת הראיות הממוספרת שהמועצה הייתה מקבלת: חיפוש, דפים, נתוני מניה, דוחות SEC, כותרות חדשות וקהילות.</p></div>`}
    </div>
  </div>`;
  const q = document.getElementById("q");
  q.addEventListener("input", () => { F.question = q.value; saveForm(); });
  q.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") go(); });
  for (const id of ["tickers", "urls"]) {
    const el = document.getElementById(id);
    if (el) el.addEventListener("input", () => { F[id] = el.value; saveForm(); });
  }
}
function sw(key, label, sub) {
  return `<label class="switch"><input type="checkbox" data-in="${key}" ${F[key] ? "checked" : ""}><span class="track"></span><span>${label}<small>${sub}</small></span></label>`;
}
async function go() {
  if (!F.question.trim()) { toast("צריך לכתוב שאלה", true); document.getElementById("q")?.focus(); return; }
  const p = { mode: F.mode, question: F.question.trim(), domain: F.domain, research: F.research, urls: F.urls };
  if (DOMAINS[F.domain].tickers) p.tickers = F.tickers;
  if (F.mode !== "swarm") { p.rounds = F.rounds; p.cross_exam = F.cross_exam; }
  if (F.mode !== "debate") { p.workers = F.workers; p.review = F.review; }
  try {
    const job = await startJob(p);
    location.hash = `#/live/${job.id}`;
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------------ live view
function stepsFor(job) {
  const p = job.params, m = job.model, k = job.kind;
  const steps = [];
  const debateSteps = (prefix, st) => {
    const rounds = +(p.rounds || 2);
    steps.push([`${prefix}round:1`, "סבב 1", st]);
    const crossOn = st?.roster?.cross_exam ?? (p.cross_exam !== false);
    if (crossOn) steps.push([`${prefix}cross_exam`, "חקירה צולבת", st]);
    for (let r = 2; r <= rounds; r++) steps.push([`${prefix}round:${r}`, `סבב ${r}`, st]);
    steps.push([`${prefix}chair`, "יושב ראש", st]);
  };
  const swarmSteps = (prefix, st) => {
    steps.push([`${prefix}plan`, "תכנון", st]);
    if (p.research !== false) steps.push([`${prefix}research`, "מחקר", st]);
    steps.push([`${prefix}workers`, "עובדים", st]);
    if (p.review) steps.push([`${prefix}review`, "Red team", st]);
    steps.push([`${prefix}chair`, "יושב ראש", st]);
  };
  const hasEv = k !== "swarm" || p.tickers || p.urls;
  if (hasEv) steps.push(["evidence", "ראיות", null]);
  if (k === "debate") debateSteps("", m.stages.main);
  if (k === "swarm") swarmSteps("", m.stages.main);
  if (k === "deep") { swarmSteps("swarm/", m.stages.swarm); debateSteps("debate/", m.stages.debate); }
  // current pointer
  let cur = null;
  if (m.evidenceState === "running") cur = "evidence";
  for (const key of m.stageOrder) {
    const s = m.stages[key];
    if (s.cursor && s.cursor !== "done") cur = (key === "main" ? "" : key + "/") + s.cursor;
  }
  const done = job.status !== "running";
  const idx = steps.findIndex((s) => s[0] === cur);
  return steps.map(([key, label], i) => ({ key, label, state: done && job.status === "done" ? "done" : idx < 0 ? (m.evidenceState === "done" && key === "evidence" ? "done" : "") : i < idx ? "done" : i === idx ? "now" : "" }));
}

function seatCard(seat, s, chairId) {
  const st = seat.state;
  const lastConf = seat.conf.filter((x) => x != null).pop();
  const stateHe = { idle: "ממתין", thinking: "חושב…", ok: "סיים", fail: "נכשל" }[st] || st;
  const extra = s.mode === "swarm" && seat.tasks ? ` · ${seat.done}/${seat.tasks} תתי שאלות` : "";
  return `<div class="seat ${st === "thinking" ? "thinking" : ""} ${st === "fail" ? "fail" : ""} ${seat.seat === chairId ? "chair" : ""}">
    ${seat.seat === chairId ? `<span class="crown" title="יושב ראש">${I.crown}</span>` : ""}
    ${avatar(seat, "lg")}<div style="min-width:0"><div class="nm">${esc(seat.label)}</div><div class="rl">${esc(s.mode === "swarm" ? "עובד" : roleHe(seat.role))}</div></div>
    <div class="st">${st === "thinking" ? '<span class="spin"></span>' : st === "ok" ? `<span style="color:var(--ok)">${I.check.replace("<svg", '<svg width="14" height="14"')}</span>` : st === "fail" ? `<span style="color:var(--bad)">${I.x.replace("<svg", '<svg width="14" height="14"')}</span>` : ""}
      <span>${stateHe}${extra}</span>${lastConf != null ? `<span class="conf conf-badge" style="--v:${lastConf}">${lastConf}/10</span>` : ""}</div></div>`;
}

function councilTable(s) {
  if (!s?.roster) return "";
  const chairId = s.roster.chair;
  const cards = s.order.map((id) => seatCard(s.seats[id], s, chairId));
  if (chairId && !s.seats[chairId]) {
    cards.push(`<div class="seat chair ${s.chairOn ? "thinking" : ""}"><span class="crown">${I.crown}</span>${avatar(chairId, "lg")}<div style="min-width:0"><div class="nm">${esc(seatLabel(chairId))}</div><div class="rl">יושב ראש</div></div>
      <div class="st">${s.chairOn ? '<span class="spin"></span><span>כותב פסק דין…</span>' : s.cursor === "done" ? "<span>סיים</span>" : "<span>ממתין לסוף הדיון</span>"}</div></div>`);
  }
  const skipped = (s.roster.skipped || []).map((x) => `<span class="pill bad" title="${esc(x.reason)}">${esc(seatLabel(x.seat))} מדולג</span>`).join(" ");
  return `<div class="table">${cards.join("")}</div>${skipped ? `<div class="row" style="margin:-10px 0 20px">${skipped}</div>` : ""}`;
}

function turnCard(t, opts = {}) {
  const id = `t-${t.seat}-${t.round}-${t.phase}-${(t.topic || "").slice(0, 20)}`;
  const open = S.ui.open.has(id);
  const long = (t.text || "").length > 900;
  return `<article class="turn ${t.ok ? "" : "fail"} ${open ? "open" : ""}">
    <header>${avatar(t)}<div class="who"><div class="nm">${esc(t.label)}</div><div class="rl">${esc(opts.role || roleHe(t.role))}</div></div>
      ${t.confidence != null ? `<span class="conf-badge" style="--v:${t.confidence}" title="ביטחון">${t.confidence}/10</span>` : ""}
      <span class="timer">${t.seconds}s</span></header>
    <div class="body">${t.ok ? `<div class="prose" dir="auto">${md(t.text)}</div>` : esc(t.text)}</div>
    ${long ? `<footer><button data-act="expand" data-id="${esc(id)}">${open ? "צמצם" : "הצג הכל"}</button></footer>` : ""}
  </article>`;
}
function pendingCard(seat) {
  return `<article class="turn pending"><header>${avatar(seat)}<div class="who"><div class="nm">${esc(seat.label)}</div><div class="rl">${esc(roleHe(seat.role))}</div></div></header>
    <div class="body"><span class="spin"></span>חושב…</div></article>`;
}

function roundsView(s, running) {
  const rs = Object.keys(s.rounds).map(Number).sort((a, b) => a - b);
  if (!rs.length) return `<div class="empty">${I.debate}<div>הסבב הראשון עוד לא התחיל</div></div>`;
  return `<div class="rounds">${rs.map((r) => {
    const turns = s.rounds[r];
    const got = new Set(turns.map((t) => t.seat));
    const waiting = running ? s.order.filter((id) => !got.has(id) && s.cursor === `round:${r}`).map((id) => pendingCard(s.seats[id])) : [];
    return `<section><div class="round-h"><h4>סבב ${r}${r === 1 ? ": תשובות עצמאיות" : ": תיקון עמדה אחרי קריאת כולם"}</h4><span class="line"></span><span class="pill">${turns.length}/${s.order.length}</span></div>
      <div class="turns">${turns.map((t) => turnCard(t)).join("")}${waiting.join("")}</div></section>`;
  }).join("")}</div>`;
}

function crossView(s) {
  const qs = s.cross.filter((t) => t.phase === "question");
  if (!qs.length) return `<div class="empty">${I.reply}<div>${s.roster?.cross_exam === false ? "החקירה הצולבת כבויה בריצה הזו" : "החקירה הצולבת תתחיל אחרי הסבב הראשון"}</div></div>`;
  const replies = s.cross.filter((t) => t.phase === "reply");
  return `<div class="threads">${qs.map((q) => {
    const rep = replies.find((r) => r.label === q.topic && r.topic === q.label);
    const target = Object.values(s.seats).find((x) => x.label === q.topic) || seatFromId("");
    return `<div class="thread"><div class="th">${I.reply}<span class="ltr">${esc(q.label)}</span> חוקר את <span class="ltr">${esc(q.topic)}</span></div>
      <div class="bubble q">${avatar(q)}<div class="tx"><div class="nm">${esc(q.label)}</div><div class="prose" dir="auto">${q.ok ? md(q.text.replace(/^\s*QUESTION TO [^:\n]+:\s*/i, "")) : esc(q.text)}</div></div></div>
      ${rep ? `<div class="bubble">${avatar(rep)}<div class="tx"><div class="nm">${esc(rep.label)}</div><div class="prose" dir="auto">${rep.ok ? md(rep.text) : esc(rep.text)}</div></div></div>`
        : q.ok ? `<div class="bubble">${avatar(target)}<div class="tx"><span class="spin"></span> מכין תשובה…</div></div>` : ""}
    </div>`;
  }).join("")}</div>`;
}

function famColor(seat) {
  const f = family(seat.provider, seat.model);
  return f ? FAM[f][0] : hashColor(seat.model || seat.provider);
}
function confChart(s) {
  const seats = s.order.map((id) => s.seats[id]).filter((x) => x.conf.some((v) => v != null));
  if (!seats.length) return `<div class="empty">${I.scale}<div>אין עדיין הצבעות ביטחון. כל מושב מסיים תשובה בשורת CONFIDENCE.</div></div>`;
  const R = Math.max(...seats.map((x) => x.conf.length), 1);
  const W = 1040, H = 320, L = 44, Rm = 30, T = 18, B = 36;
  const x = (i) => (R === 1 ? (L + W - Rm) / 2 : L + (i * (W - L - Rm)) / (R - 1));
  const y = (v) => T + ((10 - v) * (H - T - B)) / 10;
  let g = "";
  for (let v = 0; v <= 10; v += 2) g += `<line x1="${L}" x2="${W - Rm}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)" stroke-dasharray="${v % 10 ? "3 4" : ""}"/><text x="${L - 10}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="var(--muted)" font-family="var(--mono)">${v}</text>`;
  for (let i = 0; i < R; i++) g += `<text x="${x(i)}" y="${H - 10}" text-anchor="middle" font-size="12" fill="var(--muted)">סבב ${i + 1}</text>`;
  for (const seat of seats) {
    const c = famColor(seat);
    const pts = seat.conf.map((v, i) => (v == null ? null : [x(i), y(v)])).filter(Boolean);
    if (pts.length > 1) g += `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${c}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>`;
    for (const [px, py] of pts) g += `<circle cx="${px}" cy="${py}" r="4.5" fill="var(--surface)" stroke="${c}" stroke-width="2.4"/>`;
  }
  const final = seats.map((x) => x.conf.filter((v) => v != null).pop()).filter((v) => v != null);
  const sorted = [...final].sort((a, b) => a - b);
  const median = sorted.length % 2 ? sorted[(sorted.length - 1) / 2] : (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2;
  const spread = Math.max(...final) - Math.min(...final);
  return `<div class="card chart-wrap"><div class="row" style="margin-bottom:10px"><h3 style="margin:0">ביטחון לאורך הסבבים</h3><div class="spacer"></div>
      <span class="pill">חציון ${median}</span><span class="pill ${spread >= 4 ? "warn" : "ok"}">פיזור ${spread}${spread >= 4 ? ", המועצה חלוקה" : ""}</span></div>
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="ביטחון לפי סבב" style="direction:ltr">${g}</svg>
    <div class="legend">${seats.map((x) => `<span><i style="background:${famColor(x)}"></i>${esc(x.label)}</span>`).join("")}</div>
    <table class="conf-table"><thead><tr><th>מושב</th>${Array.from({ length: R }, (_, i) => `<th>סבב ${i + 1}</th>`).join("")}<th>שינוי</th></tr></thead><tbody>
    ${seats.map((x) => { const vals = x.conf.filter((v) => v != null); const d = vals.length > 1 ? vals[vals.length - 1] - vals[0] : 0; return `<tr><td><span class="row" style="gap:8px">${avatar(x, "sm")}<span class="ltr">${esc(x.label)}</span></span></td>${Array.from({ length: R }, (_, i) => `<td class="mono">${x.conf[i] ?? "?"}</td>`).join("")}<td class="mono" style="color:${d > 0 ? "var(--ok)" : d < 0 ? "var(--bad)" : "var(--muted)"}">${d > 0 ? "+" : ""}${d}</td></tr>`; }).join("")}
    </tbody></table></div>`;
}

function evidenceView(ev, state) {
  if (!ev) return `<div class="empty">${I.research}<div>${state === "running" ? "אוסף ראיות…" : "אין חבילת ראיות משותפת בריצה הזו"}</div></div>`;
  const f = S.ui.evFilter.trim().toLowerCase();
  const blocks = ev.blocks.filter((b) => !f || (b.title + " " + b.body).toLowerCase().includes(f));
  return `<div class="toolbar"><input class="input" id="evf" placeholder="סינון מקורות" value="${esc(S.ui.evFilter)}"><span class="pill">${ev.blocks.length} מקורות</span><span class="pill">${Math.round(ev.chars / 1000)}K תווים</span></div>
    ${ev.notes ? `<div class="alert warn" style="margin-bottom:12px">${I.alert}<div><b>סקרפרים שנכשלו</b><div class="ltr mono" style="white-space:pre-wrap;font-size:12px">${esc(ev.notes)}</div></div></div>` : ""}
    <div class="ev">${blocks.map((b) => `<details class="ev-item" id="ev-${esc(b.id)}" ${S.ui.open.has("ev-" + b.id) ? "open" : ""} data-tog="ev-${esc(b.id)}">
      <summary><span class="id">${esc(b.id)}</span><span class="t">${esc(b.title)}</span>${I.chev.replace("<svg", '<svg width="14" height="14"')}</summary><pre>${esc(b.body)}</pre></details>`).join("")}</div>`;
}
function logView(m) {
  if (!m.logs.length) return `<div class="empty">${I.file}<div>היומן ריק</div></div>`;
  return `<div class="log">${m.logs.map((l) => `<div><span>${fmtTime(l.t)}</span>${esc(l.msg)}</div>`).join("")}</div>`;
}

function boardView(s, running) {
  if (!s?.plan?.length) return `<div class="empty">${I.swarm}<div>${running ? "היושב ראש מפרק את השאלה לתתי שאלות…" : "אין תתי שאלות"}</div></div>`;
  const working = s.cursor === "workers";
  return `<div class="board">${s.plan.map((p, i) => {
    const rep = s.reports[p.topic];
    const rev = s.reviews[p.topic];
    return `<div class="sq ${!rep && working ? "thinking" : ""}">
      <div class="sqh"><span class="n">${String(i + 1).padStart(2, "0")}</span><div class="q" dir="auto">${esc(p.topic)}</div>
        ${rep ? (rep.ok ? `<span class="pill ok">${I.check}</span>` : `<span class="pill bad">${I.x}</span>`) : working ? '<span class="spin"></span>' : '<span class="pill">ממתין</span>'}</div>
      <div class="who">${avatar(p.seat, "sm")}<span class="ltr">${esc(p.label)}</span><span>·</span><span>${esc(roleHe(p.role))}</span>${rep ? `<span>·</span><span class="mono">${rep.seconds}s</span>` : ""}</div>
      ${rep ? `<div class="rep"><div class="prose" dir="auto">${rep.ok ? md(rep.text) : esc(rep.text)}</div></div>` : ""}
      ${rev ? `<div class="rev"><b>Red team · <span class="ltr">${esc(rev.label)}</span></b><div class="prose" dir="auto">${md(rev.text)}</div></div>` : ""}
    </div>`;
  }).join("")}</div>`;
}

function unverifiedAlert(list) {
  if (!list?.length) return "";
  return `<div class="alert warn">${I.alert}<div><b>מספרים שלא נמצאו בחבילת הראיות</b>
    <span class="muted" style="font-size:13px">המושבים השתמשו בהם, אבל אף מקור בחבילה לא מכיל אותם. להתייחס אליהם כלא מאומתים.</span>
    <div class="numchips">${list.map((u) => `<span>${esc(u)}</span>`).join("")}</div></div></div>`;
}
function verdictCard(title, text, chairId, extra = "") {
  return `<div class="card verdict"><div class="vh">${chairId ? avatar(chairId, "lg") : ""}<div><h3>${title}</h3>${chairId ? `<div class="muted ltr" style="font-size:12.5px;text-align:start">${esc(seatLabel(chairId))}</div>` : ""}</div><div class="spacer"></div>
    <button class="btn sm" data-act="copy" data-text="${esc(text)}">${I.copy}העתק</button></div>
    <div class="prose" dir="auto">${md(text, { sections: true })}</div>${extra}</div>`;
}
function verdictView(job) {
  const m = job.model, res = m.result;
  if (job.status === "error") return `<div class="alert bad">${I.alert}<div><b>הריצה נכשלה</b>${esc(m.error)}</div></div>`;
  if (job.status === "cancelled") return `<div class="alert info">${I.info}<div><b>הריצה בוטלה</b>מה שהספיק להגיע נמצא בלשוניות האחרות.</div></div>`;
  if (!res) {
    const sw = m.stages.swarm;
    return `${sw?.synthesis ? verdictCard("סיכום הנחיל (שלב 1)", sw.synthesis, sw.roster?.chair) + "<div style='height:14px'></div>" : ""}
      <div class="card pad" style="display:flex;gap:14px;align-items:center"><span class="spin"></span><div><b>המועצה עדיין עובדת</b><div class="muted" style="font-size:14px">פסק הדין יופיע כאן ברגע שהיושב ראש יסיים. בינתיים אפשר לעקוב אחרי הסבבים.</div></div></div>`;
  }
  const saved = res.saved ? `<div class="row" style="margin-top:16px"><a class="btn sm" href="#/runs/${encodeURIComponent(res.saved)}">${I.file}התמליל המלא</a><span class="muted mono ltr">${esc(res.saved)}</span></div>` : "";
  if (res.mode === "research") {
    return `<div class="card pad"><h3>חבילת הראיות מוכנה</h3><p class="hint">${res.evidence.blocks.length} מקורות. עבור ללשונית הראיות.</p></div>`;
  }
  if (res.mode === "debate") {
    const chair = m.stages.main?.roster?.chair;
    return `<div class="stack">${verdictCard("פסק הדין של המועצה", res.synthesis || "היושב ראש לא החזיר סינתזה.", chair, saved)}${unverifiedAlert(res.unverified)}</div>`;
  }
  if (res.mode === "swarm") {
    const chair = m.stages.main?.roster?.chair;
    return `<div class="stack">${verdictCard("פסק הדין של הנחיל", res.synthesis || "היושב ראש לא החזיר סינתזה.", chair, saved)}${unverifiedAlert(res.unverified)}</div>`;
  }
  if (res.mode === "deep") {
    return `<div class="stack">${verdictCard("פסק הדין הסופי", res.debate.synthesis, m.stages.debate?.roster?.chair, saved)}
      ${unverifiedAlert(res.debate.unverified)}
      <details class="card pad"><summary style="cursor:pointer;font-weight:600">סיכום הנחיל מהשלב הראשון</summary><div class="prose" dir="auto" style="margin-top:12px">${md(res.swarm.synthesis, { sections: true })}</div></details></div>`;
  }
  return "";
}

function viewLive(id) {
  const job = S.jobs.get(id);
  if (!job || !job.loaded) {
    renderTop("טוען…");
    $view().innerHTML = `<div class="empty"><span class="spin"></span></div>`;
    openJob(id).then(() => render()).catch((e) => { $view().innerHTML = `<div class="alert bad">${I.alert}<div><b>הריצה לא נמצאה</b>${esc(e.message)}. ריצות חיות נשמרות רק כל עוד השרת רץ; ריצות שהסתיימו נמצאות בהיסטוריה.</div></div>`; });
    return;
  }
  if (job.kind === "doctor") { location.hash = "#/doctor"; return; }
  const m = job.model, p = job.params, running = job.status === "running";
  renderTop(MODES[job.kind]?.he || job.kind, `${DOMAINS[p.domain]?.he || ""}${running ? " · רץ עכשיו" : ""}`);
  const steps = stepsFor(job);
  const main = m.stages.main;
  const tabs = [];
  if (job.kind === "research") tabs.push(["evidence", "ראיות", m.evidence?.blocks.length], ["log", "יומן", m.logs.length]);
  else {
    tabs.push(["verdict", "פסק דין"]);
    if (job.kind === "swarm") tabs.push(["board", "תתי שאלות", main?.plan.length]);
    if (job.kind === "deep") tabs.push(["board", "הנחיל", m.stages.swarm?.plan.length]);
    if (job.kind !== "swarm") {
      const ds = job.kind === "deep" ? m.stages.debate : main;
      tabs.push(["rounds", "סבבים", ds ? Object.values(ds.rounds).reduce((a, r) => a + r.length, 0) : 0],
        ["cross", "חקירה צולבת", ds ? ds.cross.filter((t) => t.phase === "question").length : 0], ["conf", "ביטחון"]);
    }
    tabs.push(["evidence", "ראיות", m.evidence?.blocks.length], ["log", "יומן", m.logs.length]);
  }
  let tab = S.ui.tabs[id] || (job.kind === "research" ? "evidence" : running ? (job.kind === "swarm" ? "board" : job.kind === "deep" ? "board" : "rounds") : "verdict");
  if (!tabs.some((t) => t[0] === tab)) tab = tabs[0][0];
  if (job.kind === "deep" && running && !S.ui.tabs[id] && m.stage === "debate") tab = "rounds";
  const stageForDebate = job.kind === "deep" ? m.stages.debate : main;
  const stageForSwarm = job.kind === "deep" ? m.stages.swarm : main;
  let body = "";
  if (tab === "verdict") body = verdictView(job);
  if (tab === "rounds") body = stageForDebate ? roundsView(stageForDebate, running) : `<div class="empty">${I.debate}<div>שלב הדיון יתחיל אחרי הנחיל</div></div>`;
  if (tab === "cross") body = stageForDebate ? crossView(stageForDebate) : `<div class="empty">${I.reply}<div>עוד לא</div></div>`;
  if (tab === "conf") body = stageForDebate ? confChart(stageForDebate) : "";
  if (tab === "board") body = boardView(stageForSwarm, running);
  if (tab === "evidence") body = evidenceView(m.evidence, m.evidenceState);
  if (tab === "log") body = logView(m);
  const tableStage = job.kind === "deep" ? m.stages[m.stage === "debate" || m.stages.debate ? "debate" : "swarm"] : main;
  $view().innerHTML = `
    <div class="live-head"><div>
      <div class="meta"><span class="pill gold">${I[MODES[job.kind].icon]}${MODES[job.kind].he}</span><span class="pill">${esc(DOMAINS[p.domain]?.he || "")}</span>
        ${p.tickers ? `<span class="pill info ltr">${esc(p.tickers)}</span>` : ""}
        <span class="pill ${running ? "warn" : job.status === "done" ? "ok" : "bad"}">${running ? '<span class="spin" style="width:11px;height:11px"></span>רץ' : job.status === "done" ? "הסתיים" : job.status === "cancelled" ? "בוטל" : "נכשל"}</span>
        <span class="timer" ${running ? `data-since="${job.created}"` : ""}>${fmtTime(running ? Date.now() / 1000 - job.created : (job.events.at(-1)?.t || 0))}</span></div>
      <h2 dir="auto">${esc(p.question || "")}</h2></div>
      <div class="row">${running ? `<button class="btn danger" data-act="cancel" data-id="${job.id}">${I.stop}עצור</button>` : `<button class="btn" data-act="rerun" data-id="${job.id}">${I.refresh}הרץ שוב</button>`}</div></div>
    ${job.kind !== "research" ? `<div class="stepper">${steps.map((s, i) => `<div class="step ${s.state}"><span class="b">${s.state === "done" ? I.check : i + 1}</span>${esc(s.label)}</div>`).join("")}</div>` : ""}
    ${job.kind === "deep" && m.stage ? `<div class="stage-h"><h3>${m.stage === "swarm" ? "שלב 1: הנחיל" : "שלב 2: הדיון"}</h3><span class="line"></span></div>` : ""}
    ${councilTable(tableStage)}
    <div class="tabs">${tabs.map(([k, he, n]) => `<button class="${tab === k ? "on" : ""}" data-act="tab" data-id="${job.id}" data-v="${k}">${he}${n ? `<span class="n">${n}</span>` : ""}</button>`).join("")}</div>
    <div>${body}</div>`;
  const evf = document.getElementById("evf");
  if (evf) evf.addEventListener("input", () => { S.ui.evFilter = evf.value; const pos = evf.selectionStart; render(); const n = document.getElementById("evf"); n.focus(); n.setSelectionRange(pos, pos); });
}

// ------------------------------------------------------------------ runs history
async function viewRuns() {
  renderTop("היסטוריה", "כל ריצה נשמרת בתיקייה runs עם חבילת הראיות");
  if (!S.runs) {
    $view().innerHTML = `<div class="empty"><span class="spin"></span></div>`;
    try { S.runs = await api("/api/runs"); } catch (e) { S.runs = []; toast(e.message, true); }
    renderSide();
  }
  const f = S.ui.runsFilter.trim().toLowerCase();
  const rows = S.runs.filter((r) => (S.ui.runsMode === "all" || (r.mode || "").startsWith(S.ui.runsMode)) && (!f || (r.question + " " + r.domain + " " + r.name).toLowerCase().includes(f)));
  const modeIcon = (mo) => I[(mo || "").startsWith("swarm") ? "swarm" : (mo || "").startsWith("deep") ? "deep" : "debate"];
  $view().innerHTML = `
    <div class="toolbar"><input class="input" id="rf" placeholder="חיפוש בשאלות" value="${esc(S.ui.runsFilter)}">
      <div class="seg">${[["all", "הכל"], ["debate", "דיון"], ["swarm", "נחיל"], ["deep", "עמוק"]].map(([k, he]) => `<button class="${S.ui.runsMode === k ? "on" : ""}" data-act="runsmode" data-v="${k}">${he}</button>`).join("")}</div>
      <div class="spacer"></div><button class="btn sm" data-act="reloadruns">${I.refresh}רענון</button></div>
    ${rows.length ? `<div class="runs-list">${rows.map((r) => `
      <a class="run-row" href="#/runs/${encodeURIComponent(r.name)}"><span class="mi">${modeIcon(r.mode)}</span>
        <div style="min-width:0"><div class="q" dir="auto">${esc(r.question || r.name)}</div><div class="d">${esc(MODES[r.mode]?.he || r.mode || "")} · ${esc(DOMAINS[r.domain]?.he || r.domain || "")} · <span class="ltr">${esc(r.date || "")}</span></div></div>
        <span class="pill">${esc(r.kb)} KB</span>${I.chev.replace("<svg", '<svg width="16" height="16" style="color:var(--muted)"')}</a>`).join("")}</div>`
      : `<div class="empty">${I.history}<div>${S.runs.length ? "אין התאמות" : "עוד אין ריצות שמורות. התחל מועצה חדשה."}</div></div>`}`;
  const rf = document.getElementById("rf");
  rf.addEventListener("input", () => { S.ui.runsFilter = rf.value; const pos = rf.selectionStart; viewRuns(); const n = document.getElementById("rf"); n.focus(); n.setSelectionRange(pos, pos); });
}
const slug = (s) => "sec-" + s.toLowerCase().replace(/[^\w֐-׿]+/g, "-").slice(0, 40);
async function viewRun(name) {
  renderTop("ריצה שמורה", `<span class="ltr mono">${esc(name)}</span>`);
  $view().innerHTML = `<div class="empty"><span class="spin"></span></div>`;
  let data;
  try { data = await api(`/api/runs/${encodeURIComponent(name)}`); } catch (e) { $view().innerHTML = `<div class="alert bad">${I.alert}<div>${esc(e.message)}</div></div>`; return; }
  const parts = data.text.split(/^## /m);
  const intro = parts.shift();
  const big = /^(evidence pack|worker evidence|worker reports \(full\))/i;
  const secs = parts.map((p) => { const nl = p.indexOf("\n"); return { title: p.slice(0, nl < 0 ? undefined : nl).trim(), body: nl < 0 ? "" : p.slice(nl + 1) }; });
  const h = data.header || {};
  $view().innerHTML = `
    <div class="live-head"><div><div class="meta"><span class="pill gold">${esc(MODES[h.mode]?.he || h.mode || "")}</span><span class="pill">${esc(DOMAINS[h.domain]?.he || h.domain || "")}</span><span class="timer ltr">${esc(h.date || "")}</span></div>
      <h2 dir="auto">${esc(h.question || name)}</h2></div>
      <div class="row">${h.question ? `<button class="btn" data-act="reask" data-q="${esc(h.question)}" data-m="${esc(h.mode || "debate")}" data-d="${esc(h.domain || "general")}">${I.refresh}שאל שוב</button>` : ""}<a class="btn ghost" href="#/runs">חזרה</a></div></div>
    <div class="viewer"><nav class="toc">${secs.map((s) => `<a href="javascript:void 0" data-act="scroll" data-v="${slug(s.title)}" class="ltr" style="text-align:start">${esc(s.title)}</a>`).join("")}</nav>
      <div>${intro.trim() ? `<div class="card doc-sec"><div class="prose ltr" style="text-align:start">${md(intro.replace(/^# .*\n/, ""))}</div></div>` : ""}
      ${secs.map((s) => big.test(s.title)
        ? `<details class="card doc-sec" id="${slug(s.title)}"><summary style="cursor:pointer"><b class="ltr">${esc(s.title)}</b> <span class="muted">(${Math.round(s.body.length / 1000)}K תווים)</span></summary><pre class="ltr" style="white-space:pre-wrap;font:12.5px/1.6 var(--mono);color:var(--text-2);margin-top:12px;text-align:start">${esc(s.body)}</pre></details>`
        : `<section class="card doc-sec" id="${slug(s.title)}"><h3 class="ltr" style="justify-content:flex-start">${/chair synthesis/i.test(s.title) ? `<span style="color:var(--gold)">${I.crown.replace("<svg", '<svg width="18" height="18"')}</span>` : ""}${esc(s.title)}</h3><div class="prose" dir="auto">${md(s.body, { shift: 1, sections: /synthesis/i.test(s.title) })}</div></section>`).join("")}
      </div></div>`;
}

// ------------------------------------------------------------------ roster and keys
const LIST_KEYS = ["COUNCIL_SEATS", ...Object.keys(DOMAINS).map((d) => `COUNCIL_SEATS_${d.toUpperCase()}`), "COUNCIL_SWARM_SEATS", "COUNCIL_REVIEW_SEATS"];
const PACK = [
  "claude_cli:sonnet", "claude_cli:opus", "openrouter:openai/gpt-5.5", "openrouter:openai/gpt-5-mini", "openrouter:moonshotai/kimi-k2.6",
  "openrouter:moonshotai/kimi-k2-thinking", "openrouter:z-ai/glm-5.1", "openrouter:z-ai/glm-5.3", "openrouter:z-ai/glm-4.7-flash",
  "openrouter:deepseek/deepseek-v4-pro", "openrouter:deepseek/deepseek-v4-flash", "openrouter:deepseek/deepseek-r1",
  "openrouter:nvidia/nemotron-3-super-120b-a12b", "openrouter:nvidia/nemotron-3-super-120b-a12b:free", "openrouter:nvidia/nemotron-3-ultra-550b-a55b",
  "openrouter:google/gemini-2.5-pro", "openrouter:qwen/qwen3-235b-a22b", "perplexity:sonar-pro", "gemini:gemini-2.5-pro", "ollama:llama3.1",
];
const parseList = (v) => (v || "").split(/[,\n]/).map((x) => x.trim()).filter((x) => x.includes(":"));
function providerReady(p) {
  const row = S.status?.providers?.find((x) => x.provider === p);
  return row ? row.ready : p === "mock";
}
function chipList(key) {
  const items = parseList(S.draft[key]);
  return `<div class="chips">${items.map((id, i) => {
    const s = seatFromId(id);
    return `<span class="seat-chip ${providerReady(s.provider) ? "" : "off"}" title="${providerReady(s.provider) ? "מוכן" : "חסר מפתח לספק הזה"}">${avatar(s, "sm")}<span>${esc(id)}</span>
      ${i > 0 ? `<button class="mv" data-act="mv" data-k="${key}" data-i="${i}" data-d="-1" title="הזז קדימה">▶</button>` : ""}
      ${i < items.length - 1 ? `<button class="mv" data-act="mv" data-k="${key}" data-i="${i}" data-d="1" title="הזז אחורה">◀</button>` : ""}
      <button class="x" data-act="rm" data-k="${key}" data-i="${i}" title="הסר">×</button></span>`;
  }).join("") || `<span class="ph">ריק. ${key === "COUNCIL_SEATS" ? "הוסף מושבים." : "משתמש בהרכב הראשי."}</span>`}</div>
  <div class="adder"><select class="select" id="prov-${key}">${(S.status?.providers || []).map((p) => `<option value="${esc(p.provider)}">${esc(p.provider)}${p.ready ? "" : " (חסר מפתח)"}</option>`).join("")}</select>
    <input class="input" id="model-${key}" list="dl-${key}" placeholder="model id או provider:model">
    <datalist id="dl-${key}">${(S.ui.models?.[key] || PACK).map((x) => `<option value="${esc(x)}">`).join("")}</datalist>
    <button class="btn sm" data-act="loadmodels" data-k="${key}" title="טען את רשימת המודלים מהספק">${I.refresh}מודלים</button>
    <button class="btn sm" data-act="add" data-k="${key}">${I.plus}הוסף</button></div>`;
}
async function viewRoster() {
  renderTop("הרכב ומפתחות", "נשמר בקובץ .env המקומי. מפתחות נכתבים אבל לעולם לא מוצגים");
  if (!S.settings) {
    $view().innerHTML = `<div class="empty"><span class="spin"></span></div>`;
    try { S.settings = await api("/api/settings"); } catch (e) { toast(e.message, true); return; }
  }
  if (!S.draft) S.draft = { ...S.settings.settings };
  const D = S.draft, st = S.status;
  const dirty = Object.keys(D).some((k) => (D[k] || "") !== (S.settings.settings[k] || ""));
  const r = st?.rosters || {};
  const domainCard = (d) => {
    const key = `COUNCIL_SEATS_${d.toUpperCase()}`, ck = `COUNCIL_CHAIR_${d.toUpperCase()}`;
    return `<div class="card r-card"><div class="rh"><h3>${DOMAINS[d].he}</h3><span class="src">${key}</span><div class="spacer"></div>
      ${D[key] ? `<button class="btn ghost sm" data-act="clearlist" data-k="${key}">חזור להרכב הראשי</button>` : `<button class="btn ghost sm" data-act="copyshared" data-k="${key}">הרכב נפרד</button>`}</div>
      <p class="hint">${D[key] ? "הרכב ייעודי לתחום הזה." : "משתמש בהרכב הראשי."} התפקידים לפי הסדר: ${esc((r[d]?.roles || []).map(roleHe).join(", "))}</p>
      ${D[key] ? chipList(key) : ""}
      <div class="field" style="margin-top:12px"><label>יושב ראש לתחום (ריק: היושב ראש הראשי)</label><input class="input ltr" data-set="${ck}" list="dl-chair" value="${esc(D[ck] || "")}" placeholder="${esc(D.COUNCIL_CHAIR || "first working seat")}"></div></div>`;
  };
  const keyCard = (k) => {
    const set = S.settings.secrets[k];
    return `<div class="key"><div class="kh">${I.key.replace("<svg", '<svg width="15" height="15"')}<b>${esc(k)}</b><div class="spacer"></div><span class="pill ${set ? "ok" : ""}">${set ? "מוגדר" : "חסר"}</span></div>
      <div class="kr"><input class="input" type="password" autocomplete="off" id="sec-${k}" placeholder="${set ? "החלף ערך" : "הדבק מפתח"}"><button class="btn sm" data-act="savekey" data-k="${k}">שמור</button></div></div>`;
  };
  const modelKeys = S.settings ? Object.keys(S.settings.secrets).filter((k) => !/TAVILY|EXA|FIRECRAWL|APIFY|COMPOSIO/.test(k)) : [];
  const scraperKeys = S.settings ? Object.keys(S.settings.secrets).filter((k) => /TAVILY|EXA|FIRECRAWL|APIFY|COMPOSIO/.test(k)) : [];
  $view().innerHTML = `
  <datalist id="dl-chair">${PACK.map((x) => `<option value="${esc(x)}">`).join("")}</datalist>
  <div class="stack">
    ${!S.settings.env_file ? `<div class="alert info">${I.info}<div><b>אין עדיין קובץ .env</b>השמירה הראשונה תיצור אותו. ההרכב שמוצג כרגע הוא ברירת המחדל המובנית.</div></div>` : ""}
    <div class="card r-card"><div class="rh"><h3>המועצה הראשית</h3><span class="src">COUNCIL_SEATS</span></div>
      <p class="hint">הסדר קובע את התפקיד של כל מושב. מפתח OpenRouter אחד מפעיל את OpenAI, Kimi, GLM, DeepSeek ו Nemotron. claude_cli רץ על המנוי שלך.</p>
      ${chipList("COUNCIL_SEATS")}
      <div class="field" style="margin-top:12px"><label>יושב ראש</label><input class="input ltr" data-set="COUNCIL_CHAIR" list="dl-chair" value="${esc(D.COUNCIL_CHAIR || "")}" placeholder="first working seat"></div></div>
    <div class="r-grid">${Object.keys(DOMAINS).map(domainCard).join("")}</div>
    <div class="r-grid">
      <div class="card r-card"><div class="rh"><h3>עובדי הנחיל</h3><span class="src">COUNCIL_SWARM_SEATS</span></div><p class="hint">מודלים זולים ומהירים לעבודת הרוחב. ריק: מושבי התחום.</p>${chipList("COUNCIL_SWARM_SEATS")}</div>
      <div class="card r-card"><div class="rh"><h3>Red team</h3><span class="src">COUNCIL_REVIEW_SEATS</span></div><p class="hint">מי תוקף את דוחות העובדים. ריק: מושבי התחום.</p>${chipList("COUNCIL_REVIEW_SEATS")}</div>
    </div>
    <div class="card r-card"><div class="rh"><h3>התנהגות</h3></div><div class="r-grid" style="margin-top:10px">
      <div class="stack">
        <label class="switch"><input type="checkbox" data-setb="COUNCIL_CROSS_EXAM" ${/^(1|true|yes|on)$/i.test(D.COUNCIL_CROSS_EXAM || "") ? "checked" : ""}><span class="track"></span><span>חקירה צולבת כברירת מחדל<small>גם בקריאות מ Claude Code</small></span></label>
        <label class="switch"><input type="checkbox" data-setb="COUNCIL_CLAIM_CHECK" ${!/^(0|false|no|off)$/i.test(D.COUNCIL_CLAIM_CHECK || "") ? "checked" : ""}><span class="track"></span><span>בדיקת מספרים מול הראיות<small>מסמן מספרים שלא מופיעים באף מקור</small></span></label>
        <label class="switch"><input type="checkbox" data-setb="COUNCIL_NEWS" ${!/^(0|false|no|off)$/i.test(D.COUNCIL_NEWS || "") ? "checked" : ""}><span class="track"></span><span>כותרות Google News<small>מניות, טווח ארוך ומוצר</small></span></label>
      </div>
      <div class="stack">
        <div class="field"><label>שפת המושבים</label><select class="select" data-set="COUNCIL_LANGUAGE">${["English", "Hebrew"].map((x) => `<option ${((D.COUNCIL_LANGUAGE || "English") === x) ? "selected" : ""}>${x}</option>`).join("")}</select></div>
        <div class="field"><label>EDGAR_USER_AGENT (שם ומייל, SEC מבקשים)</label><input class="input ltr" data-set="EDGAR_USER_AGENT" value="${esc(D.EDGAR_USER_AGENT || "")}" placeholder="Your Name you@email.com"></div>
        <div class="field"><label>סדר מנועי החיפוש</label><input class="input ltr" data-set="COUNCIL_SEARCH_PROVIDERS" value="${esc(D.COUNCIL_SEARCH_PROVIDERS || "")}" placeholder="tavily,exa,composio,ddg"></div>
      </div></div></div>
    <div class="card r-card"><div class="rh"><h3>מפתחות למודלים</h3></div><p class="hint">נשמרים ב .env המקומי. הממשק יודע רק אם מפתח מוגדר, הוא לעולם לא קורא אותו בחזרה.</p><div class="keys">${modelKeys.map(keyCard).join("")}</div></div>
    <div class="card r-card"><div class="rh"><h3>מפתחות לסקרפרים</h3></div><p class="hint">כולם אופציונליים. בלעדיהם המועצה משתמשת ב DuckDuckGo, yfinance, SEC EDGAR ו Google News.</p><div class="keys">${scraperKeys.map(keyCard).join("")}</div></div>
  </div>
  ${dirty ? `<div class="savebar">${I.info.replace("<svg", '<svg width="18" height="18" style="color:var(--gold)"')}<span>יש שינויים שלא נשמרו</span><div class="spacer"></div><button class="btn ghost" data-act="discard">בטל</button><button class="btn primary" data-act="saveroster">${I.check}שמור ל .env</button></div>` : ""}`;
}

// ------------------------------------------------------------------ doctor
function viewDoctor() {
  renderTop("בדיקת בריאות", "קריאה קטנה ואמיתית לכל מושב, כדי לגלות מפתח שגוי או שם מודל שהשתנה לפני ריצה ארוכה");
  const st = S.status;
  const job = S.ui.doctorJob ? S.jobs.get(S.ui.doctorJob) : null;
  const rows = job ? (job.model.result?.seats || job.model.doctor) : [];
  const res = job?.model.result;
  const allSeats = new Set();
  for (const r of Object.values(st?.rosters || {})) for (const s of [...r.seats, ...r.swarm, ...r.review, ...(r.chair ? [r.chair] : [])]) allSeats.add(s.seat + "|" + s.ready);
  const ready = [...allSeats].filter((x) => x.endsWith("|true")).length;
  const firstSearch = st?.search.find((x) => x.ready)?.name || "אין";
  const keys = st?.providers.filter((p) => p.ready && p.key).length || 0;
  const max = Math.max(1, ...rows.filter((r) => r.status === "ok").map((r) => r.seconds));
  $view().innerHTML = `
    <div class="stats">
      <div class="card stat"><div class="v">${ready}/${allSeats.size}</div><div class="l">מושבים עם מפתח</div></div>
      <div class="card stat"><div class="v">${keys}</div><div class="l">ספקים עם מפתח</div></div>
      <div class="card stat"><div class="v ltr" style="text-align:start">${esc(firstSearch)}</div><div class="l">מנוע חיפוש ראשון</div></div>
      <div class="card stat"><div class="v">${st?.scrapers.edgar ? "פעיל" : "כבוי"}</div><div class="l">SEC EDGAR${st && !st.scrapers.edgar_agent ? " · חסר User Agent" : ""}</div></div>
    </div>
    <div class="card pad"><div class="row"><div><h3>בדיקה חיה</h3><p class="hint" style="margin:0">כל בדיקה היא קריאה אמיתית. מושבי claude_cli נספרים במנוי.</p></div><div class="spacer"></div>
      <label class="switch"><input type="checkbox" id="dscr" ${S.ui.doctorScrapers ? "checked" : ""}><span class="track"></span><span>גם סקרפרים</span></label>
      <button class="btn primary" data-act="doctor" ${job?.status === "running" ? "disabled" : ""}>${job?.status === "running" ? '<span class="spin"></span>בודק…' : I.doctor + "הרץ בדיקה"}</button></div>
    ${rows.length ? `<table class="dtable" style="margin-top:16px"><thead><tr><th></th><th>מושב</th><th>מצב</th><th>זמן תגובה</th><th>פירוט</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td style="width:40px">${avatar(r.seat)}</td><td class="ltr mono" style="text-align:start">${esc(r.seat)}</td>
        <td><span class="pill ${r.status === "ok" ? "ok" : r.status === "FAIL" ? "bad" : ""}">${r.status === "ok" ? "עובד" : r.status === "FAIL" ? "נכשל" : "מדולג"}</span></td>
        <td>${r.status === "ok" ? `<div class="lat"><div class="bar"><i style="width:${Math.max(4, (r.seconds / max) * 100)}%"></i></div><span>${r.seconds.toFixed(1)}s</span></div>` : ""}</td>
        <td class="note">${esc(r.note)}</td></tr>`).join("")}</tbody></table>` : job?.status === "running" ? `<div class="empty"><span class="spin"></span><div>מתקשר לכל המושבים…</div></div>` : `<div class="empty">${I.doctor}<div>עוד לא הורצה בדיקה</div></div>`}
    ${res?.hints?.length ? `<div class="alert info" style="margin-top:14px">${I.info}<div><b>רמזים</b><span class="ltr" style="display:block;text-align:start">${res.hints.map(esc).join("<br>")}</span></div></div>` : ""}
    ${res?.scrapers?.length ? `<h3 style="margin:20px 0 8px">סקרפרים</h3><table class="dtable"><tbody>${res.scrapers.map((x) => `<tr><td class="ltr" style="text-align:start">${esc(x.name)}</td><td><span class="pill ${x.status === "ok" ? "ok" : x.status === "FAIL" ? "bad" : ""}">${x.status === "ok" ? "עובד" : x.status === "FAIL" ? "נכשל" : "מדולג"}</span></td><td class="note">${esc(x.note)}</td></tr>`).join("")}</tbody></table>` : ""}
    </div>
    <div class="card pad" style="margin-top:16px"><h3>שרשרת החיפוש והמקורות</h3><div class="row" style="margin-top:10px">
      ${(st?.search || []).map((x, i) => `<span class="pill ${x.ready ? "ok" : ""}">${i + 1}. ${esc(x.name)}${x.ready ? "" : " (אין מפתח)"}</span>`).join("")}
      <span class="pill ${st?.scrapers.news ? "ok" : ""}">Google News</span><span class="pill ${st?.scrapers.firecrawl ? "ok" : ""}">Firecrawl</span>
      <span class="pill ${st?.scrapers.apify ? "ok" : ""}">Apify</span><span class="pill ${st?.scrapers.composio ? "ok" : ""}">Composio</span></div></div>`;
  const d = document.getElementById("dscr");
  d.addEventListener("change", () => { S.ui.doctorScrapers = d.checked; });
}

// ------------------------------------------------------------------ actions
const ACT = {
  theme() {
    const cur = document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
    const next = cur === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("council-theme", next); } catch { /* ignore */ }
    render();
  },
  mode(el) { F.mode = el.dataset.v; saveForm(); viewNew(); },
  domain(el) { F.domain = el.dataset.v; saveForm(); viewNew(); },
  example(el) {
    const e = EXAMPLES[F.domain][+el.dataset.i];
    F.question = e.q; if (e.t) F.tickers = e.t; saveForm(); viewNew();
  },
  go,
  tab(el) { S.ui.tabs[el.dataset.id] = el.dataset.v; render(); },
  expand(el) { const id = el.dataset.id; S.ui.open.has(id) ? S.ui.open.delete(id) : S.ui.open.add(id); render(); },
  async cancel(el) { try { await api(`/api/run/${el.dataset.id}/cancel`, { json: {} }); toast("עוצר את הריצה"); } catch (e) { toast(e.message, true); } },
  async rerun(el) {
    const job = S.jobs.get(el.dataset.id);
    try { const j = await startJob({ mode: job.kind, ...job.params }); location.hash = `#/live/${j.id}`; } catch (e) { toast(e.message, true); }
  },
  reask(el) {
    F.question = el.dataset.q; F.mode = ["debate", "swarm", "deep"].includes(el.dataset.m) ? el.dataset.m : "debate"; F.domain = el.dataset.d in DOMAINS ? el.dataset.d : "general";
    saveForm(); location.hash = "#/new";
  },
  copy(el) { navigator.clipboard?.writeText(el.dataset.text).then(() => toast("הועתק"), () => toast("ההעתקה נכשלה", true)); },
  runsmode(el) { S.ui.runsMode = el.dataset.v; viewRuns(); },
  reloadruns() { S.runs = null; viewRuns(); },
  scroll(el) { document.getElementById(el.dataset.v)?.scrollIntoView({ behavior: "smooth", block: "start" }); },
  rm(el) { const k = el.dataset.k, list = parseList(S.draft[k]); list.splice(+el.dataset.i, 1); S.draft[k] = list.join(","); viewRoster(); },
  mv(el) {
    const k = el.dataset.k, list = parseList(S.draft[k]), i = +el.dataset.i, j = i + +el.dataset.d;
    [list[i], list[j]] = [list[j], list[i]]; S.draft[k] = list.join(","); viewRoster();
  },
  add(el) {
    const k = el.dataset.k;
    const prov = document.getElementById(`prov-${k}`).value;
    let model = document.getElementById(`model-${k}`).value.trim();
    if (!model) { toast("צריך model id", true); return; }
    const id = model.includes(":") && !model.startsWith(prov + "/") && /^[a-z_]+:/.test(model) ? model : `${prov}:${model}`;
    const list = parseList(S.draft[k]);
    if (list.includes(id)) { toast("המושב כבר קיים", true); return; }
    list.push(id); S.draft[k] = list.join(","); viewRoster();
  },
  async loadmodels(el) {
    const k = el.dataset.k, prov = document.getElementById(`prov-${k}`).value;
    el.disabled = true;
    try {
      const r = await api(`/api/models?provider=${encodeURIComponent(prov)}`);
      S.ui.models = S.ui.models || {}; S.ui.models[k] = r.models;
      toast(`${r.models.length} מודלים נטענו מ ${prov}`); viewRoster();
      document.getElementById(`prov-${k}`).value = prov; document.getElementById(`model-${k}`).focus();
    } catch (e) { toast(e.message, true); el.disabled = false; }
  },
  copyshared(el) { S.draft[el.dataset.k] = S.draft.COUNCIL_SEATS || (S.status?.rosters?.general?.seats || []).map((s) => s.seat).join(","); viewRoster(); },
  clearlist(el) { S.draft[el.dataset.k] = ""; viewRoster(); },
  discard() { S.draft = { ...S.settings.settings }; viewRoster(); },
  async saveroster() {
    const changed = {};
    for (const [k, v] of Object.entries(S.draft)) if ((v || "") !== (S.settings.settings[k] || "")) changed[k] = v || "";
    try {
      await api("/api/settings", { json: { settings: changed } });
      S.settings = await api("/api/settings"); S.draft = { ...S.settings.settings };
      await loadStatus(); toast("נשמר ל .env"); render();
    } catch (e) { toast(e.message, true); }
  },
  async savekey(el) {
    const k = el.dataset.k, inp = document.getElementById(`sec-${k}`);
    if (!inp.value.trim()) { toast("הדבק ערך קודם", true); return; }
    try {
      await api("/api/settings", { json: { secrets: { [k]: inp.value.trim() } } });
      inp.value = "";
      S.settings = await api("/api/settings"); await loadStatus(); toast(`${k} נשמר`); viewRoster();
    } catch (e) { toast(e.message, true); }
  },
  async doctor() {
    try {
      const job = await startJob({ mode: "doctor", scrapers: S.ui.doctorScrapers });
      S.ui.doctorJob = job.id; viewDoctor();
    } catch (e) { toast(e.message, true); }
  },
};

document.addEventListener("click", (e) => {
  const cite = e.target.closest(".cite");
  if (cite) {
    const r = route();
    if (r.name === "live") {
      S.ui.tabs[r.arg] = "evidence"; S.ui.open.add("ev-" + cite.dataset.cite); S.ui.evFilter = ""; render();
      const el = document.getElementById("ev-" + cite.dataset.cite);
      if (el) { el.scrollIntoView({ behavior: "smooth", block: "center" }); el.classList.add("flash"); } else toast("המקור הזה לא בחבילה המשותפת (בנחיל לכל עובד יש מקורות משלו)");
    } else {
      const sec = [...document.querySelectorAll(".doc-sec")].find((x) => /evidence pack/i.test(x.id));
      if (sec) { sec.open = true; sec.scrollIntoView({ behavior: "smooth" }); }
    }
    return;
  }
  const el = e.target.closest("[data-act]");
  if (el && ACT[el.dataset.act]) { e.preventDefault(); ACT[el.dataset.act](el); }
});
document.addEventListener("toggle", (e) => {
  const id = e.target.dataset?.tog;
  if (id) e.target.open ? S.ui.open.add(id) : S.ui.open.delete(id);
}, true);
document.addEventListener("input", (e) => {
  const t = e.target;
  if (t.dataset.in) {
    F[t.dataset.in] = t.type === "checkbox" ? t.checked : +t.value;
    saveForm();
    if (t.type === "range") { t.nextElementSibling.textContent = t.value; const est = document.querySelector(".estimate"); if (est) { const x = estimate(); est.innerHTML = `${I.scale}<span>בערך <b>${x.calls}</b> קריאות למודלים, <b>${x.seats}</b> מושבים</span>`; } }
    else viewNew();
  }
  if (t.dataset.set) { S.draft[t.dataset.set] = t.value; if (t.tagName === "SELECT") viewRoster(); else if (!document.querySelector(".savebar")) viewRosterKeepFocus(t); }
  if (t.dataset.setb) { S.draft[t.dataset.setb] = t.checked ? "1" : "0"; viewRoster(); }
});
function viewRosterKeepFocus(t) {
  const key = t.dataset.set, pos = t.selectionStart;
  viewRoster().then(() => { const n = document.querySelector(`[data-set="${key}"]`); if (n) { n.focus(); n.setSelectionRange(pos, pos); } });
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.id?.startsWith("model-")) { e.preventDefault(); ACT.add({ dataset: { k: e.target.id.slice(6) } }); }
});
setInterval(() => {
  for (const el of document.querySelectorAll("[data-since]")) el.textContent = fmtTime(Date.now() / 1000 - +el.dataset.since);
}, 1000);
window.addEventListener("hashchange", () => { window.scrollTo(0, 0); render(); });

// ------------------------------------------------------------------ boot
(async function boot() {
  renderSide();
  await loadStatus();
  try { for (const s of await api("/api/jobs")) ensureJob(s); } catch { /* server just started */ }
  render();
})();
