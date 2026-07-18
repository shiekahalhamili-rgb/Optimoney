// ===========================================================
// whatif.js — "What Happens If...?" Smart Financial Coach.
// Deterministic simulation via /api/whatif — instant, no AI
// round-trip required, so it always feels immediate.
// ===========================================================

const VERDICT_KEY = { improves: "whatIfImproves", worsens: "whatIfWorsens", mixed: "whatIfMixed" };
const VERDICT_ICON = { improves: "🟢", worsens: "🔴", mixed: "🟡" };

function bindWhatIfForm() {
  el.whatifForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const scenario = el.whatifInput.value.trim();
    if (!scenario) return;
    runWhatIf(scenario);
  });

  el.whatifChips.addEventListener("click", (e) => {
    const chip = e.target.closest(".suggestion-chip");
    if (!chip) return;
    el.whatifInput.value = chip.textContent;
    runWhatIf(chip.textContent);
  });
}

async function runWhatIf(scenario) {
  if (!state.currentCustomer) return;
  el.whatifResult.classList.add("hidden");
  const submitBtn = el.whatifForm.querySelector("button[type=submit]");
  submitBtn.disabled = true;
  submitBtn.classList.add("loading");

  try {
    const data = await fetchJSON(`${API_BASE}/api/whatif/${encodeURIComponent(state.currentCustomer)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario, language: state.language }),
    });
    renderWhatIf(data);
  } catch (err) {
    showToast(err.message && /understand/i.test(err.message) ? err.message : t("toastWhatIfError"), "error");
  } finally {
    submitBtn.disabled = false;
    submitBtn.classList.remove("loading");
  }
}

function renderWhatIf(data) {
  el.whatifResult.classList.remove("hidden");
  el.whatifVerdict.textContent = `${VERDICT_ICON[data.verdict] || "🟡"} ${t(VERDICT_KEY[data.verdict] || "whatIfMixed")}`;
  el.whatifVerdict.className = `whatif-verdict verdict-${data.verdict}`;
  el.whatifAssumption.textContent = data.assumption ? `(${data.assumption})` : "";

  el.whatifBeforeBalance.textContent = formatSAR(data.baseline.balance_month_end);
  el.whatifBeforeScore.textContent = `${data.baseline.financial_health_score}/100`;
  el.whatifAfterBalance.textContent = formatSAR(data.projected.balance_month_end);
  el.whatifAfterScore.textContent = `${data.projected.financial_health_score}/100`;
  el.whatifAfterScore.className = `whatif-score ${data.projected.financial_health_score >= data.baseline.financial_health_score ? "score-up" : "score-down"}`;

  const diff = data.savings_difference;
  if (Math.abs(diff) < 1) {
    el.whatifSavingsDiff.textContent = t("whatIfSavingsFlat");
  } else if (diff > 0) {
    el.whatifSavingsDiff.textContent = tf("whatIfSavingsUp", { amount: formatSAR(Math.abs(diff)) });
  } else {
    el.whatifSavingsDiff.textContent = tf("whatIfSavingsDown", { amount: formatSAR(Math.abs(diff)) });
  }
}