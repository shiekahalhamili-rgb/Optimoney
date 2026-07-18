// ===========================================================
// goals.js — Savings Goal Planner
// Monthly/weekly/daily targets and feasibility are computed
// instantly on the client from numbers already on the dashboard,
// so the card always works even if the AI advisor is offline.
// A short AI explanation is fetched in the background and shown
// if/when it arrives.
// ===========================================================

function monthsBetween(fromDate, toYearMonth) {
  const [ty, tm] = toYearMonth.split("-").map(Number);
  const months = (ty - fromDate.getFullYear()) * 12 + (tm - (fromDate.getMonth() + 1)) + 1;
  return Math.max(1, months);
}

function formatMonthYear(date) {
  return date.toLocaleDateString(state.language === "ar" ? "ar-SA" : "en-US", { month: "long", year: "numeric" });
}

function bindGoalForm() {
  el.goalForm.addEventListener("submit", (e) => {
    e.preventDefault();
    calculateGoal();
  });
}

function calculateGoal() {
  const name = el.goalName.value.trim();
  const amount = parseFloat(el.goalAmount.value);
  const dateVal = el.goalDate.value; // "YYYY-MM"

  if (!amount || amount <= 0 || !dateVal) {
    showToast(t("goalFillFields"), "error");
    return;
  }

  const now = new Date();
  const months = monthsBetween(now, dateVal);
  const [ty, tm] = dateVal.split("-").map(Number);
  const targetDate = new Date(ty, tm - 1, 1);
  if (targetDate < new Date(now.getFullYear(), now.getMonth(), 1)) {
    showToast(t("goalPastDate"), "error");
    return;
  }

  const dashboard = state.lastDashboard || {};
  const currentMonthlySavings = dashboard.monthly_savings ?? 0;

  const requiredMonthly = amount / months;
  const requiredWeekly = requiredMonthly / 4.345;
  const requiredDaily = requiredMonthly / 30;

  const ratio = requiredMonthly > 0 ? currentMonthlySavings / requiredMonthly : 1;
  const feasible = currentMonthlySavings > 0 && ratio >= 0.9;
  const progressPct = Math.max(0, Math.min(100, ratio * 100));

  renderGoalResult({
    name, amount, months, targetDate,
    requiredMonthly, requiredWeekly, requiredDaily,
    currentMonthlySavings, feasible, progressPct,
  });

  fetchGoalAiNote(amount, months);
}

function renderGoalResult(g) {
  el.goalResult.classList.remove("hidden");
  el.goalMonthly.textContent = formatSAR(g.requiredMonthly);
  el.goalWeekly.textContent = formatSAR(g.requiredWeekly);
  el.goalDaily.textContent = formatSAR(g.requiredDaily);
  el.goalCompletion.textContent = formatMonthYear(g.targetDate);

  requestAnimationFrame(() => {
    el.goalProgressFill.style.width = `${g.progressPct}%`;
    el.goalProgressFill.style.background = g.feasible ? "#0F9D66" : "#C1443A";
  });

  if (g.feasible) {
    el.goalFeasibility.className = "goal-feasibility feasible";
    el.goalFeasibility.textContent = t("goalFeasible");
  } else {
    el.goalFeasibility.className = "goal-feasibility not-feasible";
    let altText = t("goalNotFeasible");
    if (g.currentMonthlySavings > 0) {
      const altAmount = g.currentMonthlySavings * g.months;
      const altMonths = Math.ceil(g.amount / g.currentMonthlySavings);
      const altDate = new Date(new Date().getFullYear(), new Date().getMonth() + altMonths, 1);
      altText += " " + tf("goalSuggestAlt", {
        amount: formatSAR(altAmount),
        date: formatMonthYear(g.targetDate),
        altDate: formatMonthYear(altDate),
      });
    }
    el.goalFeasibility.textContent = altText;
  }

  el.goalAiNote.classList.add("hidden");
  el.goalAiNote.textContent = "";
}

async function fetchGoalAiNote(amount, months) {
  if (!state.currentCustomer) return;
  const message = `I want to save ${Math.round(amount)} SAR in ${months} months`;
  try {
    const data = await fetchJSON(`${API_BASE}/api/goal`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ customer_id: state.currentCustomer, message, language: state.language }),
    });
    if (data.explanation) {
      el.goalAiNote.textContent = data.explanation;
      el.goalAiNote.classList.remove("hidden");
    }
  } catch {
    // Best-effort only — the deterministic result above already stands on its own.
  }
}