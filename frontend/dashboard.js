// Pre-loaded FAQs progressing from Simple -> Intermediate -> Complex
const PRELOADED_PROMPTS = [
  {
    category: "SIMPLE · INVENTORY",
    title: "How many water reservoirs and STPs are tracked in Andhra Pradesh, and what is their net available capacity?",
    prompt: "How many water reservoirs and STPs are tracked in Andhra Pradesh, and what is their net available capacity?"
  },
  {
    category: "SIMPLE · DEMAND",
    title: "What is Naidupeta's projected water demand in 2026, 2027, and 2040 under BAU and Rapid Growth?",
    prompt: "What is Naidupeta's projected water demand in 2026, 2027, and 2040 under BAU and Rapid Growth?"
  },
  {
    category: "INTERMEDIATE · REUSE MODELS",
    title: "Compare the 4 treated-wastewater reuse models (Types A–D) on CAPEX, OPEX, net revenue, and break-even.",
    prompt: "Compare the 4 treated-wastewater reuse models (Types A–D) on CAPEX, OPEX, net revenue, and break-even."
  },
  {
    category: "INTERMEDIATE · INVESTOR MATCH",
    title: "An industrial investor needs 8 MLD of water and 50 acres of land. Which estates qualify and what is the water gap?",
    prompt: "Check investor suitability for 8 MLD water and 50 acres of land."
  },
  {
    category: "COMPLEX · 2040 STRATEGY & WHAT-IF",
    title: "Naidupeta's demand surges by 2040 with high-elevation pumping. Compare Centralised CETP with STP reuse against coastal desalination if reuse tariffs drop to ₹80/kL.",
    prompt: "Naidupeta's demand surges by 2040 with high-elevation pumping. Compare Centralised CETP with STP reuse against desalination on CAPEX, OPEX, and revenue recovery if the reuse tariff falls to ₹80/kL."
  },
  {
    category: "COMPLEX · CORPORATION PLAN & AUDIT",
    title: "Run the 2027 BAU water supply plan for all 5 estates, flag any data quality errors, and rank the supply scenarios.",
    prompt: "Run the 2027 BAU water source plan for all 5 estates with CAPEX, OPEX, and scenario ranking."
  }
];

const chatHistory = document.getElementById("chat-history");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
window.__MSG_CALCS = {};

function escapeHtml(str) {
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function cleanStrayMarkdown(text) {
  let cleaned = String(text || "");
  cleaned = cleaned.replace(/^\s*#{1,6}\s*$/gm, "");
  cleaned = cleaned.replace(/\*\*([^*]*?)$/gm, "$1");
  cleaned = cleaned.replace(/^(?!\s*#{1,6}\s)(.*?)###+/gm, "$1");
  return cleaned;
}

function stripResidualAsterisks(rootEl) {
  const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, null, false);
  let node;
  while ((node = walker.nextNode())) {
    if (node.nodeValue && node.nodeValue.includes("**")) {
      node.nodeValue = node.nodeValue.replace(/\*\*/g, "");
    }
  }
}

function renderMarkdownHtml(rawText, msgId) {
  const cleaned = cleanStrayMarkdown(rawText);
  let html = typeof marked !== "undefined" ? marked.parse(cleaned, { gfm: true, breaks: true }) : escapeHtml(cleaned);
  html = typeof DOMPurify !== "undefined" ? DOMPurify.sanitize(html) : html;

  const tmp = document.createElement("div");
  tmp.innerHTML = html;

  // Ensure zero visible ** characters in rendered output
  stripResidualAsterisks(tmp);

  // Wrap tables for horizontal scrolling
  tmp.querySelectorAll("table").forEach(tbl => {
    const wrap = document.createElement("div");
    wrap.className = "table-scroll";
    tbl.parentNode.insertBefore(wrap, tbl);
    wrap.appendChild(tbl);
  });

  // Style clickable source links and calculation links
  tmp.querySelectorAll('a[href^="/source/"]').forEach(a => {
    a.classList.add("source-ref-link");
    a.setAttribute("data-source-url", a.getAttribute("href"));
  });
  tmp.querySelectorAll('a[href^="/calc/"]').forEach(a => {
    a.classList.add("calc-ref-link");
    a.setAttribute("data-calc-id", a.getAttribute("href").replace("/calc/", ""));
    a.setAttribute("data-msg-id", msgId);
  });

  // Group each ## heading (Situation, Data, Analysis, Recommendations, Sources) into visual section cards
  const container = document.createElement("div");
  const children = Array.from(tmp.childNodes);
  let currentCard = null;

  children.forEach(node => {
    if (node.nodeType === 1 && node.tagName === "H2") {
      const titleLower = node.textContent.trim().toLowerCase();
      currentCard = document.createElement("div");
      currentCard.className = "response-section";
      if (titleLower.startsWith("situation")) currentCard.classList.add("response-section-situation");
      if (titleLower.startsWith("recommend")) currentCard.classList.add("response-section-recommendations");
      if (titleLower.startsWith("source")) currentCard.classList.add("response-section-sources");
      container.appendChild(currentCard);
      currentCard.appendChild(node);
    } else if (currentCard) {
      currentCard.appendChild(node);
    } else {
      container.appendChild(node);
    }
  });

  return container.innerHTML;
}

function renderFlowCards(flow) {
  if (!flow || (!flow.datasets?.length && !flow.pillars?.length && !flow.models?.length)) return "";
  const makeChips = arr => (arr || []).map(x => `<span class="flow-chip">${escapeHtml(x)}</span>`).join("");

  return `
    <div class="flow-container">
      <div class="flow-card">
        <div class="flow-card-label">1. Datasets Used</div>
        <div class="flow-chips">${makeChips(flow.datasets)}</div>
      </div>
      <div class="flow-arrow-desktop">→</div>
      <div class="flow-arrow-mobile">↓</div>
      <div class="flow-card">
        <div class="flow-card-label">2. Business Pillar</div>
        <div class="flow-chips">${makeChips(flow.pillars)}</div>
      </div>
      <div class="flow-arrow-desktop">→</div>
      <div class="flow-arrow-mobile">↓</div>
      <div class="flow-card">
        <div class="flow-card-label">3. Models Selected</div>
        <div class="flow-chips">${makeChips(flow.models)}</div>
      </div>
    </div>
  `;
}

function renderEmptyPrompts() {
  const cardsHtml = PRELOADED_PROMPTS.map((p, idx) => `
    <button type="button" class="prompt-card" onclick="usePromptByIndex(${idx})">
      <span class="prompt-cat">${escapeHtml(p.category)}</span>
      <span class="prompt-text">${escapeHtml(p.title)}</span>
    </button>
  `).join("");

  chatHistory.innerHTML = `
    <div id="empty-prompts-state" class="empty-prompts-wrap">
      <div class="empty-prompts-heading">Frequently Asked Questions (Simple to Complex)</div>
      <div class="empty-prompts-sub">Select a question below or enter your own query. Click any highlighted keyword, figure, or citation to inspect its exact source or calculation.</div>
      <div class="empty-prompts-grid">${cardsHtml}</div>
    </div>
  `;
}

function removeEmptyState() {
  const el = document.getElementById("empty-prompts-state");
  if (el) el.remove();
}

function startNewChat() {
  chatInput.value = "";
  closeSourceDrawer();
  renderEmptyPrompts();
  chatInput.focus();
}

function usePromptByIndex(idx) {
  const item = PRELOADED_PROMPTS[idx];
  if (!item) return;
  chatInput.value = item.prompt;
  sendChat();
}

function appendUserMessage(text) {
  removeEmptyState();
  const row = document.createElement("div");
  row.className = "msg-row msg-row-user";
  row.innerHTML = `<div class="bubble-user">${escapeHtml(text)}</div>`;
  chatHistory.appendChild(row);
  chatHistory.scrollTop = chatHistory.scrollHeight;
}

function createThinkingIndicator() {
  const row = document.createElement("div");
  row.className = "msg-row msg-row-bot";
  row.innerHTML = `
    <div class="bot-avatar">AI</div>
    <div class="bubble-bot">
      <div class="small fw-semibold mb-1 d-flex align-items-center" style="color: var(--dark-blue);">
        Analysing datasets &amp; preparing decision brief<span class="typing-dots"><span></span><span></span><span></span></span>
      </div>
    </div>
  `;
  chatHistory.appendChild(row);
  chatHistory.scrollTop = chatHistory.scrollHeight;
  return { cleanup: () => row.remove() };
}

function appendBotMessage(data) {
  const row = document.createElement("div");
  row.className = "msg-row msg-row-bot";
  const msgId = "msg-" + Date.now() + "-" + Math.floor(Math.random() * 1000);
  window.__MSG_CALCS[msgId] = data.calculations || [];

  const flowHtml = renderFlowCards(data.decision_flow);
  const bodyHtml = renderMarkdownHtml(data.answer || data.error || "No response.", msgId);
  const noticeHtml = data.llm_notice
    ? `<div class="alert alert-warning py-1 px-2 small mb-2">${escapeHtml(data.llm_notice)}</div>`
    : "";
  const toolsJson = escapeHtml(JSON.stringify(data.tool_calls || [], null, 2));
  const derivedId = "derived-" + msgId;

  row.innerHTML = `
    <div class="bot-avatar">AI</div>
    <div class="bubble-bot">
      ${noticeHtml}
      <div class="markdown-body">${bodyHtml}</div>
      <div class="disclosure-bar small text-muted">
        <span>Mode: <strong>${escapeHtml(data.mode || "assistant")}</strong></span>
        <button class="btn-disclosure" type="button" data-bs-toggle="collapse" data-bs-target="#${derivedId}">
          How this was derived (${(data.tool_calls || []).length})
        </button>
      </div>
      <div class="collapse mt-2" id="${derivedId}">
        ${flowHtml}
        <div class="trace-box">${toolsJson}</div>
      </div>
    </div>
  `;
  chatHistory.appendChild(row);
  chatHistory.scrollTop = chatHistory.scrollHeight;
}

async function openSourceDrawer(url) {
  const drawer = document.getElementById("source-drawer");
  const eyebrowEl = document.getElementById("source-drawer-eyebrow");
  const titleEl = document.getElementById("source-drawer-title");
  const metaEl = document.getElementById("source-drawer-meta");
  const bodyEl = document.getElementById("source-drawer-body");

  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  eyebrowEl.textContent = "VERIFIED SOURCE";
  titleEl.textContent = "Loading source...";
  metaEl.innerHTML = "";
  bodyEl.innerHTML = '<p class="small text-muted">Fetching exact source document and row...</p>';

  try {
    const resp = await fetch(url);
    const data = await resp.json();
    if (!resp.ok || data.error) {
      titleEl.textContent = "Source Not Found";
      bodyEl.innerHTML = `<div class="small text-danger">${escapeHtml(data.error || "Unable to load source.")}</div>`;
      return;
    }

    titleEl.textContent = data.document_name || data.dataset;
    const slideBadge = data.slide_number ? ` · Slide ${escapeHtml(data.slide_number)}` : "";
    const tableBadge = data.table_name ? ` · ${escapeHtml(data.table_name)}` : "";
    metaEl.innerHTML = `Row ID: <strong>${escapeHtml(data.row_id || data.target_row_id)}</strong>${slideBadge}${tableBadge} · <span class="text-muted">${escapeHtml(url)}</span>`;

    const excerptHtml = data.exact_excerpt
      ? `<div class="excerpt-box"><div class="fw-bold mb-1">Extracted Source Line</div><div>${escapeHtml(data.exact_excerpt)}</div></div>`
      : "";

    const rows = data.rows || [];
    const rowsHtml = rows.map((r, i) => {
      const isHit = i === data.highlight_index || String(r.row_id) === String(data.row_id || data.target_row_id);
      const kv = Object.entries(r)
        .filter(([k]) => k !== "table_name")
        .map(([k, v]) => `<div class="source-k">${escapeHtml(k)}</div><div class="source-v">${escapeHtml(v)}</div>`)
        .join("");
      return `<div class="source-row-card ${isHit ? "highlighted" : ""}">${kv ? `<div class="source-kv-grid">${kv}</div>` : ""}</div>`;
    }).join("") || '<p class="small text-muted">No rows returned.</p>';

    bodyEl.innerHTML = excerptHtml + rowsHtml;
  } catch (err) {
    titleEl.textContent = "Source Error";
    bodyEl.innerHTML = `<div class="small text-danger">${escapeHtml(err.message)}</div>`;
  }
}

function openCalcDrawer(msgId, calcId) {
  const drawer = document.getElementById("source-drawer");
  const eyebrowEl = document.getElementById("source-drawer-eyebrow");
  const titleEl = document.getElementById("source-drawer-title");
  const metaEl = document.getElementById("source-drawer-meta");
  const bodyEl = document.getElementById("source-drawer-body");

  const list = window.__MSG_CALCS[msgId] || [];
  const calc = list.find(c => c.calc_id === calcId);

  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  eyebrowEl.textContent = "CALCULATION BREAKDOWN";

  if (!calc) {
    titleEl.textContent = "Calculation Details";
    metaEl.innerHTML = "";
    bodyEl.innerHTML = '<p class="small text-muted">Detailed formula metadata is available in the Analysis section.</p>';
    return;
  }

  titleEl.textContent = calc.label || "Calculated Value";
  metaEl.innerHTML = `Classification: <strong>${escapeHtml(calc.type || "Calculated Value")}</strong> · Result: <strong>${escapeHtml(calc.result)}</strong>`;

  const inputsHtml = (calc.inputs || []).map(inp => {
    const srcLink = inp.ref
      ? `<a href="/source/${encodeURIComponent(inp.ref.dataset)}/${encodeURIComponent(inp.ref.row_id)}" class="source-ref-link" data-source-url="/source/${encodeURIComponent(inp.ref.dataset)}/${encodeURIComponent(inp.ref.row_id)}">${escapeHtml(inp.ref.ref_id)}</a>`
      : '<span class="text-muted">User / Model Input</span>';
    return `
      <div class="source-row-card">
        <div class="source-kv-grid">
          <div class="source-k">${escapeHtml(inp.name)}</div>
          <div class="source-v"><strong>${escapeHtml(inp.value)}</strong> (${escapeHtml(inp.type || "Input")}) · ${srcLink}</div>
        </div>
      </div>
    `;
  }).join("");

  const stepsHtml = (calc.steps || []).map(st => `<li class="mb-1">${escapeHtml(st)}</li>`).join("");

  bodyEl.innerHTML = `
    <div class="calc-box">
      <div class="fw-bold mb-1">Formula</div>
      <div>${escapeHtml(calc.formula)}</div>
    </div>
    <div class="fw-bold small mb-2">Inputs &amp; Sources</div>
    ${inputsHtml}
    <div class="fw-bold small mt-3 mb-2">Step-by-Step Derivation</div>
    <ol class="small ps-3 mb-0">${stepsHtml}</ol>
  `;
}

function closeSourceDrawer() {
  const drawer = document.getElementById("source-drawer");
  if (drawer) {
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  }
}

document.addEventListener("click", e => {
  const srcLink = e.target.closest('a[data-source-url], a[href^="/source/"]');
  if (srcLink) {
    e.preventDefault();
    openSourceDrawer(srcLink.getAttribute("data-source-url") || srcLink.getAttribute("href"));
    return;
  }
  const calcLink = e.target.closest('a[data-calc-id], a[href^="/calc/"]');
  if (calcLink) {
    e.preventDefault();
    const calcId = calcLink.getAttribute("data-calc-id") || calcLink.getAttribute("href").replace("/calc/", "");
    const msgId = calcLink.getAttribute("data-msg-id");
    openCalcDrawer(msgId, calcId);
  }
});

async function sendChat() {
  const q = chatInput.value.trim();
  if (!q) return;

  const useLlm = document.getElementById("llm-mode-toggle").checked;
  appendUserMessage(q);
  chatInput.value = "";
  chatInput.style.height = "50px";
  sendBtn.disabled = true;

  const thinking = createThinkingIndicator();
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, direct_mode: !useLlm })
    });
    const rawText = await r.text();
    let data;
    try {
      data = JSON.parse(rawText);
    } catch {
      data = { error: `Server returned non-JSON response (HTTP ${r.status}). Restart app.py.`, mode: "error", tool_calls: [] };
    }
    thinking.cleanup();
    appendBotMessage(data);
  } catch (err) {
    thinking.cleanup();
    appendBotMessage({ error: "Network error: " + err.message, mode: "error", tool_calls: [] });
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

chatInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendChat();
  }
});

renderEmptyPrompts();
