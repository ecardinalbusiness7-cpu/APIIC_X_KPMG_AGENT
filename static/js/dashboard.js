// APIIC Water & Infra Planning — Clear Executive Starter Prompts
const PRELOADED_PROMPTS = [
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"></path></svg>`,
    prompt: "Is a 50 MLD recycled water plant at Sri City worth building? Show the return, payback and what happens if tariffs fall by 10%."
  },
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="2" width="16" height="20" rx="2"></rect><line x1="8" y1="6" x2="16" y2="6"></line><line x1="8" y1="10" x2="16" y2="10"></line><line x1="8" y1="14" x2="12" y2="14"></line></svg>`,
    prompt: "What is the 2027 water supply plan for our five priority districts, and which option gives the best value for money?"
  },
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="6" r="3"></circle><circle cx="18" cy="18" r="3"></circle><path d="M8.6 8.6L15.4 15.4"></path><circle cx="18" cy="6" r="3"></circle><path d="M15.4 8.6L8.6 15.4"></path></svg>`,
    prompt: "For 2040 industrial growth, should APIIC invest in recycling treated wastewater or building coastal desalination plants?"
  },
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>`,
    prompt: "If we lower the recycled water price from ₹96 to ₹80 per 1,000 litres, how will it affect APIIC's revenue and cost recovery?"
  },
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>`,
    prompt: "Which APIIC districts have at least 50 acres of land and 8 million litres per day of water ready for a new investor?"
  },
  {
    icon: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>`,
    prompt: "How much capital investment (CAPEX) is required to close the 2027 water supply gap across Andhra Pradesh districts?"
  }
];

const chatHistory = document.getElementById("chat-history");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const llmModeToggle = document.getElementById("llm-mode-toggle");
const aiModeLabel = document.getElementById("ai-mode-label");
window.__MSG_CALCS = {};
window.__MSG_DERIVATIONS = {};
window.__CURRENT_DERIVED_ID = null;
window.__LAST_CALC_NAV = null;
window.__IS_STREAMING = false;
window.__ACTIVE_CHAT_ABORT = null;
window.__ACTIVE_STEP_TIMER = null;
let userScrolledUp = false;

if (chatHistory) {
  chatHistory.addEventListener("scroll", () => {
    const dist = chatHistory.scrollHeight - chatHistory.scrollTop - chatHistory.clientHeight;
    userScrolledUp = dist > 60;
  });
}

function escapeHtml(str) {
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function updateAiModeLabel() {
  if (!llmModeToggle || !aiModeLabel) return;
  aiModeLabel.textContent = llmModeToggle.checked ? "AI Mode: On" : "AI Mode: Off";
}

function cleanStrayMarkdown(text) {
  let cleaned = String(text || "");
  cleaned = cleaned.replace(/\{(\/(?:source|calc)\/[^}\s]+)\}/g, "($1)");
  cleaned = cleaned.replace(/[{}]/g, "");
  cleaned = cleaned.replace(/^\s*#{1,6}\s*$/gm, "");
  cleaned = cleaned.replace(/\*\*([^*]*?)$/gm, "$1");
  cleaned = cleaned.replace(/^(?!\s*#{1,6}\s)(.*?)###+/gm, "$1");
  return cleaned;
}

function stripResidualAsterisks(rootEl) {
  const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, null, false);
  let node;
  while ((node = walker.nextNode())) {
    if (node.nodeValue) {
      node.nodeValue = node.nodeValue.replace(/\*\*/g, "").replace(/[{}]/g, "");
    }
  }
}

function normalizePathFromHref(href) {
  if (!href) return "";
  try {
    if (href.startsWith("http://") || href.startsWith("https://")) {
      return new URL(href).pathname;
    }
  } catch {
    // ignore URL parse error
  }
  return href;
}

function resolveFallbackSourceUrl(linkText, rawHref, sourceRefs) {
  const hay = (String(linkText || "") + " " + String(rawHref || "")).toLowerCase();
  const refs = Array.isArray(sourceRefs) ? sourceRefs : [];
  const exactRef = refs.find(r =>
    hay.includes(String(r.dataset || "").toLowerCase()) ||
    hay.includes(String(r.ref_id || "").toLowerCase()) ||
    hay.includes(String(r.table_or_slide || "").toLowerCase())
  );
  if (exactRef) {
    return `/source/${encodeURIComponent(exactRef.dataset)}/${encodeURIComponent(exactRef.row_id)}`;
  }
  if (hay.includes("cetp")) return "/source/deck_cetp_economics.csv/SL29_R06";
  if (hay.includes("stp")) return "/source/deck_stp_conveyance.csv/ROW_1";
  if (hay.includes("desal")) return "/source/deck_desal_scenarios.csv/SL16_R03";
  if (hay.includes("reuse")) return "/source/deck_reuse_types.csv/SL18_R01";
  if (hay.includes("ham") || hay.includes("business")) return "/source/deck_ham_structure.csv/SL39_R01";
  if (hay.includes("case")) return "/source/deck_case_studies.csv/SL34_R01";
  if (hay.includes("surface") || hay.includes("constraint")) return "/source/deck_surface_sources.csv/SL12_R01";
  if (hay.includes("demand")) return "/source/deck_demand.csv/SL06_R01";
  if (hay.includes("tariff")) return "/source/tariffs.csv/fresh";
  if (hay.includes("land") || hay.includes("investor")) return "/source/land_bank.csv/EST_SRICITY";
  if (hay.includes("billing") || hay.includes("arrear")) return "/source/billing_collections.csv/EST_SRICITY";
  if (hay.includes("project") || hay.includes("delay")) return "/source/project_progress.csv/PRJ_01";
  if (refs.length > 0) {
    return `/source/${encodeURIComponent(refs[0].dataset)}/${encodeURIComponent(refs[0].row_id)}`;
  }
  return "/source/deck_narrative.json/ROW_1";
}

function renderMarkdownHtml(rawText, msgId, sourceRefs = []) {
  const cleaned = cleanStrayMarkdown(rawText);
  let html = typeof marked !== "undefined" ? marked.parse(cleaned, { gfm: true, breaks: true }) : escapeHtml(cleaned);
  html = typeof DOMPurify !== "undefined" ? DOMPurify.sanitize(html) : html;

  const tmp = document.createElement("div");
  tmp.innerHTML = html;
  stripResidualAsterisks(tmp);

  tmp.querySelectorAll("table").forEach(tbl => {
    const wrap = document.createElement("div");
    wrap.className = "table-scroll";
    tbl.parentNode.insertBefore(wrap, tbl);
    wrap.appendChild(tbl);
  });

  // Neutralize ALL hrefs in bot responses so browser can NEVER redirect or 404
  tmp.querySelectorAll("a[href]").forEach(a => {
    const rawHref = a.getAttribute("href") || "";
    const path = normalizePathFromHref(rawHref);
    if (path.includes("/calc/")) {
      const calcId = path.slice(path.indexOf("/calc/") + 6);
      a.classList.add("calc-ref-link");
      a.setAttribute("data-calc-id", calcId);
      a.setAttribute("data-msg-id", msgId);
      a.setAttribute("role", "button");
      a.setAttribute("href", "javascript:void(0)");
      a.removeAttribute("target");
    } else {
      const srcPath = path.includes("/source/")
        ? path.slice(path.indexOf("/source/"))
        : resolveFallbackSourceUrl(a.textContent, rawHref, sourceRefs);
      a.classList.add("source-ref-link");
      a.setAttribute("data-source-url", srcPath);
      a.setAttribute("role", "button");
      a.setAttribute("href", "javascript:void(0)");
      a.removeAttribute("target");
    }
  });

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

function renderDerivedContent(data) {
  const flow = (data && data.decision_flow) || {};
  const st = flow.steps || {};
  const basis = flow.basis_of_selection || {};
  const makeChips = (arr, cls = "flow-chip") => (arr || []).map(x => `<span class="${cls}">${escapeHtml(x)}</span>`).join("");

  const s1 = st.step1_receive || {};
  const s2 = st.step2_check || {};
  const s3 = st.step3_identify || {};
  const s4 = st.step4_analyse || {};
  const s5 = Array.isArray(st.step5_recommend) ? st.step5_recommend : [];
  const s6 = st.step6_review || {};

  const s1Datasets = (s1.datasets && s1.datasets.length)
    ? `<div class="vstep-chips">${makeChips(s1.datasets, "flow-chip chip-dataset")}</div>`
    : `<span>Not available</span>`;

  const s3PillarsHtml = (s3.pillars && s3.pillars.length)
    ? `<ol class="vstep-ol">${s3.pillars.map(p => `<li><strong>${escapeHtml(p)}</strong></li>`).join("")}</ol>`
    : `<div class="vstep-text">Not available</div>`;

  const s3ModelsHtml = (s3.models && s3.models.length)
    ? `<ol class="vstep-ol">${s3.models.map(m => `<li><strong>${escapeHtml(m.name)}</strong> (${escapeHtml(m.type)})</li>`).join("")}</ol>`
    : `<div class="vstep-text">Not available</div>`;

  const s4ModelsHtml = (s4.models && s4.models.length)
    ? `<ol class="vstep-ol">${s4.models.map(m => `
        <li>
          <strong>${escapeHtml(m.name)}</strong>
          <div class="vstep-sublist">
            ${(m.tools && m.tools.length) ? `<div><span class="sub-k">Tools:</span> ${makeChips(m.tools, "flow-chip chip-tool")}</div>` : ""}
            <div><span class="sub-k">Inputs:</span> ${escapeHtml(m.inputs || "Not available")}</div>
            <div><span class="sub-k">Key assumptions:</span> ${escapeHtml(m.assumptions || "Not available")}</div>
            ${m.output ? `<div><span class="sub-k">Output:</span> ${escapeHtml(m.output)}</div>` : ""}
            ${m.note ? `<div><span class="sub-k">Note:</span> ${escapeHtml(m.note)}</div>` : ""}
          </div>
        </li>
      `).join("")}</ol>`
    : `<div class="vstep-text">Not available</div>`;

  const s4SeqHtml = s4.sequence ? `<div class="vstep-subline"><span class="sub-k">Model sequence:</span> ${escapeHtml(s4.sequence)}</div>` : "";
  const s4ScenHtml = (s4.scenarios && s4.scenarios.length)
    ? `<div class="vstep-subline"><span class="sub-k">Scenarios compared:</span> ${escapeHtml(s4.scenarios.join(", "))}</div>`
    : "";

  const s5Html = s5.length
    ? `<ol class="vstep-ol">${s5.map(r => `<li>${escapeHtml(r)}</li>`).join("")}</ol>`
    : `<div class="vstep-text">Not available</div>`;

  const s6AssumpHtml = (s6.assumptions && s6.assumptions.length && s6.assumptions[0] !== "Not available")
    ? `<ol class="vstep-ol">${s6.assumptions.map(a => `<li>${escapeHtml(a)}</li>`).join("")}</ol>`
    : `<span>Not available</span>`;

  const steps = [
    {
      title: "1. Receive Information",
      body: `
        <div class="vstep-sub">
          <div><span class="sub-k">Request:</span> ${escapeHtml(s1.request || "Not available")}</div>
          <div><span class="sub-k">Parameters:</span> ${escapeHtml(s1.parameters || "Not available")}</div>
          <div><span class="sub-k">Datasets:</span> ${s1Datasets}</div>
        </div>
      `
    },
    {
      title: "2. Check the Data",
      body: `
        <div class="vstep-sub">
          <div><span class="sub-k">Availability:</span> ${escapeHtml(s2.availability || "Not available")}</div>
          <div><span class="sub-k">Flagged values:</span> ${escapeHtml(s2.flagged || "No data check recorded")}</div>
        </div>
      `
    },
    {
      title: "3. Identify the Decision and Models",
      body: `
        <div class="vstep-sub">
          <div class="sub-k">Business Pillars</div>
          ${s3PillarsHtml}
          <div class="sub-k" style="margin-top:6px;">Models Selected</div>
          ${s3ModelsHtml}
        </div>
      `
    },
    {
      title: "4. Analyse Options",
      body: `
        <div class="vstep-sub">
          ${s4ModelsHtml}
          ${s4SeqHtml}
          ${s4ScenHtml}
        </div>
      `
    },
    {
      title: "5. Generate Recommendations",
      body: `<div class="vstep-sub">${s5Html}</div>`
    },
    {
      title: "6. Review and Update",
      body: `
        <div class="vstep-sub">
          <div class="vstep-text">${escapeHtml(s6.fixed_note || "Results and assumptions are for review by authorised APIIC officials. Final decisions rest with them.")}</div>
          <div style="margin-top:5px;"><span class="sub-k">Assumptions to validate:</span> ${s6AssumpHtml}</div>
        </div>
      `
    }
  ];

  const flowHtml = `
    <div class="vflow-vertical">
      ${steps.map((stItem, idx) => `
        <div class="vstep-card">
          <div class="vstep-heading"><strong>${escapeHtml(stItem.title)}</strong></div>
          ${stItem.body}
        </div>
        ${idx < steps.length - 1 ? '<div class="vstep-arrow" aria-hidden="true">&#8595;</div>' : ""}
      `).join("")}
    </div>
  `;

  const renderBasisItems = (arr) => (arr || []).map(item => {
    if (typeof item === "string") return `<li>${escapeHtml(item)}</li>`;
    return `<li><strong>${escapeHtml(item.name)}</strong>: ${escapeHtml(item.reason)}</li>`;
  }).join("");

  const basisPillarsHtml = renderBasisItems(basis.pillars);
  const basisModelsHtml = renderBasisItems(basis.models);

  const basisHtml = (basisPillarsHtml || basisModelsHtml) ? `
    <div class="rationale-box">
      <div class="rationale-title"><strong>Basis of Selection</strong></div>
      ${basisPillarsHtml ? `<div class="rationale-group"><div class="rationale-sub">Business Pillars Applied</div><ol class="vstep-ol">${basisPillarsHtml}</ol></div>` : ""}
      ${basisModelsHtml ? `<div class="rationale-group"><div class="rationale-sub">Models Applied</div><ol class="vstep-ol">${basisModelsHtml}</ol></div>` : ""}
    </div>
  ` : "";

  const toolsJson = escapeHtml(JSON.stringify((data && data.tool_calls) || [], null, 2));
  const traceHtml = `
    <details class="trace-details">
      <summary class="trace-summary">Technical trace</summary>
      <pre class="trace-box">${toolsJson}</pre>
    </details>
  `;

  return flowHtml + basisHtml + traceHtml;
}

function openDerivedDrawer() {
  closeSourceDrawer();
  const drawer = document.getElementById("derived-drawer");
  const reopenBtn = document.getElementById("derived-reopen-btn");
  if (drawer) {
    drawer.classList.add("open");
    drawer.setAttribute("aria-hidden", "false");
  }
  if (reopenBtn) reopenBtn.setAttribute("hidden", "");
}

function closeDerivedDrawer() {
  const drawer = document.getElementById("derived-drawer");
  const reopenBtn = document.getElementById("derived-reopen-btn");
  if (drawer) {
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  }
  if (reopenBtn && window.__CURRENT_DERIVED_ID) {
    reopenBtn.removeAttribute("hidden");
  }
}

function showDerivedForMessage(msgId) {
  const data = window.__MSG_DERIVATIONS[msgId];
  const bodyEl = document.getElementById("derived-drawer-body");
  if (!data || !bodyEl) return;
  window.__CURRENT_DERIVED_ID = msgId;
  bodyEl.innerHTML = renderDerivedContent(data);
  bodyEl.scrollTop = 0;

  if (window.innerWidth > 900) {
    openDerivedDrawer();
  } else {
    closeDerivedDrawer();
  }
}

function renderEmptyPrompts() {
  const cardsHtml = PRELOADED_PROMPTS.map((p, idx) => `
    <button type="button" class="prompt-card" onclick="usePromptByIndex(${idx})">
      <span class="prompt-desc">${escapeHtml(p.prompt)}</span>
    </button>
  `).join("");

  chatHistory.innerHTML = `
    <div id="empty-prompts-state" class="welcome-wrap">
      <h1 class="welcome-heading">APIIC Water and Infra Planning Agent</h1>
      <div class="empty-prompts-grid">${cardsHtml}</div>
    </div>
  `;
}

function removeEmptyState() {
  const el = document.getElementById("empty-prompts-state");
  if (el) el.remove();
}

function startNewChat() {
  if (window.__ACTIVE_CHAT_ABORT) {
    window.__ACTIVE_CHAT_ABORT.abort();
    window.__ACTIVE_CHAT_ABORT = null;
  }
  if (window.__ACTIVE_STEP_TIMER) {
    clearTimeout(window.__ACTIVE_STEP_TIMER);
    window.__ACTIVE_STEP_TIMER = null;
  }
  window.__IS_STREAMING = false;
  userScrolledUp = false;
  hideRecommendations();
  chatInput.value = "";
  chatInput.style.height = "auto";
  updateSendState();
  closeSourceDrawer();
  window.__CURRENT_DERIVED_ID = null;
  closeDerivedDrawer();
  const reopenBtn = document.getElementById("derived-reopen-btn");
  if (reopenBtn) reopenBtn.setAttribute("hidden", "");
  renderEmptyPrompts();
  chatInput.focus();
}

function usePromptByIndex(idx) {
  const item = PRELOADED_PROMPTS[idx];
  if (!item) return;
  chatInput.value = item.prompt;
  updateSendState();
  sendChat();
}

function scrollToBottom(force = false) {
  if (!chatHistory) return;
  if (!force && userScrolledUp) return;
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  chatHistory.scrollTo({ top: chatHistory.scrollHeight, behavior: reduced ? "auto" : "smooth" });
}

function appendUserMessage(text) {
  removeEmptyState();
  userScrolledUp = false;
  const row = document.createElement("div");
  row.className = "msg-row msg-row-user";
  row.innerHTML = `<div class="bubble-user">${escapeHtml(text)}</div>`;
  chatHistory.appendChild(row);
  scrollToBottom(true);
}

function createStatusBox(onRetry) {
  const row = document.createElement("div");
  row.className = "msg-row msg-row-bot";
  row.innerHTML = `
    <div class="bot-avatar" aria-hidden="true">A</div>
    <div class="bubble-bot">
      <div class="sr-only" aria-live="polite"></div>
      <div class="status-box">
        <span class="status-icon" aria-hidden="true"><span class="status-ring"></span></span>
        <div class="status-line is-active">
          <span class="status-stage">Prompt received</span>
          <span class="status-detail"></span>
        </div>
      </div>
      <div class="stream-output-body" hidden></div>
      <div class="final-answer-body" hidden></div>
    </div>
  `;
  chatHistory.appendChild(row);
  scrollToBottom();

  const liveEl = row.querySelector("[aria-live='polite']");
  const statusBoxEl = row.querySelector(".status-box");
  const statusIconEl = row.querySelector(".status-icon");
  let statusLineEl = row.querySelector(".status-line");
  const warnSvg = `<span class="status-warn-icon"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg></span>`;
  const streamEl = row.querySelector(".stream-output-body");
  const finalEl = row.querySelector(".final-answer-body");
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const clearTimer = () => {
    if (window.__ACTIVE_STEP_TIMER) {
      clearTimeout(window.__ACTIVE_STEP_TIMER);
      window.__ACTIVE_STEP_TIMER = null;
    }
  };

  const armLongWaitTimer = (stageName) => {
    clearTimer();
    window.__ACTIVE_STEP_TIMER = setTimeout(() => {
      if (!statusBoxEl || !statusBoxEl.isConnected) return;
      setLineContent(stageName, "Still working. This request needs more time.", false);
    }, 20000);
  };

  const setLineContent = (stage, detail, isWarning) => {
    const cleanStage = String(stage || "").trim();
    const cleanDetail = String(detail || "").trim();
    if (liveEl) {
      liveEl.textContent = cleanDetail ? `${cleanStage}: ${cleanDetail}` : cleanStage;
    }

    const applyText = () => {
      if (!statusLineEl) return;
      if (statusIconEl) {
        statusIconEl.innerHTML = isWarning ? warnSvg : '<span class="status-ring"></span>';
      }
      statusLineEl.className = "status-line " + (isWarning ? "is-warning" : "is-active");
      const stageSpan = statusLineEl.querySelector(".status-stage");
      const detailSpan = statusLineEl.querySelector(".status-detail");
      if (stageSpan) stageSpan.textContent = cleanDetail ? `${cleanStage}: ` : cleanStage;
      if (detailSpan) detailSpan.textContent = cleanDetail;
    };

    if (reducedMotion) {
      applyText();
      return;
    }

    statusLineEl.classList.remove("is-entering");
    statusLineEl.classList.add("is-leaving");
    setTimeout(() => {
      if (!statusBoxEl.isConnected) return;
      applyText();
      statusLineEl.classList.remove("is-leaving");
      statusLineEl.classList.add("is-entering");
    }, 110);
  };

  const showStatus = (stage, detail, isWarning = false) => {
    if (!statusBoxEl.isConnected) return;
    setLineContent(stage, detail, isWarning);
    armLongWaitTimer(stage);
    scrollToBottom();
  };

  const removeBoxForOutput = () => {
    clearTimer();
    if (statusBoxEl && statusBoxEl.isConnected) {
      statusBoxEl.remove();
    }
  };

  const appendOutputChunk = (text) => {
    removeBoxForOutput();
    if (!text) return;
    streamEl.removeAttribute("hidden");
    streamEl.textContent += text;
    scrollToBottom();
  };

  const finishWithPayload = (data) => {
    removeBoxForOutput();
    streamEl.setAttribute("hidden", "");
    streamEl.textContent = "";

    const msgId = "msg-" + Date.now() + "-" + Math.floor(Math.random() * 1000);
    const calcs = data.calculations || [];
    window.__MSG_CALCS[msgId] = calcs;
    window.__MSG_DERIVATIONS[msgId] = data;

    let bodyHtml = renderMarkdownHtml(data.answer || data.error || "No response.", msgId, data.source_refs || []);
    const refs = Array.isArray(data.source_refs) ? data.source_refs : [];
    if (refs.length && !bodyHtml.includes("data-source-url")) {
      const chips = refs.slice(0, 6).map(r => {
        const u = `/source/${encodeURIComponent(r.dataset)}/${encodeURIComponent(r.row_id)}`;
        return `<a href="javascript:void(0)" role="button" class="source-ref-link" data-source-url="${u}">${escapeHtml(r.ref_id)} — ${escapeHtml(r.dataset)}</a>`;
      }).join(" ");
      bodyHtml += `<div class="response-section response-section-sources"><h2>Sources</h2><p>${chips}</p></div>`;
    }
    const noticeHtml = data.llm_notice ? `<div class="llm-notice">${escapeHtml(data.llm_notice)}</div>` : "";
    const calcBarHtml = calcs.length
      ? `<div class="disclosure-bar"><div class="disclosure-actions"><button class="btn-disclosure" type="button" onclick="openCalcDrawer('${msgId}', '${escapeHtml(calcs[0].calc_id)}')">Calculation &amp; Steps (${calcs.length})</button></div></div>`
      : "";

    finalEl.innerHTML = `
      ${noticeHtml}
      <div class="markdown-body">${bodyHtml}</div>
      ${calcBarHtml}
    `;
    finalEl.removeAttribute("hidden");
    if (liveEl) liveEl.textContent = "Response complete.";
    scrollToBottom();
    showDerivedForMessage(msgId);
  };

  const failCompletely = (message) => {
    clearTimer();
    const errDiv = document.createElement("div");
    errDiv.className = "status-error-box";
    errDiv.innerHTML = `
      <div>${escapeHtml(message || "Unable to complete this request. Please try again.")}</div>
      <button type="button" class="btn-try-again">Try again</button>
    `;
    const retryBtn = errDiv.querySelector(".btn-try-again");
    if (retryBtn && typeof onRetry === "function") {
      retryBtn.addEventListener("click", () => {
        row.remove();
        onRetry();
      });
    }
    if (statusBoxEl && statusBoxEl.isConnected) {
      statusBoxEl.replaceWith(errDiv);
    } else {
      row.querySelector(".bubble-bot").appendChild(errDiv);
    }
    if (liveEl) liveEl.textContent = message || "Unable to complete this request.";
    scrollToBottom();
  };

  return {
    row,
    showStatus,
    appendOutputChunk,
    finishWithPayload,
    failCompletely,
    cleanup: () => {
      clearTimer();
      row.remove();
    }
  };
}

function toggleDerivedPanel(btn, panelId) {
  const panel = document.getElementById(panelId);
  if (!panel) return;
  const isHidden = panel.hasAttribute("hidden");
  if (isHidden) {
    panel.removeAttribute("hidden");
    btn.setAttribute("aria-expanded", "true");
  } else {
    panel.setAttribute("hidden", "");
    btn.setAttribute("aria-expanded", "false");
  }
}

function appendBotMessage(data) {
  const row = document.createElement("div");
  row.className = "msg-row msg-row-bot";
  const msgId = "msg-" + Date.now() + "-" + Math.floor(Math.random() * 1000);
  const calcs = data.calculations || [];
  window.__MSG_CALCS[msgId] = calcs;
  window.__MSG_DERIVATIONS[msgId] = data;

  let bodyHtml = renderMarkdownHtml(data.answer || data.error || "No response.", msgId, data.source_refs || []);
  const refs = Array.isArray(data.source_refs) ? data.source_refs : [];
  if (refs.length && !bodyHtml.includes("data-source-url")) {
    const chips = refs.slice(0, 6).map(r => {
      const u = `/source/${encodeURIComponent(r.dataset)}/${encodeURIComponent(r.row_id)}`;
      return `<a href="javascript:void(0)" role="button" class="source-ref-link" data-source-url="${u}">${escapeHtml(r.ref_id)} — ${escapeHtml(r.dataset)}</a>`;
    }).join(" ");
    bodyHtml += `<div class="response-section response-section-sources"><h2>Sources</h2><p>${chips}</p></div>`;
  }
  const noticeHtml = data.llm_notice ? `<div class="llm-notice">${escapeHtml(data.llm_notice)}</div>` : "";

  const calcBarHtml = calcs.length
    ? `<div class="disclosure-bar"><div class="disclosure-actions"><button class="btn-disclosure" type="button" onclick="openCalcDrawer('${msgId}', '${escapeHtml(calcs[0].calc_id)}')">Calculation &amp; Steps (${calcs.length})</button></div></div>`
    : "";

  row.innerHTML = `
    <div class="bot-avatar" aria-hidden="true">A</div>
    <div class="bubble-bot">
      ${noticeHtml}
      <div class="markdown-body">${bodyHtml}</div>
      ${calcBarHtml}
    </div>
  `;
  chatHistory.appendChild(row);
  scrollToBottom();
  showDerivedForMessage(msgId);
}

async function openSourceDrawer(url, fromCalc = false) {
  const drawer = document.getElementById("source-drawer");
  const eyebrowEl = document.getElementById("source-drawer-eyebrow");
  const titleEl = document.getElementById("source-drawer-title");
  const metaEl = document.getElementById("source-drawer-meta");
  const bodyEl = document.getElementById("source-drawer-body");

  if (!fromCalc) window.__LAST_CALC_NAV = null;

  closeDerivedDrawer();
  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  eyebrowEl.textContent = "VERIFIED CSV & DOCUMENT SOURCE";
  titleEl.textContent = "Loading source...";
  metaEl.innerHTML = "";
  bodyEl.innerHTML = '<p class="drawer-empty">Fetching CSV file, layman description, and exact row...</p>';

  try {
    const resp = await fetch(url);
    const rawText = await resp.text();
    let data;
    try {
      data = JSON.parse(rawText);
    } catch {
      titleEl.textContent = "Source Preview Unavailable";
      bodyEl.innerHTML = `<div class="csv-desc-card"><strong>Source endpoint returned non-JSON (HTTP ${resp.status})</strong><div>Requested: ${escapeHtml(url)}</div></div>`;
      return;
    }
    if (!resp.ok || data.error) {
      titleEl.textContent = "Source Not Found";
      bodyEl.innerHTML = `<p class="drawer-empty">${escapeHtml(data.error || "Unable to load source.")}</p>`;
      return;
    }

    titleEl.textContent = data.layman_name || data.document_name || data.dataset;
    const slideBadge = data.slide_number ? ` · Slide ${escapeHtml(data.slide_number)}` : "";
    metaEl.innerHTML = `Source Origin: <strong>${escapeHtml(data.document_name || data.dataset)}</strong> · Row: <strong>${escapeHtml(data.row_id || data.target_row_id)}</strong>${slideBadge} (${escapeHtml(data.total_rows || 0)} rows)`;

    const backBtnHtml = window.__LAST_CALC_NAV
      ? `<button type="button" class="drawer-back-btn" onclick="openCalcDrawer('${escapeHtml(window.__LAST_CALC_NAV.msgId)}', '${escapeHtml(window.__LAST_CALC_NAV.calcId)}')">← Back to calculation steps</button>`
      : "";

    const originText = data.slide_number
      ? `Extracted from KPMG Strategy Deck (APIIC - Draft_CETP_Information.pdf, Slide ${escapeHtml(data.slide_number)}) into ${escapeHtml(data.dataset)}.`
      : `Stored in verified APIIC dataset ${escapeHtml(data.document_name || data.dataset)}.`;
    const descHtml = `<div class="csv-desc-card"><strong>What this source is</strong><div>${escapeHtml(data.description || "Verified APIIC planning dataset.")}</div><div style="margin-top:6px;"><strong>Where it came from:</strong> ${originText}</div></div>`;

    const excerptHtml = data.exact_excerpt
      ? `<div class="excerpt-box"><strong>Extracted Source Line</strong><div>${escapeHtml(data.exact_excerpt)}</div></div>`
      : "";

    const cols = data.columns || [];
    const rows = data.rows || [];
    let csvTableHtml = '';
    if (data.is_json) {
      csvTableHtml = '';
    } else if (cols.length && rows.length) {
      const ths = cols.map(c => `<th>${escapeHtml(c)}</th>`).join("");
      const trs = rows.map((r, i) => {
        const isHit = i === data.highlight_index || String(r.row_id) === String(data.row_id || data.target_row_id);
        const tds = cols.map(c => `<td>${escapeHtml(r[c] ?? "")}</td>`).join("");
        return `<tr class="${isHit ? "highlighted-row" : ""}">${tds}</tr>`;
      }).join("");
      csvTableHtml = `
        <div><strong>CSV File Preview</strong></div>
        <div class="csv-table-wrap">
          <table class="csv-table">
            <thead><tr>${ths}</tr></thead>
            <tbody>${trs}</tbody>
          </table>
        </div>
      `;
    }

    bodyEl.innerHTML = backBtnHtml + descHtml + excerptHtml + csvTableHtml;
    const hitRow = bodyEl.querySelector("tr.highlighted-row");
    if (hitRow) hitRow.scrollIntoView({ block: "nearest" });
  } catch (err) {
    titleEl.textContent = "Source Error";
    bodyEl.innerHTML = `<p class="drawer-empty">${escapeHtml(err.message)}</p>`;
  }
}

function openCalcDrawer(msgId, calcId) {
  const drawer = document.getElementById("source-drawer");
  const eyebrowEl = document.getElementById("source-drawer-eyebrow");
  const titleEl = document.getElementById("source-drawer-title");
  const metaEl = document.getElementById("source-drawer-meta");
  const bodyEl = document.getElementById("source-drawer-body");

  let list = window.__MSG_CALCS[msgId] || [];
  let calc = list.find(c => c.calc_id === calcId);
  if (!calc) {
    for (const [mId, arr] of Object.entries(window.__MSG_CALCS)) {
      const found = (arr || []).find(c => c.calc_id === calcId);
      if (found) {
        calc = found;
        msgId = mId;
        break;
      }
    }
  }

  closeDerivedDrawer();
  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  eyebrowEl.textContent = "CALCULATION & DEDUCTION STEPS";

  if (!calc) {
    titleEl.textContent = "Calculation Details";
    metaEl.innerHTML = "";
    bodyEl.innerHTML = '<p class="drawer-empty">Detailed formula metadata is available in the Analysis section.</p>';
    return;
  }

  window.__LAST_CALC_NAV = { msgId, calcId };
  titleEl.textContent = calc.label || "Calculated Value";
  metaEl.innerHTML = `Classification: <strong>${escapeHtml(calc.type || "Calculated Value")}</strong> · Result: <strong>${escapeHtml(calc.result)}</strong>`;

  const inputsHtml = (calc.inputs || []).map(inp => {
    const srcLink = inp.ref
      ? `<a href="javascript:void(0)" role="button" class="source-ref-link" data-source-url="/source/${encodeURIComponent(inp.ref.dataset)}/${encodeURIComponent(inp.ref.row_id)}" data-from-calc="true">${escapeHtml(inp.ref.dataset)} (${escapeHtml(inp.ref.ref_id)})</a>`
      : '<span>User / Model Input</span>';
    return `
      <div class="source-row-card">
        <div class="source-kv-grid">
          <div class="source-k">${escapeHtml(inp.name)}</div>
          <div class="source-v"><strong>${escapeHtml(inp.value)}</strong> (${escapeHtml(inp.type || "Input")}) · ${srcLink}</div>
        </div>
      </div>
    `;
  }).join("");

  const stepsHtml = (calc.steps || []).map(st => `<li>${escapeHtml(st)}</li>`).join("");

  bodyEl.innerHTML = `
    <div class="calc-box">
      <strong>Formula / Deduction Rule</strong>
      <div>${escapeHtml(calc.formula)}</div>
    </div>
    <div><strong>Inputs &amp; Clickable CSV Sources</strong></div>
    ${inputsHtml}
    <div><strong>Step-by-Step Derivation</strong></div>
    <ol class="drawer-steps">${stepsHtml}</ol>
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
  const anyMdLink = e.target.closest(".markdown-body a");
  if (anyMdLink && !anyMdLink.hasAttribute("data-source-url") && !anyMdLink.hasAttribute("data-calc-id")) {
    e.preventDefault();
    e.stopPropagation();
    openSourceDrawer(resolveFallbackSourceUrl(anyMdLink.textContent, anyMdLink.getAttribute("href"), []), false);
    return;
  }
  const srcLink = e.target.closest("a[data-source-url], a[href*='/source/']");
  if (srcLink) {
    e.preventDefault();
    e.stopPropagation();
    const url = srcLink.getAttribute("data-source-url") || normalizePathFromHref(srcLink.getAttribute("href"));
    const fromCalc = srcLink.getAttribute("data-from-calc") === "true";
    openSourceDrawer(url, fromCalc);
    return;
  }
  const calcLink = e.target.closest("a[data-calc-id], a[href*='/calc/']");
  if (calcLink) {
    e.preventDefault();
    e.stopPropagation();
    const calcId = calcLink.getAttribute("data-calc-id") || normalizePathFromHref(calcLink.getAttribute("href")).replace("/calc/", "");
    openCalcDrawer(calcLink.getAttribute("data-msg-id"), calcId);
  }
});

function updateSendState() {
  sendBtn.disabled = window.__IS_STREAMING || chatInput.value.trim().length === 0;
}

function autoGrowTextarea() {
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(chatInput.scrollHeight, 96) + "px";
}

async function runChatStream(q, useLlm) {
  if (window.__ACTIVE_CHAT_ABORT) {
    window.__ACTIVE_CHAT_ABORT.abort();
  }
  const abortCtrl = new AbortController();
  window.__ACTIVE_CHAT_ABORT = abortCtrl;
  window.__IS_STREAMING = true;
  updateSendState();

  const box = createStatusBox(() => runChatStream(q, useLlm));
  let completedPayload = null;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const minStageMs = reducedMotion ? 0 : 400;

  // Queue status events so each is readable (>= 400ms), but NEVER delay output/complete
  const statusQueue = [];
  let statusRunning = false;
  let outputStarted = false;
  let statusTimer = null;

  const stopStatusQueue = () => {
    statusQueue.length = 0;
    if (statusTimer) {
      clearTimeout(statusTimer);
      statusTimer = null;
    }
    statusRunning = false;
  };

  const pumpStatusQueue = () => {
    if (statusRunning || outputStarted || abortCtrl.signal.aborted) return;
    if (statusQueue.length === 0) return;
    statusRunning = true;
    const ev = statusQueue.shift();
    box.showStatus(ev.stage, ev.detail, Boolean(ev.is_warning));
    statusTimer = setTimeout(() => {
      statusTimer = null;
      statusRunning = false;
      pumpStatusQueue();
    }, minStageMs);
  };

  const handleEvent = (ev) => {
    if (!ev || !ev.type || abortCtrl.signal.aborted) return;
    if (ev.type === "status") {
      if (!outputStarted) {
        statusQueue.push(ev);
        pumpStatusQueue();
      }
    } else if (ev.type === "output_chunk") {
      outputStarted = true;
      stopStatusQueue();
      box.appendOutputChunk(ev.text);
    } else if (ev.type === "complete") {
      outputStarted = true;
      stopStatusQueue();
      completedPayload = ev.payload;
      box.finishWithPayload(ev.payload);
    } else if (ev.type === "fatal_error") {
      outputStarted = true;
      stopStatusQueue();
      box.failCompletely(ev.message);
    }
  };

  try {
    const resp = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, direct_mode: !useLlm }),
      signal: abortCtrl.signal
    });
    if (!resp.ok || !resp.body) {
      stopStatusQueue();
      box.failCompletely(`Server returned an error (HTTP ${resp.status}). Please try again.`);
      return;
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split("\n\n");
      buffer = frames.pop() || "";
      for (const frame of frames) {
        for (const line of frame.split("\n")) {
          if (line.startsWith("data: ")) {
            try {
              handleEvent(JSON.parse(line.slice(6)));
            } catch {
              // ignore malformed partial frame
            }
          }
        }
      }
    }
    if (buffer.trim()) {
      for (const line of buffer.split("\n")) {
        if (line.startsWith("data: ")) {
          try {
            handleEvent(JSON.parse(line.slice(6)));
          } catch {
            // ignore
          }
        }
      }
    }
    if (!abortCtrl.signal.aborted && !completedPayload && !box.row.querySelector(".status-error-box")) {
      stopStatusQueue();
      box.failCompletely("Connection ended before a complete answer was received.");
    }
  } catch (err) {
    stopStatusQueue();
    if (err && err.name === "AbortError") {
      box.cleanup();
      return;
    }
    box.failCompletely("Network error: " + (err && err.message ? err.message : "Unable to reach server."));
  } finally {
    stopStatusQueue();
    if (window.__ACTIVE_CHAT_ABORT === abortCtrl) {
      window.__ACTIVE_CHAT_ABORT = null;
    }
    window.__IS_STREAMING = false;
    updateSendState();
    chatInput.focus();
  }
}

async function sendChat() {
  const q = chatInput.value.trim();
  if (!q || window.__IS_STREAMING) return;

  const useLlm = llmModeToggle ? llmModeToggle.checked : false;
  appendUserMessage(q);
  hideRecommendations();
  chatInput.value = "";
  chatInput.style.height = "auto";
  await runChatStream(q, useLlm);
}

if (llmModeToggle) {
  llmModeToggle.addEventListener("change", () => {
    updateAiModeLabel();
    if (chatInput.value.trim().length >= 2) fetchRecommendations(chatInput.value);
  });
}


const recBar = document.getElementById("rec-bar");
let recDebounceTimer = null;

function hideRecommendations() {
  if (recBar) {
    recBar.classList.add("hidden");
    recBar.innerHTML = "";
  }
}

async function fetchRecommendations(q) {
  if (!recBar) return;
  const trimmed = (q || "").trim();
  if (trimmed.length < 2) {
    hideRecommendations();
    return;
  }
  const mode = llmModeToggle && llmModeToggle.checked ? "ai" : "non_ai";
  try {
    const r = await fetch(`/api/recommendations?q=${encodeURIComponent(trimmed)}&mode=${mode}`);
    if (!r.ok) return;
    const data = await r.json();
    const recs = data.recommendations || [];
    if (!recs.length) {
      hideRecommendations();
      return;
    }
    const topicLabel = escapeHtml(data.detected_topic || "Suggestions");
    const searchIcon = `<svg class="rec-search-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>`;
    const itemsHtml = recs.map((item, idx) => `
      <button type="button" class="rec-item" data-rec-idx="${idx}">
        <span class="rec-item-left">${searchIcon}<span class="rec-item-q">${escapeHtml(item.question)}</span></span>
      </button>
    `).join("");
    recBar.innerHTML = `
      <div class="rec-bar-header">
        <span>Suggested Executive Questions</span>
        <button type="button" class="rec-close-btn" onclick="hideRecommendations()" aria-label="Hide suggestions">✕</button>
      </div>
      <div class="rec-list">${itemsHtml}</div>
    `;
    recBar.querySelectorAll(".rec-item").forEach((btn, idx) => {
      btn.addEventListener("click", () => {
        const chosen = recs[idx].question;
        chatInput.value = chosen;
        autoGrowTextarea();
        updateSendState();
        hideRecommendations();
        sendChat();
      });
    });
    recBar.classList.remove("hidden");
  } catch {
    hideRecommendations();
  }
}

chatInput.addEventListener("input", () => {
  autoGrowTextarea();
  updateSendState();
  clearTimeout(recDebounceTimer);
  recDebounceTimer = setTimeout(() => fetchRecommendations(chatInput.value), 160);
});

chatInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    if (!sendBtn.disabled) sendChat();
  }
});

updateAiModeLabel();
renderEmptyPrompts();
updateSendState();

window.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  const presetQ = params.get("q");
  if (presetQ && presetQ.trim()) {
    chatInput.value = presetQ.trim();
    autoGrowTextarea();
    updateSendState();
    sendChat();
  }
});
