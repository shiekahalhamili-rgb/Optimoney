// ===========================================================
// charts.js — Spending Trend (line) + Spending by Category (doughnut)
// Chart.js instances are created once and stored on `state`, then
// updated in place on every refresh. Canvases are never re-created,
// so there's nothing to destroy/leak between customer switches.
// ===========================================================

const CHART_PALETTE = ["#0F9D66", "#0B1F3A", "#5B8DEF", "#B98900", "#C1443A", "#7C8FA6", "#3FBF8F", "#98A2B3", "#8A5CF6", "#E0894F"];

function destroyCharts() {
  if (state.lineChart) { state.lineChart.destroy(); state.lineChart = null; }
  if (state.doughnutChart) { state.doughnutChart.destroy(); state.doughnutChart = null; }
}

// If the charting library failed to load for any reason, show a clear
// inline message in each chart card instead of leaving it blank/broken.
function renderChartsUnavailable() {
  document.querySelectorAll(".chart-canvas-wrap").forEach((wrap) => {
    if (!wrap.querySelector("canvas")) return; // already replaced
    wrap.innerHTML = `<div class="chart-unavailable">${t("chartUnavailable")}</div>`;
  });
}

function renderCharts(data) {
  if (typeof Chart === "undefined") {
    renderChartsUnavailable();
    return;
  }
  renderLineChart(data.monthly_spending || []);
  renderDoughnutChart(data.category_breakdown || []);
}

function renderLineChart(monthly) {
  const canvas = document.getElementById("spending-line-chart");
  if (!canvas) return;

  const labels = monthly.map((m) => {
    const [y, mo] = m.month.split("-");
    return new Date(Number(y), Number(mo) - 1, 1).toLocaleDateString(
      state.language === "ar" ? "ar-SA" : "en-US",
      { month: "short", year: "2-digit" }
    );
  });
  const values = monthly.map((m) => Math.round(m.amount));

  if (state.lineChart) {
    state.lineChart.data.labels = labels;
    state.lineChart.data.datasets[0].data = values;
    state.lineChart.update();
    return;
  }

  const ctx = canvas.getContext("2d");
  const gradient = ctx.createLinearGradient(0, 0, 0, 220);
  gradient.addColorStop(0, "rgba(15,157,102,0.28)");
  gradient.addColorStop(1, "rgba(15,157,102,0.02)");

  state.lineChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        data: values,
        borderColor: "#0F9D66",
        backgroundColor: gradient,
        fill: true,
        tension: 0.35,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointBackgroundColor: "#0F9D66",
        borderWidth: 2.5,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 700, easing: "easeOutQuart" },
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#0B1F3A", padding: 10, cornerRadius: 8, displayColors: false,
          callbacks: { label: (c) => formatSAR(c.parsed.y) },
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: "#98A2B3", font: { size: 11 } } },
        y: { grid: { color: "#E4E7EC" }, ticks: { color: "#98A2B3", font: { size: 11 } }, beginAtZero: true },
      },
    },
  });
}

function renderDoughnutChart(categories) {
  const canvas = document.getElementById("category-doughnut-chart");
  if (!canvas) return;

  const labels = categories.map((c) => translateCategory(c.category));
  const values = categories.map((c) => Math.round(c.amount));

  if (state.doughnutChart) {
    state.doughnutChart.data.labels = labels;
    state.doughnutChart.data.datasets[0].data = values;
    state.doughnutChart.update();
    return;
  }

  const ctx = canvas.getContext("2d");
  state.doughnutChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: CHART_PALETTE, borderWidth: 2, borderColor: "#FFFFFF", hoverOffset: 6 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 700, easing: "easeOutQuart" },
      cutout: "64%",
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 10, padding: 12, font: { size: 11.5 }, color: "#667085" } },
        tooltip: {
          backgroundColor: "#0B1F3A", padding: 10, cornerRadius: 8,
          callbacks: { label: (c) => `${c.label}: ${formatSAR(c.parsed)}` },
        },
      },
    },
  });
}