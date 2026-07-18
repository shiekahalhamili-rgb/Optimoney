// ===========================================================
// main.js — app state, shared DOM refs, startup, upload modal,
// language switching, customer selection. Loaded last so every
// other module's functions are already defined when init() runs.
// ===========================================================

const API_BASE = (location.protocol === "file:") ? "http://localhost:8000" : "";

const state = {
  customers: [],
  currentCustomer: null,
  language: "en",
  lineChart: null,
  doughnutChart: null,
  lastDashboard: null,
};

const el = {
  sidebarToggle: document.getElementById("sidebar-toggle"),
  chatToggle: document.getElementById("chat-toggle"),
  drawerBackdrop: document.getElementById("drawer-backdrop"),
  sidebar: document.getElementById("sidebar"),
  chatPanel: document.getElementById("chat-panel"),

  langToggle: document.getElementById("lang-toggle"),
  uploadBtn: document.getElementById("upload-btn"),
  uploadModal: document.getElementById("upload-modal"),
  uploadModalClose: document.getElementById("upload-modal-close"),
  dropzone: document.getElementById("dropzone"),
  fileInput: document.getElementById("file-input"),
  uploadProgress: document.getElementById("upload-progress"),

  customerSelect: document.getElementById("customer-select"),
  datasetBadge: document.getElementById("dataset-badge"),

  emptyState: document.getElementById("empty-state"),
  dashboardContent: document.getElementById("dashboard-content"),
  loadingOverlay: document.getElementById("loading-overlay"),

  walletBalance: document.getElementById("metric-balance"),
  walletCustomerId: document.getElementById("wallet-customer-id"),
  walletRisk: document.getElementById("wallet-risk"),

  metricIncome: document.getElementById("metric-income"),
  metricExpenses: document.getElementById("metric-expenses"),
  metricSavings: document.getElementById("metric-savings"),

  metricHealth: document.getElementById("metric-health"),
  healthBand: document.getElementById("health-band"),
  healthSub: document.getElementById("health-sub"),
  healthGaugeFill: document.getElementById("health-gauge-fill"),

  eomCard: document.getElementById("eom-card"),
  metricEom: document.getElementById("metric-eom"),
  eomTrendBadge: document.getElementById("eom-trend-badge"),
  eomConfidenceBadge: document.getElementById("eom-confidence-badge"),

  insightsList: document.getElementById("insights-list"),
  recommendationsList: document.getElementById("recommendations-list"),
  transactionsList: document.getElementById("transactions-list"),

  goalForm: document.getElementById("goal-form"),
  goalName: document.getElementById("goal-name"),
  goalAmount: document.getElementById("goal-amount"),
  goalDate: document.getElementById("goal-date"),
  goalResult: document.getElementById("goal-result"),
  goalProgressFill: document.getElementById("goal-progress-fill"),
  goalMonthly: document.getElementById("goal-monthly"),
  goalWeekly: document.getElementById("goal-weekly"),
  goalDaily: document.getElementById("goal-daily"),
  goalCompletion: document.getElementById("goal-completion"),
  goalFeasibility: document.getElementById("goal-feasibility"),
  goalAiNote: document.getElementById("goal-ai-note"),

  whatifForm: document.getElementById("whatif-form"),
  whatifInput: document.getElementById("whatif-input"),
  whatifChips: document.getElementById("whatif-chips"),
  whatifResult: document.getElementById("whatif-result"),
  whatifVerdict: document.getElementById("whatif-verdict"),
  whatifAssumption: document.getElementById("whatif-assumption"),
  whatifBeforeBalance: document.getElementById("whatif-before-balance"),
  whatifBeforeScore: document.getElementById("whatif-before-score"),
  whatifAfterBalance: document.getElementById("whatif-after-balance"),
  whatifAfterScore: document.getElementById("whatif-after-score"),
  whatifSavingsDiff: document.getElementById("whatif-savings-diff"),

  chatMessages: document.getElementById("chat-messages"),
  chatForm: document.getElementById("chat-form"),
  chatInput: document.getElementById("chat-input"),
  chatSuggestions: document.getElementById("chat-suggestions"),

  toastContainer: document.getElementById("toast-container"),

  ollamaIndicator: document.getElementById("ollama-indicator"),
  ollamaIndicatorText: document.getElementById("ollama-indicator-text"),
};

// ---------------------------------------------------------------------------
// Toasts
// ---------------------------------------------------------------------------
function showToast(message, type = "info", duration = 4200) {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  el.toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    setTimeout(() => toast.remove(), 250);
  }, duration);
}

// ---------------------------------------------------------------------------
// Error localization — some backend errors are already returned in the
// active language, others (Ollama connection errors) are always English.
// ---------------------------------------------------------------------------
const ARABIC_CHARS = /[\u0600-\u06FF]/;

function localizeError(rawMessage, fallbackKey = "errGeneric") {
  if (!rawMessage) return t(fallbackKey);
  if (state.language === "ar" && ARABIC_CHARS.test(rawMessage)) return rawMessage;
  if (state.language === "en" && !ARABIC_CHARS.test(rawMessage)) return rawMessage;

  if (/no dataset loaded|no data loaded/i.test(rawMessage)) return t("errNoData");
  if (/not found/i.test(rawMessage)) return t("errCustomerNotFound");
  if (/ollama server|connection|could not reach/i.test(rawMessage)) return t("toastOllamaDown");
  if (/not installed locally|model.*not found/i.test(rawMessage)) return t("toastModelMissing");
  if (/\.xlsx|\.csv/i.test(rawMessage)) return t("toastInvalidFile");
  return t(fallbackKey);
}

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

// ---------------------------------------------------------------------------
// Language switching
// ---------------------------------------------------------------------------
function setLanguage(lang) {
  state.language = lang;
  document.documentElement.setAttribute("lang", lang);
  document.documentElement.setAttribute("dir", lang === "ar" ? "rtl" : "ltr");

  el.langToggle.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
  });

  applyTranslations();

  if (state.currentCustomer) {
    refreshDashboard(state.currentCustomer, { silent: true });
  }
}

el.langToggle.addEventListener("click", (e) => {
  const btn = e.target.closest(".lang-btn");
  if (!btn) return;
  setLanguage(btn.dataset.lang);
});

// ---------------------------------------------------------------------------
// Startup
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
  applyTranslations();
  checkOllamaHealth();
  bindGoalForm();
  bindWhatIfForm();
  bindChat();
  bindSidebarNav();

  el.loadingOverlay.classList.remove("hidden");
  try {
    const status = await fetchJSON(`${API_BASE}/api/status`);
    if (status.loaded && status.customers.length) {
      state.customers = status.customers;
      populateCustomerSelect(status.customers);
      renderDatasetBadge(status.dataset_name, status.data_quality);
      await selectCustomer(status.customers[0]);
      showDashboard();
    } else {
      showEmptyState();
    }
  } catch (err) {
    showEmptyState();
    showToast(localizeError(err.message, "errNetwork"), "error");
  } finally {
    el.loadingOverlay.classList.add("hidden");
  }
});

async function checkOllamaHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    if (!data.ollama_running) {
      el.ollamaIndicator.classList.add("offline");
      showToast(t("toastOllamaDown"), "error", 6000);
    } else if (!data.model_available) {
      el.ollamaIndicator.classList.add("offline");
      showToast(`${t("toastModelMissing")} (${data.model})`, "error", 6000);
    } else {
      el.ollamaIndicator.classList.add("online");
    }
  } catch {
    el.ollamaIndicator.classList.add("offline");
  }
}

function showDashboard() {
  el.emptyState.classList.add("hidden");
  el.dashboardContent.classList.remove("hidden");
}

function showEmptyState() {
  el.emptyState.classList.remove("hidden");
  el.dashboardContent.classList.add("hidden");
}

function renderDatasetBadge(name, report) {
  if (!name) { el.datasetBadge.textContent = ""; return; }
  const rows = report ? report.kept_rows.toLocaleString() : "";
  el.datasetBadge.innerHTML = `${name}${rows ? `<br>${rows} transactions` : ""}`;
}

// ---------------------------------------------------------------------------
// Sidebar section navigation (smooth scroll within the dashboard pane)
// ---------------------------------------------------------------------------
function bindSidebarNav() {
  document.querySelectorAll(".sidebar-nav-item").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      document.querySelectorAll(".sidebar-nav-item").forEach((l) => l.classList.remove("active"));
      link.classList.add("active");
      closeDrawers(); // on mobile, jumping to a section should close the sidebar drawer
    });
  });

  // Keep the sidebar nav in sync with whichever section is actually in view,
  // instead of only updating when a nav link is clicked.
  const sections = ["#section-overview", "#section-charts", "#section-insights", "#section-planning", "#section-transactions"]
    .map((sel) => document.querySelector(sel))
    .filter(Boolean);
  if (!sections.length || typeof IntersectionObserver === "undefined") return;

  const observer = new IntersectionObserver(
    (entries) => {
      const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
      if (!visible.length) return;
      const id = visible[0].target.id;
      document.querySelectorAll(".sidebar-nav-item").forEach((l) => {
        l.classList.toggle("active", l.getAttribute("href") === `#${id}`);
      });
    },
    { root: el.dashboardContent ? el.dashboardContent.closest(".main-column") : null, threshold: [0.3, 0.6] }
  );
  sections.forEach((s) => observer.observe(s));
}

// ---------------------------------------------------------------------------
// Mobile drawers — sidebar (account/nav) and chat panel become off-canvas
// drawers below the 880px breakpoint (see style.css). On desktop these
// classes are neutralized by CSS, so this code is a no-op there.
// ---------------------------------------------------------------------------
function openDrawer(which) {
  closeDrawers();
  const panel = which === "sidebar" ? el.sidebar : el.chatPanel;
  if (!panel) return;
  panel.classList.add("drawer-open");
  el.drawerBackdrop.classList.remove("hidden");
}

function closeDrawers() {
  el.sidebar && el.sidebar.classList.remove("drawer-open");
  el.chatPanel && el.chatPanel.classList.remove("drawer-open");
  el.drawerBackdrop && el.drawerBackdrop.classList.add("hidden");
}

if (el.sidebarToggle) el.sidebarToggle.addEventListener("click", () => openDrawer("sidebar"));
if (el.chatToggle) el.chatToggle.addEventListener("click", () => openDrawer("chat"));
if (el.drawerBackdrop) el.drawerBackdrop.addEventListener("click", closeDrawers);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawers(); });

// If the window is resized back up past the mobile breakpoint while a
// drawer is open, clear the state so it doesn't linger when it shrinks again.
window.addEventListener("resize", () => {
  if (window.innerWidth > 880) closeDrawers();
});

// ---------------------------------------------------------------------------
// Upload modal
// ---------------------------------------------------------------------------
el.uploadBtn.addEventListener("click", () => el.uploadModal.classList.remove("hidden"));
el.uploadModalClose.addEventListener("click", () => el.uploadModal.classList.add("hidden"));
el.uploadModal.addEventListener("click", (e) => {
  if (e.target === el.uploadModal) el.uploadModal.classList.add("hidden");
});

["dragover", "dragenter"].forEach((evt) =>
  el.dropzone.addEventListener(evt, (e) => { e.preventDefault(); el.dropzone.classList.add("drag-over"); })
);
["dragleave", "drop"].forEach((evt) =>
  el.dropzone.addEventListener(evt, (e) => { e.preventDefault(); el.dropzone.classList.remove("drag-over"); })
);
el.dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) handleUpload(file);
});
el.fileInput.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) handleUpload(file);
});

async function handleUpload(file) {
  if (!/\.(xlsx|xls|csv)$/i.test(file.name)) {
    showToast(t("toastInvalidFile"), "error");
    return;
  }
  el.uploadProgress.classList.remove("hidden");
  const formData = new FormData();
  formData.append("file", file);

  try {
    const data = await fetchJSON(`${API_BASE}/api/upload`, { method: "POST", body: formData });
    state.customers = data.customers;
    populateCustomerSelect(data.customers);
    renderDatasetBadge(data.dataset_name, data.data_quality);
    showToast(t("toastUploadSuccess"), "success");
    el.uploadModal.classList.add("hidden");
    el.fileInput.value = "";
    if (data.customers.length) {
      await selectCustomer(data.customers[0]);
      showDashboard();
    } else {
      showEmptyState();
    }
  } catch (err) {
    showToast(localizeError(err.message, "toastUploadError"), "error");
  } finally {
    el.uploadProgress.classList.add("hidden");
  }
}

function populateCustomerSelect(customers) {
  el.customerSelect.innerHTML = customers.map((c) => `<option value="${c}">${c}</option>`).join("");
}

el.customerSelect.addEventListener("change", (e) => selectCustomer(e.target.value));

// ---------------------------------------------------------------------------
// Customer selection
// ---------------------------------------------------------------------------
async function selectCustomer(customerId) {
  state.currentCustomer = customerId;
  el.customerSelect.value = customerId;
  resetChat();
  fetch(`${API_BASE}/api/chat/reset`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ customer_id: customerId }),
  }).catch(() => {});

  el.goalResult.classList.add("hidden");
  el.whatifResult.classList.add("hidden");
  el.goalForm.reset();
  el.whatifInput.value = "";

  await refreshDashboard(customerId);
}