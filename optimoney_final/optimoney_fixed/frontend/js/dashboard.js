// ===========================================================
// dashboard.js — headline metrics, health score gauge, EOM balance,
// AI insights, smart recommendations, recent transactions.
// ===========================================================

const RISK_KEY = { GREEN: "riskGreen", YELLOW: "riskYellow", RED: "riskRed" };
const TREND_KEY = { up: "trendUp", down: "trendDown", flat: "trendFlat" };
const CONFIDENCE_KEY = { high: "confidenceHigh", medium: "confidenceMedium", low: "confidenceLow" };
const TREND_ARROW = { up: "▲", down: "▼", flat: "▬" };

function formatSAR(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const num = Number(value).toLocaleString("en-US", { maximumFractionDigits: 0 });
  const negative = value < 0;
  const abs = Math.abs(Number(value)).toLocaleString("en-US", { maximumFractionDigits: 0 });
  const formatted = state.language === "ar" ? `${abs} ريال` : `${abs} SAR`;
  return negative ? `-${formatted}` : formatted;
}

function healthColor(score) {
  if (score >= 90) return "#0F9D66";
  if (score >= 70) return "#3FBF8F";
  if (score >= 50) return "#B98900";
  return "#C1443A";
}

function healthBandKey(score) {
  if (score >= 90) return "healthExcellent";
  if (score >= 70) return "healthGood";
  if (score >= 50) return "healthFair";
  return "healthNeedsAttention";
}

// ---------------------------------------------------------------------------
// Fetch + orchestrate a full dashboard refresh for one customer.
// ---------------------------------------------------------------------------
async function refreshDashboard(customerId, { silent = false } = {}) {
  const lang = state.language;
  const [dashboardResult, chartsResult, insightsResult, transactionsResult] = await Promise.allSettled([
    fetchJSON(`${API_BASE}/api/dashboard/${encodeURIComponent(customerId)}?lang=${lang}`),
    fetchJSON(`${API_BASE}/api/charts/${encodeURIComponent(customerId)}`),
    fetchJSON(`${API_BASE}/api/insights/${encodeURIComponent(customerId)}?lang=${lang}`),
    fetchJSON(`${API_BASE}/api/transactions/${encodeURIComponent(customerId)}?limit=8`),
  ]);

  // Each section renders independently — a failure in one (e.g. the chart
  // library not loading) must never block the others from showing.
  let anyFailed = false;

  if (dashboardResult.status === "fulfilled") {
    state.lastDashboard = dashboardResult.value;
    try {
      renderDashboard(dashboardResult.value);
      renderRecommendations(dashboardResult.value.recommendations || []);
    } catch (e) { console.error("renderDashboard failed:", e); anyFailed = true; }
  } else {
    anyFailed = true;
  }

  if (chartsResult.status === "fulfilled") {
    try { renderCharts(chartsResult.value); }
    catch (e) { console.error("renderCharts failed:", e); anyFailed = true; }
  } else {
    renderChartsUnavailable();
    anyFailed = true;
  }

  if (insightsResult.status === "fulfilled") {
    try { renderInsights(insightsResult.value.insights || []); }
    catch (e) { console.error("renderInsights failed:", e); anyFailed = true; }
  } else {
    renderInsights([]);
  }

  if (transactionsResult.status === "fulfilled") {
    try { renderTransactions(transactionsResult.value.transactions || []); }
    catch (e) { console.error("renderTransactions failed:", e); anyFailed = true; }
  } else {
    renderTransactions([]);
  }

  if (anyFailed && !silent) {
    showToast(t("errPartialLoad"), "error");
  }
}

// ---------------------------------------------------------------------------
// Headline metrics + wallet card
// ---------------------------------------------------------------------------
function renderDashboard(d) {
  el.walletBalance.textContent = formatSAR(d.current_balance);
  el.walletCustomerId.textContent = d.customer_id;
  el.walletRisk.className = `wallet-risk ${d.risk_level}`;
  el.walletRisk.textContent = t(RISK_KEY[d.risk_level] || "riskGreen");

  el.metricIncome.textContent = formatSAR(d.monthly_income);
  el.metricExpenses.textContent = formatSAR(d.monthly_expenses);
  el.metricSavings.textContent = formatSAR(d.monthly_savings);

  renderHealthGauge(d.financial_health_score);
  renderEomCard(d);
}

function renderHealthGauge(score) {
  el.metricHealth.textContent = `${score}`;
  const band = healthBandKey(score);
  el.healthBand.textContent = t(band);
  el.healthBand.style.color = healthColor(score);
  el.healthSub.textContent = `${score}/100`;

  const circumference = 2 * Math.PI * 52;
  const offset = circumference * (1 - Math.max(0, Math.min(100, score)) / 100);
  requestAnimationFrame(() => {
    el.healthGaugeFill.style.strokeDasharray = `${circumference}`;
    el.healthGaugeFill.style.strokeDashoffset = `${offset}`;
    el.healthGaugeFill.style.stroke = healthColor(score);
  });
}

function renderEomCard(d) {
  el.metricEom.textContent = formatSAR(d.balance_month_end);
  el.metricEom.classList.remove("text-green", "text-yellow", "text-red");
  el.metricEom.classList.add(`text-${d.eom_color || "green"}`);

  const arrow = TREND_ARROW[d.eom_trend] || "▬";
  el.eomTrendBadge.textContent = `${arrow} ${t(TREND_KEY[d.eom_trend] || "trendFlat")}`;
  el.eomTrendBadge.className = `eom-trend-badge trend-${d.eom_trend || "flat"}`;

  el.eomConfidenceBadge.textContent = t(CONFIDENCE_KEY[d.eom_confidence] || "confidenceMedium");
  el.eomConfidenceBadge.className = `eom-confidence-badge confidence-${d.eom_confidence || "medium"}`;

  el.eomCard.classList.remove("eom-green", "eom-yellow", "eom-red");
  el.eomCard.classList.add(`eom-${d.eom_color || "green"}`);
}

// ---------------------------------------------------------------------------
// AI Insights
// ---------------------------------------------------------------------------
const TREND_ICON = { up: "📈", down: "📉", flat: "➖" };

function renderInsights(insights) {
  el.insightsList.innerHTML = "";
  if (!insights.length) {
    el.insightsList.innerHTML = `<li class="insight-item empty">${t("noInsightsYet")}</li>`;
    return;
  }
  insights.forEach((insight) => {
    const li = document.createElement("li");
    li.className = "insight-item";
    li.innerHTML = `<span class="insight-icon">${TREND_ICON[insight.trend] || "➖"}</span><span>${escapeHTML(insight.text)}</span>`;
    el.insightsList.appendChild(li);
  });
}

// ---------------------------------------------------------------------------
// Smart Recommendations
// ---------------------------------------------------------------------------
function renderRecommendations(recommendations) {
  el.recommendationsList.innerHTML = "";
  const top3 = recommendations.slice(0, 3);
  if (!top3.length) {
    el.recommendationsList.innerHTML = `<li class="recommendation-item empty">${t("noInsightsYet")}</li>`;
    return;
  }
  top3.forEach((text) => {
    const li = document.createElement("li");
    li.className = "recommendation-item";
    li.innerHTML = `<span class="recommendation-check">✓</span><span>${escapeHTML(text)}</span>`;
    el.recommendationsList.appendChild(li);
  });
}

// ---------------------------------------------------------------------------
// Recent Transactions
// ---------------------------------------------------------------------------
function renderTransactions(transactions) {
  el.transactionsList.innerHTML = "";
  if (!transactions.length) {
    el.transactionsList.innerHTML = `<div class="tx-row empty">${t("noTransactionsYet")}</div>`;
    return;
  }
  transactions.forEach((tx) => {
    const row = document.createElement("div");
    row.className = "tx-row";
    const dateLabel = new Date(tx.date).toLocaleDateString(state.language === "ar" ? "ar-SA" : "en-US", { day: "numeric", month: "short" });
    row.innerHTML = `
      <div class="tx-icon ${tx.is_income ? "tx-icon-income" : "tx-icon-expense"}">${tx.is_income ? "↓" : "↑"}</div>
      <div class="tx-info">
        <span class="tx-desc">${escapeHTML(tx.description)}</span>
        <span class="tx-meta">${escapeHTML(translateCategory(tx.category))} · ${dateLabel}</span>
      </div>
      <div class="tx-amount ${tx.is_income ? "tx-amount-income" : "tx-amount-expense"}">${tx.is_income ? "+" : ""}${formatSAR(tx.amount)}</div>
    `;
    el.transactionsList.appendChild(row);
  });
}

function escapeHTML(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}