import {
  Chart,
  BarController,
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend,
} from "chart.js";
import { money } from "./summary.js";
import { categoryColor } from "./colors.js";

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend);

const monthLabel = (ym) => {
  const [y, m] = ym.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleString("en-IN", { month: "short", year: "numeric" });
};

function barChart(canvas, indexAxis) {
  return new Chart(canvas, {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Spend", data: [], backgroundColor: [] }] },
    options: {
      indexAxis,
      responsive: true,
      maintainAspectRatio: false,
      resizeDelay: 50,
      animation: { duration: 350 },
      onHover(event, elements) {
        if (event?.native?.target) {
          event.native.target.style.cursor = elements.length ? "pointer" : "default";
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#152029",
          padding: 10,
          cornerRadius: 8,
          callbacks: { label: (ctx) => money(ctx.parsed[indexAxis === "y" ? "x" : "y"] ?? 0) },
        },
      },
      scales: {
        x: {
          border: { display: false },
          grid: { color: "rgba(21,32,41,0.06)" },
          ticks: {
            color: "#6a7a86",
            font: { family: "Figtree", size: 11 },
            maxRotation: 0,
            autoSkip: true,
            ...(indexAxis === "y" ? { callback: (v) => money(v) } : {}),
          },
        },
        y: {
          border: { display: false },
          grid: { color: indexAxis === "y" ? "transparent" : "rgba(21,32,41,0.06)" },
          ticks: {
            color: "#6a7a86",
            font: { family: "Figtree", size: 11 },
            autoSkip: indexAxis !== "y",
            ...(indexAxis === "x" ? { callback: (v) => money(v) } : {}),
          },
        },
      },
    },
  });
}

export function createCharts({ categoryCanvas, monthCanvas, onCategoryClick }) {
  const byCategory = barChart(categoryCanvas, "y");
  const byMonth = barChart(monthCanvas, "x");

  categoryCanvas.onclick = (evt) => {
    const points = byCategory.getElementsAtEventForMode(evt, "nearest", { intersect: true }, true);
    if (!points.length || !onCategoryClick) return;
    const label = byCategory.data.labels[points[0].index];
    onCategoryClick(label);
  };

  return {
    update(summary) {
      const cats = summary.byCategory.slice(0, 10);
      byCategory.data.labels = cats.map(([name]) => name);
      byCategory.data.datasets[0].data = cats.map(([, amt]) => amt);
      byCategory.data.datasets[0].backgroundColor = cats.map(([name]) => categoryColor(name));
      byCategory.update();

      byMonth.data.labels = summary.byMonth.map(([month]) => monthLabel(month));
      byMonth.data.datasets[0].data = summary.byMonth.map(([, amt]) => amt);
      byMonth.data.datasets[0].backgroundColor = summary.byMonth.map(() => "#0d7377");
      byMonth.update();
    },
  };
}
