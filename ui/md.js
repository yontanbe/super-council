// Small, safe markdown renderer. Everything is HTML escaped first, so seat
// answers and scraped evidence (untrusted text) can never inject markup.

export function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function inline(text) {
  let s = esc(text);
  const codes = [];
  s = s.replace(/`([^`]+)`/g, (_, c) => {
    codes.push(c);
    return `\u0000${codes.length - 1}\u0000`;
  });
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, t, u) =>
    `<a href="${u}" target="_blank" rel="noopener noreferrer">${t}</a>`);
  s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, (_, pre, u) => {
    const short = u.replace(/^https?:\/\//, "").slice(0, 60);
    return `${pre}<a href="${u}" target="_blank" rel="noopener noreferrer">${short}${u.length > 68 ? "…" : ""}</a>`;
  });
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
  s = s.replace(/\[(S[\w-]+)\]/g, '<button class="cite" data-cite="$1">$1</button>');
  s = s.replace(/\bUNVERIFIED\b/g, '<span class="flag-bad">UNVERIFIED</span>');
  s = s.replace(/\(unverified\)/gi, '<span class="flag-warn">unverified</span>');
  s = s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[+i]}</code>`);
  return s;
}

const SECTION_HINTS = [
  "where the council agrees", "where it disagrees", "strongest evidence", "key unknowns", "what to verify",
  "confidence", "business in two sentences", "bull case", "bear case", "valuation", "key risks",
  "thesis", "what has to go right", "what could break", "realistic return", "portfolio fit",
  "the idea in one sentence", "evidence of demand", "competition", "distribution", "top risks",
  "two week validation", "dissent register", "claim check", "gaps",
  "verdict", "kill criteria", "platform specific risks", "distribution and unit economics", "thesis check",
  "position risk", "options and their conditions", "signals", "where you stand", "priority order",
  "options and tradeoffs", "risks and gaps", "questions to bring", "assumptions", "what is actually true",
  "where the claim came from", "what is missing", "exposure score", "tasks ai", "timeline", "what protects you",
  "moves for the next", "what to verify", "merged findings", "open questions",
];
export function setSectionHints(list) {
  for (const x of list) {
    const h = String(x).toLowerCase().split(/[:(]/)[0].trim().split(" ").slice(0, 4).join(" ");
    if (h && !SECTION_HINTS.includes(h)) SECTION_HINTS.push(h);
  }
}

function isSectionLine(line) {
  const t = line.trim().replace(/[:：]\s*$/, "").toLowerCase();
  if (t.length > 70 || !t) return false;
  return SECTION_HINTS.some((h) => t.startsWith(h));
}

export function md(src, opts = {}) {
  const lines = String(src ?? "").replace(/\r/g, "").split("\n");
  const out = [];
  let para = [];
  let list = null; // {type, items}
  let code = null;

  const flushPara = () => {
    if (para.length) out.push(`<p>${para.map(inline).join("<br>")}</p>`);
    para = [];
  };
  const flushList = () => {
    if (list) out.push(`<${list.type}>${list.items.map((i) => `<li>${inline(i)}</li>`).join("")}</${list.type}>`);
    list = null;
  };

  const cells = (row) => row.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
  const isSep = (row) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(row || "");
  for (let ln = 0; ln < lines.length; ln++) {
    const raw = lines[ln];
    const line = raw.replace(/\s+$/, "");
    if (!code && line.trim().startsWith("|") && isSep(lines[ln + 1])) {
      flushPara(); flushList();
      const head = cells(line);
      const rows = [];
      ln += 2;
      while (ln < lines.length && lines[ln].trim().startsWith("|")) { rows.push(cells(lines[ln])); ln++; }
      ln--;
      out.push(`<table><thead><tr>${head.map((h) => `<th>${inline(h)}</th>`).join("")}</tr></thead><tbody>${
        rows.map((r) => `<tr>${head.map((_, i) => `<td>${inline(r[i] ?? "")}</td>`).join("")}</tr>`).join("")}</tbody></table>`);
      continue;
    }
    if (code) {
      if (/^```/.test(line)) {
        out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`);
        code = null;
      } else code.push(raw);
      continue;
    }
    if (/^```/.test(line)) { flushPara(); flushList(); code = []; continue; }
    if (!line.trim()) { flushPara(); flushList(); continue; }
    const conf = line.match(/^\s*CONFIDENCE:\s*(\d{1,2})\s*\/\s*10(.*)$/i);
    if (conf) {
      flushPara(); flushList();
      const n = Math.min(10, +conf[1]);
      out.push(`<div class="conf-line"><span class="conf-badge" style="--v:${n}">${n}/10</span><span>confidence${conf[2] ? " " + esc(conf[2].trim()) : ""}</span></div>`);
      continue;
    }
    const hm = line.match(/^(#{1,4})\s+(.*)$/);
    if (hm) {
      flushPara(); flushList();
      const lvl = Math.min(6, hm[1].length + (opts.shift || 0));
      out.push(`<h${lvl}>${inline(hm[2])}</h${lvl}>`);
      continue;
    }
    if (/^GAPS:/i.test(line.trim())) {
      flushPara(); flushList();
      out.push(`<div class="gaps"><span>gaps</span>${inline(line.trim().slice(5))}</div>`);
      continue;
    }
    const li = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/);
    if (li) {
      flushPara();
      const type = li[1] ? "ol" : "ul";
      if (!list || list.type !== type) { flushList(); list = { type, items: [] }; }
      list.items.push(li[2]);
      continue;
    }
    if (opts.sections && isSectionLine(line)) {
      flushPara(); flushList();
      out.push(`<h4 class="sec">${inline(line.trim().replace(/[:：]\s*$/, ""))}</h4>`);
      continue;
    }
    flushList();
    para.push(line);
  }
  if (code) out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`);
  flushPara(); flushList();
  return out.join("\n");
}
