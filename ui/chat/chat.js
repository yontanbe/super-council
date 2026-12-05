// Super Council chat page. Plain ES modules, no build step.
// One model picked: a direct streaming chat. Several: a council run.
import { md, esc } from "/ui/md.js";
import { STR, TPL_HE, FIELD_HE } from "./i18n.js";

// ------------------------------------------------------------------ icons
const svg = (d, extra = "") => `<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${d}</svg>`;
const I = {
  logo: svg('<circle cx="12" cy="12" r="3"/><circle cx="12" cy="4" r="1.6"/><circle cx="19" cy="8" r="1.6"/><circle cx="19" cy="16" r="1.6"/><circle cx="12" cy="20" r="1.6"/><circle cx="5" cy="16" r="1.6"/><circle cx="5" cy="8" r="1.6"/>'),
  side: svg('<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>'),
  edit: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"/>'),
  plus: svg('<path d="M12 5v14M5 12h14"/>'),
  search: svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>'),
  trash: svg('<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>'),
  chev: svg('<path d="m6 9 6 6 6-6"/>'),
  check: svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>', 'stroke-width="2.6"'),
  x: svg('<path d="M6 6l12 12M18 6 6 18"/>'),
  up: svg('<path d="M12 19V5M5 12l7-7 7 7"/>', 'stroke-width="2.4"'),
  stop: svg('<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/>'),
  globe: svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/>'),
  copy: svg('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8"/>'),
  users: svg('<circle cx="9" cy="8" r="3.2"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 4.8a3.2 3.2 0 0 1 0 6.4M21 20a6 6 0 0 0-3.5-5.4"/>'),
  grid: svg('<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>'),
  key: svg('<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M17 6l3 3"/>'),
  pulse: svg('<path d="M3 12h4l2.5-7 5 14 2.5-7h4"/>'),
  term: svg('<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="m7 9 3 3-3 3M13 15h4"/>'),
  sun: svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'),
  lang: svg('<path d="M4 5h9M8.5 3v2M6 5c0 4 3 7 7 8M11 5c-1 4-4 7-7 8"/><path d="m13 21 4-9 4 9M14.5 18h5"/>'),
  crown: svg('<path d="M3 8.5l4.5 4L12 5l4.5 7.5 4.5-4-2 10H5l-2-10z"/>'),
  down: svg('<path d="M12 5v14M5 12l7 7 7-7"/>'),
  doc: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5z"/><path d="M14 3v5h5"/>'),
  bulb: svg('<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"/>'),
  chart: svg('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'),
  wallet: svg('<rect x="3" y="6" width="18" height="14" rx="2.5"/><path d="M16 13h2M3 10h18"/>'),
  alert: svg('<path d="M12 3 2.5 20h19L12 3z"/><path d="M12 10v4.5M12 17.5h.01"/>'),
  bot: svg('<rect x="5" y="8" width="14" height="11" rx="3"/><path d="M12 4v4M9 13h.01M15 13h.01"/>'),
  plug: svg('<path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0V7zM12 17v5"/>'),
  ext: svg('<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>'),
  refresh: svg('<path d="M20 11a8 8 0 0 0-14.7-4.4L4 8M4 4v4h4M4 13a8 8 0 0 0 14.7 4.4L20 16M20 20v-4h-4"/>'),
};
const TPL_ICON = { idea: I.bulb, position: I.chart, personal: I.wallet, viral: I.alert, aijob: I.bot };

// ------------------------------------------------------------------ state
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const S = {
  lang: store.get("chat-lang", (navigator.language || "").startsWith("he") ? "he" : "en"),
  theme: store.get("chat-theme", "system"),
  catalog: null, models: new Map(), extra: [], templates: [],
  convs: [], conv: null, picked: [], chair: "",
  opts: Object.assign({ search: "off", mode: "debate", cross: true }, store.get("chat-opts", {})),
  live: new Map(), // message id -> live state of its job
  ui: { picker: false, q: "", open: new Set(), tabs: {}, filter: "", renaming: "", tpl: null, tplInputs: {}, sidebar: store.get("chat-sidebar", true),
    conn: false, keyDraft: {}, codeDraft: {} },
  conns: null, // { subscriptions, apis } from /api/connections
};
const T = () => STR[S.lang];
const $ = (id) => document.getElementById(id);

async function api(path, opts = {}) {
  const init = { headers: { "X-Council": "1" }, ...opts };
  if (opts.json !== undefined) { init.method = init.method || "POST"; init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.json); }
  const r = await fetch(path, init);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}
function toast(msg) {
  const t = $("toast"); t.textContent = msg; t.classList.add("on");
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove("on"), 2600);
}

// ------------------------------------------------------------------ models
const FAM = {
  claude: ["#d97757", "C"], openai: ["#10a37f", "O"], kimi: ["#6b5cf6", "K"], glm: ["#2563eb", "Z"], deepseek: ["#4d6bfe", "D"],
  nvidia: ["#76b900", "N"], google: ["#1a73e8", "G"], qwen: ["#7c3aed", "Q"], xai: ["#3f3f46", "X"], meta: ["#0866ff", "L"],
  mistral: ["#fa520f", "M"], perplexity: ["#1fb8cd", "P"], cursor: ["#1f2937", "Cu"],
};
const CONN_FAM = { claude: "claude", codex: "openai", gemini: "google", cursor: "cursor" };
function viaOf(provider) { const m = (S.catalog?.models || []).find((x) => x.provider === provider); return m ? m.via : ""; }
function modelOf(id) {
  if (S.models.has(id)) return S.models.get(id);
  const i = id.indexOf(":"), provider = id.slice(0, i), model = id.slice(i + 1);
  const tail = model.split("/").pop();
  return { id, provider, model, name: tail || id, family: "other", via: viaOf(provider), ready: true };
}
function avatar(id, cls = "") {
  const m = modelOf(id), f = FAM[m.family];
  const color = f ? f[0] : `hsl(${[...m.name].reduce((a, c) => a + c.charCodeAt(0), 0) % 360} 45% 50%)`;
  const letter = f ? f[1] : (m.name[0] || "?").toUpperCase();
  return `<span class="av ${cls}" style="--c:${color}" title="${esc(m.name)}">${esc(letter)}</span>`;
}
function stack(ids, max = 4) {
  const shown = ids.slice(0, max).map((id) => avatar(id)).join("");
  return `<span class="stack">${shown}${ids.length > max ? `<span class="av more">+${ids.length - max}</span>` : ""}</span>`;
}
const nameOf = (id) => modelOf(id).name;

// ------------------------------------------------------------------ theme and language
function applyLang() {
  document.documentElement.lang = S.lang;
  document.documentElement.dir = S.lang === "he" ? "rtl" : "ltr";
}
function applyTheme() {
  if (S.theme === "system") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = S.theme;
}

// ------------------------------------------------------------------ sidebar
function groupConvs(list) {
  const now = new Date(), start = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime() / 1000;
  const g = { today: [], yesterday: [], week: [], older: [] };
  for (const c of list) {
    if (c.updated >= start) g.today.push(c);
    else if (c.updated >= start - 86400) g.yesterday.push(c);
    else if (c.updated >= start - 7 * 86400) g.week.push(c);
    else g.older.push(c);
  }
  return g;
}
function renderSidebar() {
  const t = T(), cur = S.conv?.id;
  const f = S.ui.filter.trim().toLowerCase();
  const list = S.convs.filter((c) => !f || (c.title || "").toLowerCase().includes(f));
  const g = groupConvs(list);
  const item = (c) => S.ui.renaming === c.id
    ? `<div class="conv on"><input id="ren" value="${esc(c.title)}" aria-label="${esc(t.rename)}"></div>`
    : `<div class="conv ${c.id === cur ? "on" : ""}"><a href="#/c/${c.id}" dir="auto">${esc(c.title || t.newChat)}</a>
        <span class="acts"><button data-act="rename" data-id="${c.id}" title="${esc(t.rename)}">${I.edit}</button><button data-act="delete" data-id="${c.id}" title="${esc(t.del)}">${I.trash}</button></span></div>`;
  const sec = (k) => (g[k].length ? `<h6>${t[k]}</h6>${g[k].map(item).join("")}` : "");
  const themeLabel = { system: t.system, light: t.light, dark: t.dark }[S.theme];
  $("sb").innerHTML = `
    <div class="sb-top"><a class="brand" href="#/"><span class="logo">${I.logo}</span><span>${S.lang === "he" ? "מועצת העל" : "Super Council"}</span></a>
      <button class="ib" data-act="sidebar" title="Sidebar">${I.side}</button></div>
    <button class="new" data-act="new">${I.edit}<span>${t.newChat}</span><span class="k">Ctrl ⇧ O</span></button>
    <div class="sb-search">${I.search}<input id="filter" placeholder="${esc(t.search)}" value="${esc(S.ui.filter)}"></div>
    <nav class="convs">${list.length ? ["today", "yesterday", "week", "older"].map(sec).join("") : `<div class="empty-list">${t.noChats}</div>`}</nav>
    <div class="sb-foot">
      <button data-act="conns">${I.plug}<span>${t.connections}</span>${connDots()}</button>
      <a href="/console#/roster">${I.key}<span>${t.settings}</span></a>
      <a href="/console#/doctor">${I.pulse}<span>${t.health}</span></a>
      <a href="/console#/">${I.term}<span>${t.console}</span></a>
      <div class="row2"><button data-act="lang">${I.lang}<span>${t.lang}</span></button><button data-act="theme">${I.sun}<span>${themeLabel}</span></button></div>
    </div>`;
  const fl = $("filter");
  fl.addEventListener("input", () => { S.ui.filter = fl.value; const p = fl.selectionStart; renderSidebar(); const n = $("filter"); n.focus(); n.setSelectionRange(p, p); });
  const ren = $("ren");
  if (ren) {
    ren.focus(); ren.select();
    ren.addEventListener("keydown", async (e) => {
      if (e.key === "Escape") { S.ui.renaming = ""; renderSidebar(); }
      if (e.key === "Enter") { await saveRename(S.ui.renaming, ren.value); }
    });
    ren.addEventListener("blur", () => saveRename(S.ui.renaming, ren.value));
  }
}
async function saveRename(id, title) {
  if (!id || S.ui.renaming !== id) return;
  S.ui.renaming = "";
  title = title.trim();
  if (title) {
    try { await api(`/api/conversations/${id}`, { method: "PATCH", json: { title } }); if (S.conv?.id === id) S.conv.title = title; } catch (e) { toast(e.message); }
  }
  await loadConvs();
}
async function loadConvs() { try { S.convs = await api("/api/conversations"); } catch { S.convs = []; } renderSidebar(); }

// ------------------------------------------------------------------ top bar and model picker
function pickerLabel() {
  const t = T(), p = S.picked;
  if (!p.length) return `<span class="lbl">${t.pickModels}</span>`;
  if (p.length === 1) return `${avatar(p[0])}<span class="lbl">${esc(nameOf(p[0]))}</span>`;
  return `${stack(p)}<span class="lbl">${esc(t.councilOf(p.length))}</span>`;
}
function renderTop() {
  $("top").innerHTML = `
    <button class="ib" data-act="sidebar" title="Sidebar" style="${S.ui.sidebar && innerWidth > 860 ? "display:none" : ""}">${I.side}</button>
    <button class="picker-btn ${S.ui.picker ? "open" : ""}" data-act="picker" aria-haspopup="dialog" aria-expanded="${S.ui.picker}">${pickerLabel()}<span class="chev">${I.chev}</span></button>
    <span class="grow"></span>
    <button class="ib" data-act="new" title="${esc(T().newChat)}">${I.edit}</button>
    ${S.ui.picker ? pickerHtml() : ""}`;
  if (S.ui.picker) {
    const q = $("mq");
    q.addEventListener("input", () => { S.ui.q = q.value; const p = q.selectionStart; renderTop(); const n = $("mq"); n.focus(); n.setSelectionRange(p, p); });
    if (!renderTop._focused) { q.focus(); renderTop._focused = true; }
  } else renderTop._focused = false;
}
function pickerHtml() {
  const t = T(), q = S.ui.q.trim().toLowerCase();
  const match = (m) => !q || `${m.name} ${m.id} ${m.family}`.toLowerCase().includes(q);
  const row = (m) => {
    const sel = S.picked.includes(m.id), chair = S.picked.length > 1 && sel && (S.chair || S.picked[0]) === m.id;
    return `<div class="mrow ${sel ? "sel" : ""} ${m.ready ? "" : "off"}" data-act="toggle" data-id="${esc(m.id)}" role="option" aria-selected="${sel}">
      <span class="cb">${I.check}</span>${avatar(m.id, "lg")}
      <span style="min-width:0"><div class="nm">${esc(m.name)}${m.new ? `<span class="tag isnew">${t.isNew}</span>` : ""}</div><div class="id" title="${esc(m.id)}">${metaOf(m)}${esc(m.id)}</div></span>
      <span class="side">${chair ? `<span class="tag chair">${t.chair}</span>` : sel && S.picked.length > 1 ? `<button class="mini" data-act="chair" data-id="${esc(m.id)}">${t.setChair}</button>` : ""}
        <button class="mini" data-act="only" data-id="${esc(m.id)}">${t.only}</button>
        ${m.via && m.via !== "mock" ? `<span class="tag via ${m.via}">${esc(t.via[m.via] || m.via)}</span>` : ""}
        ${m.ready ? "" : `<span class="tag bad">${esc(notReady(m))}</span>`}</span></div>`;
  };
  const groups = (S.catalog?.groups || []).map((g) => ({ label: g.label, newest: g.newest, models: g.models.filter(match) })).filter((g) => g.models.length);
  const extra = S.extra.filter(match).slice(0, 150);
  const presets = (S.catalog?.presets || []).filter((p) => p.seats.length);
  const pname = { newest: t.presetNewest, mine: t.presetMine, council: t.presetCouncil, stock: t.presetStock, fast: t.presetFast };
  const same = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
  const providers = [...new Set((S.catalog?.models || []).map((m) => m.provider))].filter((p) => p !== "mock" && p !== "claude_cli");
  return `<div class="pop" role="dialog" aria-label="${esc(t.pickModels)}">
    <div class="ph"><div class="srch">${I.search}<input id="mq" placeholder="${esc(t.searchModels)}" value="${esc(S.ui.q)}" autocomplete="off"></div>
      <div class="presets">${presets.map((p) => `<button class="chip ${same(p.seats, S.picked) ? "on" : ""}" data-act="preset" data-key="${p.key}">${I.users}${esc(pname[p.key] || p.key)}<span class="n">${p.seats.length}</span></button>`).join("")}</div></div>
    <div class="pb" role="listbox" aria-multiselectable="true">
      ${groups.map((g) => `<h6>${esc(g.label)}${g.newest ? `<span class="newest">${esc(t.newestIs(g.newest.name, monthOf(g.newest.created)))}</span>` : ""}</h6>${g.models.map(row).join("")}`).join("")}
      ${extraGroups(extra).map((g) => `<h6>${esc(g.label)}</h6>${g.models.map(row).join("")}`).join("")}
    </div>
    <div class="pf"><div class="row"><span class="note">${S.picked.length ? esc(t.selected(S.picked.length)) : esc(t.chooseOne)}</span><button class="btn sm" data-act="conns">${I.plug}${t.connectAccounts}</button><button class="btn pri sm" data-act="picker">${t.done}</button></div>
      <div class="more">${t.loadMore}<select id="prov">${providers.map((p) => `<option ${p === "openrouter" ? "selected" : ""}>${esc(p)}</option>`).join("")}</select><button class="btn sm" data-act="loadmore">${t.load}</button><button class="ib sm" data-act="refreshcat" title="${esc(t.refreshList)}">${I.refresh}</button></div></div>
  </div>`;
}
function monthOf(ts) {
  if (!ts) return "";
  try { return new Date(ts * 1000).toLocaleDateString(S.lang === "he" ? "he-IL" : "en-US", { month: "short", year: "numeric" }); } catch { return ""; }
}
function metaOf(m) {
  // Isolated runs so a Hebrew month and an LTR price never swap places.
  const bits = [];
  if (m.created) bits.push(`<bdi>${esc(monthOf(m.created))}</bdi>`);
  if (m.price_in != null && m.price_out != null) bits.push(`<bdi dir="ltr" title="${esc(T().pricePer)}">$${+m.price_in.toFixed(2)} / $${+m.price_out.toFixed(2)}</bdi>`);
  return bits.length ? `<span class="meta">${bits.join(" · ")} · </span>` : "";
}
// Live OpenRouter ids grouped by the lab that published them, newest first (the server sorts).
const OWNER = { openai: "openai", anthropic: "claude", google: "google", moonshotai: "kimi", "z-ai": "glm", deepseek: "deepseek",
  qwen: "qwen", "x-ai": "xai", nvidia: "nvidia", mistralai: "mistral", "meta-llama": "meta", perplexity: "perplexity" };
function extraGroups(extra) {
  if (!extra.length) return [];
  const labels = Object.fromEntries((S.catalog?.groups || []).map((g) => [g.family, g.label]));
  const by = new Map();
  for (const m of extra) {
    const fam = OWNER[(m.model.split("/")[0] || "").toLowerCase()] || "other";
    const key = `${S.extraFrom} · ${labels[fam] || T().others}`;
    if (!by.has(key)) by.set(key, []);
    by.get(key).push(m);
  }
  return [...by].map(([label, models]) => ({ label, models }));
}
function notReady(m) {
  const t = T(), r = m.reason || "";
  if (/signed in/.test(r)) return t.signedOut;
  if (/not installed/.test(r)) return t.notInstalled;
  return t.missingKey;
}
function setPicked(ids) {
  S.picked = ids;
  if (!ids.includes(S.chair)) S.chair = "";
  store.set("chat-picked", ids);
  if (S.conv) api(`/api/conversations/${S.conv.id}`, { method: "PATCH", json: { models: ids } }).catch(() => {});
  renderTop(); renderComposer();
}

// ------------------------------------------------------------------ live jobs
function newLive(jobId, kind) {
  return { jobId, kind, status: "running", text: "", seats: {}, order: [], chair: "", stage: null, rounds: {}, cross: [], plan: [],
    reports: {}, evidence: null, result: null, error: null, created: Date.now() / 1000, writing: false, attached: false };
}
function reduce(L, ev) {
  switch (ev.type) {
    case "phase":
      if (ev.name === "round") { L.stage = { name: "round", round: ev.round, total: ev.total }; for (const id of L.order) if (L.seats[id].state !== "fail") L.seats[id].state = "thinking"; }
      else L.stage = { name: ev.name };
      if (ev.name === "chair") for (const id of L.order) if (L.seats[id].state === "thinking") L.seats[id].state = "ok";
      break;
    case "stage": L.stage = { name: ev.name }; break;
    case "roster":
      L.seats = {}; L.order = []; L.chair = ev.chair; L.mode = ev.mode;
      for (const s of ev.seats) { L.seats[s.seat] = { id: s.seat, role: ev.roles ? ev.roles[s.seat] : "", state: "idle", conf: [], done: 0, tasks: 0 }; L.order.push(s.seat); }
      if (ev.mode === "debate") { L.rounds = {}; L.cross = []; }
      break;
    case "plan": L.plan = ev.subqs; for (const p of ev.subqs) if (L.seats[p.seat]) { L.seats[p.seat].tasks++; L.seats[p.seat].state = "thinking"; } break;
    case "turn": {
      const t = ev.turn, s = L.seats[t.seat];
      if (t.phase === "answer") { (L.rounds[t.round] = L.rounds[t.round] || []).push(t); if (s) { s.state = t.ok ? "ok" : "fail"; s.conf[t.round - 1] = t.confidence; } }
      else if (t.phase === "question" || t.phase === "reply") L.cross.push(t);
      else if (t.phase === "report") { L.reports[t.topic] = t; if (s) { s.done++; s.state = !t.ok ? "fail" : s.done >= s.tasks ? "ok" : "thinking"; } }
      break;
    }
    case "evidence": L.evidence = { blocks: ev.blocks, chars: ev.chars }; break;
    case "evidence_add": L.evidence = { blocks: [...(L.evidence?.blocks || []), ...ev.blocks], chars: (L.evidence?.chars || 0) + ev.chars }; break;
    case "chat_start": L.writing = true; L.stage = { name: "writing" }; break;
    case "delta": L.text += ev.text; break;
    case "result": L.status = "done"; L.result = ev.result; L.stage = null; for (const id of L.order) if (L.seats[id].state === "thinking") L.seats[id].state = "ok"; break;
    case "error": L.status = "error"; L.error = ev.msg; break;
    case "cancelled": L.status = "stopped"; break;
  }
}
async function attach(jobId, mid) {
  let L = S.live.get(mid);
  if (L?.attached) return L;
  let snap;
  try { snap = await api(`/api/run/${jobId}`); } catch { return null; }
  L = newLive(jobId, snap.kind); L.created = snap.created; L.attached = true;
  for (const ev of snap.events_list) reduce(L, ev);
  S.live.set(mid, L);
  if (snap.status === "running") {
    const es = new EventSource(`/api/run/${jobId}/events?from=${snap.events_list.length}`);
    L.es = es;
    es.onmessage = (e) => {
      const ev = JSON.parse(e.data);
      reduce(L, ev);
      scheduleMsg(mid);
      if (ev.type === "result" || ev.type === "error" || ev.type === "cancelled") finish(mid);
    };
    es.addEventListener("end", () => { es.close(); });
    es.onerror = () => { if (L.status !== "running") es.close(); };
  }
  return L;
}
async function finish(mid) {
  const L = S.live.get(mid); if (L?.es) { L.es.close(); L.es = null; }
  if (!S.conv) return;
  try {
    const conv = await api(`/api/conversations/${S.conv.id}`);
    if (S.conv && conv.id === S.conv.id) { S.conv = conv; updateMsg(mid); renderComposer(); }
  } catch { /* deleted */ }
  loadConvs();
}
const pending = new Set();
function scheduleMsg(mid) {
  pending.add(mid);
  if (scheduleMsg._raf) return;
  scheduleMsg._raf = requestAnimationFrame(() => { scheduleMsg._raf = 0; for (const m of pending) updateMsg(m); pending.clear(); });
}
const running = () => [...S.live.values()].some((L) => L.status === "running" && S.conv && S.conv.messages.some((m) => S.live.get(m.id) === L));

// ------------------------------------------------------------------ messages
function userHtml(m) {
  const tpl = m.template ? `<div class="tpl">${TPL_ICON[m.template] || ""}${esc(tplTitle(m.template))}</div>` : "";
  return `<div class="u" id="m-${m.id}"><div class="bub" dir="auto">${tpl}${esc(m.content)}</div></div>`;
}
function stageText(st, L) {
  const t = T().stage;
  if (!st) return T().thinking;
  if (st.name === "round") return t.round(st.round, st.total);
  if (st.name === "writing") return T().writing;
  return t[st.name] || st.name;
}
function seatChips(L, compact = false) {
  return L.order.map((id) => {
    const s = L.seats[id], c = s.conf.filter((v) => v != null).pop();
    const icon = s.state === "thinking" ? '<span class="spin"></span>' : s.state === "ok" ? I.check : s.state === "fail" ? I.x : "";
    return `<span class="seat ${s.state} ${id === L.chair ? "chair" : ""}" title="${esc(s.role || "")}">${avatar(id, "sm")}<span>${esc(nameOf(id))}</span>${compact ? "" : `<span class="s">${icon}</span>`}${c != null ? `<span class="cf">${c}/10</span>` : ""}</span>`;
  }).join("");
}
const CURSOR = "\u2063\u2063cur\u2063";
function withCursor(text) {
  // put the blinking cursor right after the last word, inside the last block
  const html = md(text + CURSOR, { sections: false });
  return html.includes(CURSOR) ? html.replace(CURSOR, '<span class="cursor"></span>') : html + '<span class="cursor"></span>';
}
function chatHtml(m, L) {
  const t = T(), seat = (m.models || [])[0] || "";
  const status = L?.status || m.status || "done";
  const text = (L && (L.text || status === "running")) ? L.text : m.content || "";
  const live = status === "running";
  let body;
  if (live && !text) body = L?.stage?.name === "evidence" ? `<div class="note" style="display:flex;gap:8px;align-items:center"><span class="spin"></span>${t.searching}</div>` : `<span class="dots"><i></i><i></i><i></i></span>`;
  else body = `<div class="prose" dir="auto">${live ? withCursor(text) : md(text, { sections: false })}</div>`;
  const err = status === "error" ? `<div class="err">${esc(t.failed)}: ${esc(L?.error || m.error || "")}</div>` : "";
  const stopped = status === "stopped" ? `<div class="note">${t.stopped}</div>` : "";
  const srcs = m.sources?.length || L?.evidence?.blocks?.length || 0;
  const openSrc = S.ui.open.has("src:" + m.id);
  const evBlocks = L?.evidence?.blocks || null;
  return `<div class="a" id="m-${m.id}"><div class="who">${avatar(seat, "lg")}<b>${esc(nameOf(seat))}</b></div>${body}${err}${stopped}
    ${!live ? `<div class="acts"><button data-act="copy" data-id="${m.id}" title="${esc(t.copy)}">${I.copy}</button>
      ${srcs ? `<button data-act="srcs" data-id="${m.id}">${I.globe}${t.sources} ${srcs}</button>` : ""}
      ${status === "done" ? `<button data-act="askcouncil" data-id="${m.id}">${I.users}${t.askCouncil}</button>` : ""}</div>` : ""}
    ${openSrc ? `<div class="srcs">${(evBlocks || m.sources || []).map((b) => `<details id="src-${m.id}-${esc(b.id)}"><summary><span class="sid">[${esc(b.id)}]</span><span class="st">${esc(b.title)}</span></summary>${b.body ? `<pre>${esc(b.body)}</pre>` : ""}</details>`).join("")}</div>` : ""}</div>`;
}
function councilHtml(m, L) {
  const t = T(), status = L?.status || m.status || "done", live = status === "running";
  const models = m.models?.length ? m.models : (L?.order || []);
  const modeName = { debate: t.debate, swarm: t.swarm, deep: t.deepMode }[m.mode] || t.council;
  const verdict = live ? "" : (m.content || (L?.result ? (L.result.mode === "deep" ? L.result.debate?.synthesis : L.result.synthesis) : "") || "");
  const unv = m.unverified || (L?.result ? (L.result.debate || L.result).unverified : []) || [];
  const el = L ? Math.max(0, Math.round((live ? Date.now() / 1000 : L.created) - L.created)) : 0;
  const open = S.ui.open.has("council:" + m.id);
  const head = `<div class="ch">${stack(models)}<span class="t">${esc(t.councilOf(models.length))}</span><span class="meta">· ${esc(modeName)}</span><span class="sp"></span>
    ${live ? `<span class="meta" data-since="${L?.created || ""}">${el}s</span>` : status === "error" ? `<span class="meta" style="color:var(--bad)">${t.failed}</span>` : status === "stopped" ? `<span class="meta">${t.stopped}</span>` : ""}</div>`;
  const progress = live ? `<div class="stage"><span class="spin"></span><span>${esc(stageText(L?.stage, L))}</span></div><div class="seatgrid">${L ? seatChips(L) : ""}</div>` : "";
  const done = !live && verdict ? `${L?.order?.length ? `<div class="seatgrid" style="padding-top:12px;padding-bottom:0">${seatChips(L, true)}</div>` : ""}
    <div class="verdict prose" dir="auto">${md(verdict, { sections: true })}</div>
    ${unv.length ? `<div class="nums"><b>${t.unverified}</b>${t.unverifiedHint}<div class="l">${unv.map((u) => `<span>${esc(u)}</span>`).join("")}</div></div>` : ""}` : "";
  const err = status === "error" ? `<div class="verdict"><div class="err">${esc(L?.error || m.error || t.error)}</div></div>` : "";
  const foot = !live ? `<div class="cf-row acts">${verdict ? `<button data-act="copy" data-id="${m.id}">${I.copy}${t.copy}</button>` : ""}
      <button data-act="council" data-id="${m.id}">${I.users}${open ? t.hideCouncil : t.showCouncil}</button>
      ${m.job_id ? `<a class="btn sm" style="margin-inline-start:auto" href="/console#/live/${esc(m.job_id)}" target="_blank" rel="noopener">${I.term}${t.openConsole}</a>` : ""}</div>` : "";
  return `<div class="a" id="m-${m.id}"><div class="council">${head}${progress}${done}${err}${foot}${open && !live ? detailsHtml(m, L) : ""}</div></div>`;
}
function detailsHtml(m, L) {
  const t = T();
  if (!L) return `<div class="details"><div class="tabbody"><span class="note" style="display:flex;gap:8px;align-items:center"><span class="spin"></span></span></div></div>`;
  if (L.missing) return `<div class="details"><div class="tabbody"><span class="note">${t.detailsGone}</span>${m.saved ? `<a href="/console#/runs/${encodeURIComponent(m.saved)}" target="_blank" rel="noopener">${esc(m.saved)}</a>` : ""}</div></div>`;
  const rs = Object.keys(L.rounds).map(Number).sort((a, b) => a - b);
  const last = rs.length ? L.rounds[rs[rs.length - 1]] : [];
  const reports = Object.values(L.reports);
  const tabs = [["answers", t.answers], ...(L.cross.length ? [["cross", t.cross]] : []), ...(last.some((x) => x.confidence != null) ? [["conf", t.confidence]] : []), ["sources", `${t.sources} ${L.evidence?.blocks.length || 0}`]];
  const tab = S.ui.tabs[m.id] || "answers";
  let body = "";
  if (tab === "answers") {
    const pos = (x) => { const i = L.order.indexOf(x.seat); return i < 0 ? 99 : i; };
    const items = last.length ? [...last].sort((a, b) => pos(a) - pos(b)) : reports;
    body = items.map((x) => `<details class="ans"><summary>${avatar(x.seat, "sm")}<b>${esc(nameOf(x.seat))}</b><span class="r">${esc(x.topic && !last.length ? x.topic : x.role || "")}</span><span class="sp"></span>${x.confidence != null ? `<span class="cf">${x.confidence}/10</span>` : ""}</summary>
      <div class="prose" dir="auto">${x.ok ? md(x.text) : `<div class="err">${esc(x.text)}</div>`}</div></details>`).join("") || `<span class="note">-</span>`;
  } else if (tab === "cross") {
    const qs = L.cross.filter((x) => x.phase === "question"), reps = L.cross.filter((x) => x.phase === "reply");
    body = qs.map((q) => { const r = reps.find((x) => x.label === q.topic && x.topic === q.label);
      return `<div class="qa"><div class="q">${avatar(q.seat, "sm")}<div class="prose" dir="auto">${md(q.text.replace(/^\s*QUESTION TO [^:\n]+:\s*/i, ""))}</div></div>
        ${r ? `<div class="r">${avatar(r.seat, "sm")}<div class="prose" dir="auto">${md(r.text)}</div></div>` : ""}</div>`; }).join("");
  } else if (tab === "conf") {
    body = `<div class="bars">${last.filter((x) => x.confidence != null).map((x) => `<div class="b">${avatar(x.seat, "sm")}<span>${esc(nameOf(x.seat))}</span><span class="track"><i style="width:${x.confidence * 10}%"></i></span><span class="v">${x.confidence}/10</span></div>`).join("")}</div>`;
  } else {
    const bl = L.evidence?.blocks || [];
    body = bl.length ? `<div class="srcs">${bl.map((b) => `<details id="src-${m.id}-${esc(b.id)}"><summary><span class="sid">[${esc(b.id)}]</span><span class="st">${esc(b.title)}</span></summary><pre>${esc(b.body)}</pre></details>`).join("")}</div>` : `<span class="note">${t.noSources}</span>`;
  }
  return `<div class="details"><div class="tabs">${tabs.map(([k, l]) => `<button class="${tab === k ? "on" : ""}" data-act="tab" data-id="${m.id}" data-v="${k}">${esc(l)}</button>`).join("")}</div><div class="tabbody">${body}</div></div>`;
}
function msgHtml(m) {
  if (m.role === "user") return userHtml(m);
  const L = S.live.get(m.id);
  return m.kind === "council" ? councilHtml(m, L) : chatHtml(m, L);
}
function nearBottom() { const th = $("thread"); return th.scrollHeight - th.scrollTop - th.clientHeight < 140; }
function toBottom() { const th = $("thread"); th.scrollTop = th.scrollHeight; }
function updateMsg(mid) {
  const el = document.getElementById("m-" + mid), m = S.conv?.messages.find((x) => x.id === mid);
  if (!el || !m) return;
  const stick = nearBottom();
  el.outerHTML = msgHtml(m);
  if (stick) toBottom();
  renderDown();
}
function renderThread() {
  const main = $("main"), msgs = S.conv?.messages || [];
  main.classList.toggle("isempty", !msgs.length);
  $("thread").innerHTML = msgs.length ? `<div class="col"><div class="msgs">${msgs.map(msgHtml).join("")}</div></div>` : emptyHtml();
  toBottom(); renderDown();
}
function emptyHtml() {
  const t = T();
  const subs = S.conns?.subscriptions || [], on = subs.filter((c) => c.status === "connected");
  const hint = subs.length ? `<button class="connect-hint" data-act="conns"><span class="stack">${subs.map((c) => connAv(c, c.status === "connected" ? "" : "dim")).join("")}</span><span>${esc(on.length ? t.connectedCount(on.map((c) => c.name)) : t.connectHint)}</span></button>` : "";
  return `<div class="col"><div class="hero"><h1>${esc(t.greeting)}</h1><p>${esc(t.greetingSub)}</p>${hint}</div>
    <div class="starters">${S.templates.slice(0, 5).map((tp) => `<button class="starter" data-act="tpl" data-key="${tp.key}"><b><span class="ic">${TPL_ICON[tp.key] || I.doc}</span>${esc(tplTitle(tp.key))}</b><span>${esc(tplTagline(tp))}</span></button>`).join("")}
      <button class="starter" data-act="tpls"><b><span class="ic">${I.grid}</span>${esc(t.templates)}</b><span>${esc(t.tplSub)}</span></button></div>
    <div class="examples">${t.examples.map((x) => `<button class="chip" data-act="example" data-text="${esc(x)}">${esc(x)}</button>`).join("")}</div></div>`;
}
function renderDown() {
  const th = $("thread"), b = $("downbtn");
  if (b) b.classList.toggle("hide", !S.conv?.messages.length || th.scrollHeight - th.scrollTop - th.clientHeight < 200);
}

// ------------------------------------------------------------------ composer
function renderComposer() {
  const t = T(), many = S.picked.length > 1, busy = running();
  const val = $("inp")?.value ?? "";
  $("cwrap").innerHTML = `<div class="col">
    <button class="down hide" id="downbtn" data-act="down" title="${esc(t.scrollDown)}">${I.down}</button>
    <form class="composer" id="cform">
      <textarea id="inp" rows="1" dir="auto" placeholder="${esc(many ? t.placeholderCouncil : t.placeholder)}" aria-label="${esc(t.placeholder)}">${esc(val)}</textarea>
      <div class="crow"><div class="tools">
        <button type="button" class="tool" data-act="tpls" title="${esc(t.templates)}">${I.grid}<span>${t.templates}</span></button>
        <label class="tool ${S.opts.search !== "off" ? "on" : ""}" title="${esc(t.webSearch)}">${I.globe}<select id="search" aria-label="${esc(t.webSearch)}">
          ${["off", "quick", "standard", "deep"].map((d) => `<option value="${d}" ${S.opts.search === d ? "selected" : ""}>${d === "off" ? `${t.webSearch}: ${t.off}` : `${t.webSearch}: ${t[d]}`}</option>`).join("")}</select></label>
        ${many ? `<span class="seg">${["debate", "swarm", "deep"].map((k) => `<button type="button" class="${S.opts.mode === k ? "on" : ""}" data-act="mode" data-v="${k}">${k === "deep" ? t.deepMode : t[k]}</button>`).join("")}</span>
          ${S.opts.mode !== "swarm" ? `<button type="button" class="tool ${S.opts.cross ? "on" : ""}" data-act="cross">${t.crossExam}</button>` : ""}` : ""}
        </div>
        ${busy ? `<button type="button" class="sendb stop" data-act="stop" title="${esc(t.stop)}">${I.stop}</button>`
          : `<button type="submit" class="sendb" id="sendb" title="${esc(t.send)}" ${val.trim() ? "" : "disabled"}>${I.up}</button>`}
      </div></form><div class="disc">${esc(t.disclaimer)}</div></div>`;
  const inp = $("inp");
  const grow = () => { inp.style.height = "auto"; inp.style.height = Math.min(inp.scrollHeight, 220) + "px"; const b = $("sendb"); if (b) b.disabled = !inp.value.trim(); };
  grow();
  inp.addEventListener("input", grow);
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("cform").requestSubmit(); } });
  $("cform").addEventListener("submit", (e) => { e.preventDefault(); if (!running() && inp.value.trim()) send(inp.value.trim()); });
  $("search").addEventListener("change", (e) => { S.opts.search = e.target.value; store.set("chat-opts", S.opts); renderComposer(); });
}

// ------------------------------------------------------------------ sending
async function send(text, { seats = null, mode = null } = {}) {
  const t = T(), picked = seats || S.picked;
  if (!picked.length) { toast(t.chooseOne); S.ui.picker = true; renderTop(); return; }
  const search = S.opts.search === "off" ? "" : S.opts.search;
  const council = picked.length > 1;
  const body = council
    ? { mode: mode || S.opts.mode, seats: picked, chair: S.chair && picked.includes(S.chair) ? S.chair : "", message: text, research: !!search,
        depth: search, cross_exam: S.opts.cross, rounds: 2, workers: 6, review: true, conversation_id: S.conv?.id || null }
    : { mode: "chat", seat: picked[0], message: text, search, conversation_id: S.conv?.id || null };
  await start(body);
}
async function start(body) {
  try {
    const sm = await api("/api/run", { json: body });
    const cid = sm.params.conversation_id, mid = sm.params.message_id;
    const L = newLive(sm.id, sm.kind); L.created = sm.created; S.live.set(mid, L);
    const inp = $("inp"); if (inp) inp.value = "";
    S.conv = await api(`/api/conversations/${cid}`);
    S.skipRoute = true; location.hash = `#/c/${cid}`;
    renderThread(); renderComposer(); renderSidebar();
    L.attached = false; S.live.delete(mid);
    await attach(sm.id, mid);
    updateMsg(mid); renderComposer();
    loadConvs();
  } catch (e) { toast(e.message); }
}

// ------------------------------------------------------------------ templates
const tplTitle = (key) => (S.lang === "he" && TPL_HE[key] ? TPL_HE[key][0] : (S.templates.find((x) => x.key === key)?.title || key));
const tplTagline = (tp) => (S.lang === "he" && TPL_HE[tp.key] ? TPL_HE[tp.key][1] : tp.tagline);
const fieldLabel = (f) => (S.lang === "he" && FIELD_HE[f.label] ? FIELD_HE[f.label] : f.label);
function renderModal() {
  const box = $("modal"), t = T(), tpl = S.ui.tpl;
  if (S.ui.conn) { box.classList.remove("hide"); box.innerHTML = connHtml(); return; }
  if (tpl === null) { box.innerHTML = ""; box.classList.add("hide"); return; }
  box.classList.remove("hide");
  if (tpl === "") {
    box.innerHTML = `<div class="dlg" role="dialog" aria-modal="true"><div class="dh"><div style="flex:1"><h2>${t.tplTitle}</h2><p>${t.tplSub}</p></div><button class="ib" data-act="closemodal">${I.x}</button></div>
      <div class="db"><div class="tgrid">${S.templates.map((tp) => `<button class="starter" data-act="tpl" data-key="${tp.key}"><b><span class="ic">${TPL_ICON[tp.key] || I.doc}</span>${esc(tplTitle(tp.key))}</b><span>${esc(tplTagline(tp))}</span></button>`).join("")}</div></div></div>`;
    return;
  }
  const tp = S.templates.find((x) => x.key === tpl), I0 = S.ui.tplInputs[tpl] || (S.ui.tplInputs[tpl] = {});
  for (const f of tp.fields) if (I0[f.key] === undefined) I0[f.key] = f.default || (f.kind === "select" && f.required ? f.options[0] : "");
  const fld = (f) => {
    const v = I0[f.key] || "", lab = `<label for="tf-${f.key}">${esc(fieldLabel(f))}${f.required ? ` <small>${t.required}</small>` : ""}</label>`;
    if (f.kind === "select") return `<div class="field">${lab}<div class="opts">${f.options.map((o) => `<button type="button" class="chip ${v === o ? "on" : ""}" data-act="topt" data-k="${f.key}" data-v="${esc(o)}" dir="auto">${esc(o)}</button>`).join("")}</div></div>`;
    if (f.kind === "textarea") return `<div class="field">${lab}<textarea id="tf-${f.key}" data-tf="${f.key}" dir="auto" placeholder="${esc(f.placeholder)}">${esc(v)}</textarea></div>`;
    return `<div class="field">${lab}<input id="tf-${f.key}" data-tf="${f.key}" dir="auto" placeholder="${esc(f.placeholder)}" value="${esc(v)}"></div>`;
  };
  const missing = tp.fields.filter((f) => f.required && !String(I0[f.key] || "").trim()).length;
  const runsWith = S.picked.length > 1 ? t.councilOf(S.picked.length) : t.tplDefault;
  box.innerHTML = `<div class="dlg" role="dialog" aria-modal="true"><div class="dh"><span class="starter" style="border:0;padding:0;min-height:0;background:none"><span class="ic">${TPL_ICON[tp.key] || I.doc}</span></span><div style="flex:1"><h2>${esc(tplTitle(tp.key))}</h2><p>${esc(tplTagline(tp))}</p></div><button class="ib" data-act="closemodal">${I.x}</button></div>
    <div class="db">${tp.privacy_note ? `<div class="nums" style="margin:0 0 14px">${esc(tp.privacy_note)}</div>` : ""}${tp.fields.map(fld).join("")}</div>
    <div class="df"><button class="btn" data-act="tpls">${t.back}</button><span class="sp"></span><span class="note">${esc(t.tplRunsWith(runsWith))}</span><button class="btn pri" data-act="runtpl" ${missing ? "disabled" : ""}>${t.run}</button></div></div>`;
}
// ------------------------------------------------------------------ connections
function connAv(c, cls = "") {
  const fam = FAM[CONN_FAM[c.key]] || ["#888", "?"];
  return `<span class="av ${cls}" style="--c:${fam[0]}" title="${esc(c.name)}">${esc(fam[1])}</span>`;
}
function connDots() {
  const subs = S.conns?.subscriptions || [];
  const n = subs.filter((c) => c.status === "connected").length;
  return subs.length ? `<span class="cnt" title="${n}/${subs.length}">${n}/${subs.length}</span>` : "";
}
async function loadConns(fresh = false) {
  try { S.conns = await api(`/api/connections${fresh ? "?fresh=1" : ""}`); } catch { return; }
  renderSidebar();
  if (S.ui.conn) renderModal();
  if (!S.conv?.messages?.length) renderThread();
}
async function reloadCatalog(fresh = false) {
  try { const cat = await api(`/api/catalog${fresh ? "?fresh=1" : ""}`); S.catalog = cat; S.models.clear(); for (const m of cat.models) S.models.set(m.id, m); } catch { /* keep the old one */ }
  renderTop();
}
function connCard(c) {
  const t = T(), f = c.login_flow;
  const pill = `<span class="pill ${c.status}">${esc(t.st[c.status])}${c.account ? ` · <span dir="ltr">${esc(c.account)}</span>` : ""}</span>`;
  let body = "";
  if (c.status === "missing") {
    body = `<div class="cmd"><span>${esc(t.install)}</span><code dir="ltr">${esc(c.install)}</code><button class="ib sm" data-act="copycmd" data-cmd="${esc(c.install)}" title="${esc(t.copy)}">${I.copy}</button></div>
      <div class="cmd"><span>${esc(t.thenSignIn)}</span><code dir="ltr">${esc(c.login)}</code></div>`;
  } else if (c.status !== "connected") {
    body = c.can_login_here ? "" : `<div class="cmd"><span>${esc(t.runInTerminal)}</span><code dir="ltr">${esc(c.login)}</code><button class="ib sm" data-act="copycmd" data-cmd="${esc(c.login)}" title="${esc(t.copy)}">${I.copy}</button></div><p class="note">${esc(t.geminiHow)}</p>`;
  }
  if (f && f.state === "running") {
    body += `<div class="flow"><span class="spin"></span><span>${esc(t.waiting)}</span></div>
      ${f.url ? `<a class="btn sm" href="${esc(f.url)}" target="_blank" rel="noopener noreferrer">${I.ext}${esc(t.openSignin)}</a>` : ""}
      ${f.code ? `<div class="cmd"><span>${esc(t.enterCode)}</span><code dir="ltr" class="big">${esc(f.code)}</code></div>` : ""}
      ${f.needs_code ? `<div class="keyrow"><input type="text" id="code-${c.key}" data-code="${c.key}" placeholder="${esc(t.pasteCode)}" value="${esc(S.ui.codeDraft[c.key] || "")}" autocomplete="off" dir="ltr"><button class="btn sm pri" data-act="sendcode" data-key="${c.key}">${esc(t.submit)}</button></div>` : ""}`;
  } else if (f && f.message && c.status !== "connected") {
    body += `<p class="note warn">${esc(f.message)}</p>`;
  }
  if (c.detail) body += `<p class="note warn">${esc(c.detail)}</p>`;
  const btns = [
    c.status !== "connected" && c.status !== "missing" && c.can_login_here && !(f && f.state === "running")
      ? `<button class="btn sm pri" data-act="login" data-key="${c.key}">${esc(t.connect)}</button>` : "",
    f && f.state === "running" ? `<button class="btn sm" data-act="cancellogin" data-key="${c.key}">${esc(t.cancel)}</button>` : "",
    `<button class="ib sm" data-act="checkconn" data-key="${c.key}" title="${esc(t.check)}">${I.refresh}</button>`,
  ].join("");
  return `<div class="conn ${c.status}"><div class="ch">${connAv(c, "lg")}
      <div class="cn"><b>${esc(c.name)}</b><span>${esc(c.plan)}</span></div>${pill}<span class="cb2">${btns}</span></div>${body ? `<div class="cbody">${body}</div>` : ""}</div>`;
}
function keyRow(r) {
  const t = T(), draft = S.ui.keyDraft[r.key] || "";
  return `<div class="krow"><div class="kn"><b>${esc(r.name)}</b><span class="tag via ${r.kind}">${esc(t.via[r.kind] || r.kind)}</span>
      <span class="pill ${r.set ? "connected" : "signed_out"}">${esc(r.set ? t.keySet : t.keyMissing)}</span></div>
    <div class="keyrow"><input type="password" data-key-input="${r.key}" placeholder="${esc(r.set ? t.replaceKey : t.paste)} (${esc(r.key)})" value="${esc(draft)}" autocomplete="off" spellcheck="false" dir="ltr">
      <button class="btn sm" data-act="savekey" data-k="${r.key}" ${draft.trim() ? "" : "disabled"}>${esc(t.save)}</button>
      <a class="ib sm" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer" title="${esc(t.getKey)}">${I.ext}</a></div></div>`;
}
function connHtml() {
  const t = T(), c = S.conns;
  const subs = c ? c.subscriptions.map(connCard).join("") : `<p class="note">${esc(t.loading)}</p>`;
  const apis = c ? c.apis : [];
  const gw = apis.filter((r) => r.kind === "aggregator"), direct = apis.filter((r) => r.kind !== "aggregator");
  return `<div class="dlg wide" role="dialog" aria-modal="true" aria-label="${esc(t.connections)}"><div class="dh"><div style="flex:1"><h2>${esc(t.connections)}</h2><p>${esc(t.connSub)}</p></div>
      <button class="ib" data-act="refreshconns" title="${esc(t.check)}">${I.refresh}</button><button class="ib" data-act="closemodal">${I.x}</button></div>
    <div class="db conns">
      <section><h3>${esc(t.subs)}</h3><p class="note">${esc(t.subsHint)}</p><div class="cgrid">${subs}</div></section>
      <section><h3>${esc(t.gateways)}</h3><p class="note">${esc(t.gatewaysHint)}</p>${gw.map(keyRow).join("")}</section>
      <section><h3>${esc(t.directKeys)}</h3><p class="note">${esc(t.directHint)}</p>${direct.map(keyRow).join("")}</section>
    </div>
    <div class="df"><span class="note">${esc(t.shareNote)}</span><span class="sp"></span><button class="btn pri" data-act="mixpreset">${I.users}${esc(t.useMixed)}</button></div></div>`;
}
let connPoll = null;
function pollConns() {
  clearTimeout(connPoll);
  const running = (S.conns?.subscriptions || []).some((c) => c.login_flow?.state === "running");
  if (!S.ui.conn || !running) return;
  connPoll = setTimeout(async () => {
    const before = new Set((S.conns?.subscriptions || []).filter((c) => c.status === "connected").map((c) => c.key));
    await loadConns(true);
    const now = (S.conns?.subscriptions || []).filter((c) => c.status === "connected" && !before.has(c.key));
    if (now.length) { toast(T().nowConnected(now.map((c) => c.name).join(", "))); reloadCatalog(); }
    pollConns();
  }, 2500);
}

async function runTemplate() {
  const tp = S.templates.find((x) => x.key === S.ui.tpl), inputs = S.ui.tplInputs[tp.key];
  const search = S.opts.search === "off" ? "" : S.opts.search;
  const body = { mode: tp.default_mode, template: tp.key, inputs, research: tp.research_default, depth: search, cross_exam: true, rounds: tp.default_rounds,
    conversation_id: S.conv?.id || null };
  if (S.picked.length > 1) body.seats = S.picked;
  S.ui.tpl = null; renderModal();
  await start(body);
}

// ------------------------------------------------------------------ routing
async function route() {
  if (S.skipRoute) { S.skipRoute = false; return; }
  const m = location.hash.match(/^#\/c\/([a-f0-9]{12})/);
  if (m) {
    try { S.conv = await api(`/api/conversations/${m[1]}`); }
    catch { S.conv = null; location.hash = "#/"; return; }
    if (S.conv.models?.length) { S.picked = S.conv.models; }
    renderAll();
    for (const msg of S.conv.messages) if (msg.status === "running" && msg.job_id) attach(msg.job_id, msg.id).then(() => updateMsg(msg.id));
  } else {
    S.conv = null;
    S.picked = store.get("chat-picked", null) || S.catalog?.default || [];
    renderAll();
    $("inp")?.focus();
  }
}
function renderAll() { renderSidebar(); renderTop(); renderThread(); renderComposer(); renderModal(); document.title = S.conv?.title ? `${S.conv.title} · Super Council` : "Super Council"; }

// ------------------------------------------------------------------ actions
function newChat() { S.conv = null; if (location.hash !== "#/") location.hash = "#/"; else route(); closeDrawer(); }
function closeDrawer() { $("app").classList.remove("drawer"); }
const ACT = {
  sidebar() {
    if (innerWidth <= 860) { $("app").classList.toggle("drawer"); return; }
    S.ui.sidebar = !S.ui.sidebar; store.set("chat-sidebar", S.ui.sidebar); $("app").classList.toggle("collapsed", !S.ui.sidebar); renderTop();
  },
  new: newChat,
  picker() { S.ui.picker = !S.ui.picker; if (!S.ui.picker) S.ui.q = ""; renderTop(); },
  toggle(el) {
    const id = el.dataset.id, ids = S.picked.includes(id) ? S.picked.filter((x) => x !== id) : [...S.picked, id];
    setPicked(ids);
  },
  only(el) { setPicked([el.dataset.id]); S.ui.picker = false; S.ui.q = ""; renderTop(); },
  chair(el) { S.chair = el.dataset.id; renderTop(); },
  preset(el) { const p = S.catalog.presets.find((x) => x.key === el.dataset.key); setPicked([...p.seats]); S.chair = p.chair && p.seats.includes(p.chair) ? p.chair : ""; renderTop(); },
  async loadmore() {
    const prov = $("prov").value;
    try {
      const r = await api(`/api/models?provider=${encodeURIComponent(prov)}`);
      const ready = (S.catalog.models.find((m) => m.provider === prov) || {}).ready ?? true;
      S.extra = r.models.filter((mid) => !S.models.has(`${prov}:${mid}`)).map((mid) => {
        const id = `${prov}:${mid}`, fam = prov === "openrouter" ? OWNER[mid.split("/")[0]] || "other" : "other";
        return { id, provider: prov, model: mid, name: mid.split("/").pop(), family: fam, via: viaOf(prov), ready };
      });
      S.extraFrom = prov; toast(T().loaded(r.models.length, prov)); renderTop();
    } catch (e) { toast(e.message); }
  },
  mode(el) { S.opts.mode = el.dataset.v; store.set("chat-opts", S.opts); renderComposer(); },
  cross() { S.opts.cross = !S.opts.cross; store.set("chat-opts", S.opts); renderComposer(); },
  async stop() {
    for (const [mid, L] of S.live) if (L.status === "running" && S.conv?.messages.some((m) => m.id === mid)) await api(`/api/run/${L.jobId}/cancel`, { json: {} }).catch(() => {});
  },
  copy(el) {
    const m = S.conv.messages.find((x) => x.id === el.dataset.id), L = S.live.get(el.dataset.id);
    const text = m.content || L?.text || "";
    navigator.clipboard?.writeText(text).then(() => toast(T().copied), () => {});
  },
  srcs(el) {
    const k = "src:" + el.dataset.id; S.ui.open.has(k) ? S.ui.open.delete(k) : S.ui.open.add(k);
    const m = S.conv.messages.find((x) => x.id === el.dataset.id);
    if (m?.job_id && !S.live.has(m.id)) attach(m.job_id, m.id).then(() => updateMsg(m.id));
    updateMsg(el.dataset.id);
  },
  async council(el) {
    const mid = el.dataset.id, k = "council:" + mid;
    if (S.ui.open.has(k)) { S.ui.open.delete(k); updateMsg(mid); return; }
    S.ui.open.add(k); updateMsg(mid);
    const m = S.conv.messages.find((x) => x.id === mid);
    if (!S.live.has(mid)) {
      const L = m.job_id ? await attach(m.job_id, mid) : null;
      if (!L) { const x = newLive("", "debate"); x.missing = true; x.status = m.status; S.live.set(mid, x); }
      updateMsg(mid);
    }
  },
  tab(el) { S.ui.tabs[el.dataset.id] = el.dataset.v; updateMsg(el.dataset.id); },
  askcouncil(el) {
    const i = S.conv.messages.findIndex((x) => x.id === el.dataset.id);
    const q = [...S.conv.messages.slice(0, i)].reverse().find((x) => x.role === "user");
    const preset = S.catalog.presets.find((p) => p.key === "council");
    if (q && preset) send(q.content, { seats: preset.seats, mode: "debate" });
  },
  example(el) { const inp = $("inp"); inp.value = el.dataset.text; inp.dispatchEvent(new Event("input")); inp.focus(); },
  tpls() { S.ui.tpl = ""; renderModal(); },
  tpl(el) { S.ui.tpl = el.dataset.key; renderModal(); },
  topt(el) { S.ui.tplInputs[S.ui.tpl][el.dataset.k] = el.dataset.v; renderModal(); },
  runtpl: runTemplate,
  closemodal() { S.ui.tpl = null; S.ui.conn = false; renderModal(); },
  async conns() { S.ui.conn = true; S.ui.picker = false; renderTop(); closeDrawer(); renderModal(); await loadConns(true); pollConns(); },
  async refreshconns() { await loadConns(true); await reloadCatalog(); },
  async refreshcat() { await reloadCatalog(true); toast(T().listUpdated); },
  async checkconn(el) {
    try { const c = await api(`/api/connections/${el.dataset.key}/check`, { json: {} }); const i = S.conns.subscriptions.findIndex((x) => x.key === c.key); S.conns.subscriptions[i] = c; } catch (e) { toast(e.message); }
    renderModal(); renderSidebar(); reloadCatalog();
  },
  async login(el) {
    const key = el.dataset.key;
    try {
      const r = await api(`/api/connections/${key}/login`, { json: {} });
      const i = S.conns.subscriptions.findIndex((x) => x.key === key);
      S.conns.subscriptions[i] = { ...r.connection, login_flow: r.flow };
      if (r.flow?.state === "terminal") toast(r.flow.message);
    } catch (e) { toast(e.message); }
    renderModal(); pollConns();
  },
  async cancellogin(el) { await api(`/api/connections/${el.dataset.key}/cancel`, { json: {} }).catch(() => {}); await loadConns(true); },
  async sendcode(el) {
    const key = el.dataset.key, code = (S.ui.codeDraft[key] || "").trim();
    if (!code) return;
    const r = await api(`/api/connections/${key}/code`, { json: { code } }).catch((e) => ({ error: e.message }));
    if (r.error) toast(r.error); else { S.ui.codeDraft[key] = ""; toast(T().codeSent); }
    pollConns();
  },
  async savekey(el) {
    const k = el.dataset.k, v = (S.ui.keyDraft[k] || "").trim();
    if (!v) return;
    try { await api("/api/settings", { json: { secrets: { [k]: v } } }); S.ui.keyDraft[k] = ""; toast(T().saved); } catch (e) { toast(e.message); }
    await loadConns(); await reloadCatalog();
  },
  copycmd(el) { navigator.clipboard?.writeText(el.dataset.cmd).then(() => toast(T().copied), () => {}); },
  mixpreset() {
    const p = (S.catalog?.presets || []).find((x) => x.key === "mine");
    if (!p) { toast(T().needTwo); return; }
    setPicked([...p.seats]); S.chair = p.chair; S.ui.conn = false; renderModal(); renderTop(); toast(T().selected(p.seats.length));
  },
  rename(el) { S.ui.renaming = el.dataset.id; renderSidebar(); },
  async delete(el) {
    if (!confirm(T().confirmDelete)) return;
    await api(`/api/conversations/${el.dataset.id}`, { method: "DELETE" }).catch((e) => toast(e.message));
    if (S.conv?.id === el.dataset.id) newChat();
    loadConvs();
  },
  lang() { S.lang = S.lang === "he" ? "en" : "he"; store.set("chat-lang", S.lang); applyLang(); renderAll(); },
  theme() { S.theme = { system: "light", light: "dark", dark: "system" }[S.theme]; store.set("chat-theme", S.theme); applyTheme(); renderSidebar(); },
  down() { const th = $("thread"); th.scrollTo({ top: th.scrollHeight, behavior: "smooth" }); },
};
document.addEventListener("click", (e) => {
  const cite = e.target.closest(".cite");
  if (cite) {
    const msgEl = cite.closest("[id^='m-']"); if (!msgEl) return;
    const mid = msgEl.id.slice(2), m = S.conv.messages.find((x) => x.id === mid);
    if (m.kind === "council") { S.ui.open.add("council:" + mid); S.ui.tabs[mid] = "sources"; ACT.council({ dataset: { id: mid } }); S.ui.open.add("council:" + mid); }
    else S.ui.open.add("src:" + mid);
    updateMsg(mid);
    setTimeout(() => { const d = document.getElementById(`src-${mid}-${cite.dataset.cite}`); if (d) { d.open = true; d.classList.add("flash"); d.scrollIntoView({ block: "center", behavior: "smooth" }); } }, 60);
    return;
  }
  const el = e.target.closest("[data-act]");
  if (el && ACT[el.dataset.act]) { e.preventDefault(); ACT[el.dataset.act](el); return; }
  if (S.ui.picker && !e.target.closest(".pop") && !e.target.closest(".picker-btn")) { S.ui.picker = false; S.ui.q = ""; renderTop(); }
  if (e.target.closest(".convs a")) closeDrawer();
  if (e.target.id === "scrim") closeDrawer();
  if (e.target.id === "modal") { S.ui.tpl = null; S.ui.conn = false; renderModal(); }
});
document.addEventListener("input", (e) => {
  const kk = e.target.dataset?.keyInput, cc = e.target.dataset?.code;
  if (kk) { S.ui.keyDraft[kk] = e.target.value; const b = e.target.parentElement.querySelector("[data-act=savekey]"); if (b) b.disabled = !e.target.value.trim(); return; }
  if (cc) { S.ui.codeDraft[cc] = e.target.value; return; }
  const k = e.target.dataset?.tf;
  if (k) { S.ui.tplInputs[S.ui.tpl][k] = e.target.value; const b = document.querySelector('[data-act="runtpl"]'); const tp = S.templates.find((x) => x.key === S.ui.tpl); if (b) b.disabled = tp.fields.some((f) => f.required && !String(S.ui.tplInputs[S.ui.tpl][f.key] || "").trim()); }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { if (S.ui.conn || S.ui.tpl !== null) { S.ui.tpl = null; S.ui.conn = false; renderModal(); } else if (S.ui.picker) { S.ui.picker = false; renderTop(); } }
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "o") { e.preventDefault(); newChat(); }
});
window.addEventListener("hashchange", route);
setInterval(() => { for (const el of document.querySelectorAll("[data-since]")) if (el.dataset.since) el.textContent = Math.max(0, Math.round(Date.now() / 1000 - +el.dataset.since)) + "s"; }, 1000);

// ------------------------------------------------------------------ boot
(async function boot() {
  applyLang(); applyTheme();
  $("app").classList.toggle("collapsed", !S.ui.sidebar);
  $("thread").addEventListener("scroll", renderDown, { passive: true });
  try {
    const [cat, tpls] = await Promise.all([api("/api/catalog"), api("/api/templates")]);
    S.catalog = cat; S.templates = tpls;
    for (const m of cat.models) S.models.set(m.id, m);
  } catch { toast(STR[S.lang].serverDown); }
  await loadConvs();
  await route();
  loadConns();
  if (location.search.includes("connect")) ACT.conns();
})();
