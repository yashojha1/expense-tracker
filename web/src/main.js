import { CATEGORIES, EXCLUDED_LABEL } from "./config.js";
import { createStore } from "./store.js";
import { applyFilters, summarize } from "./data/filters.js";
import { toCsv } from "./data/export.js";
import { buildDailyReport } from "./data/report.js";
import { loadEdits, saveEdits } from "./data/edits.js";
import { loadFromFile, loadFromUrl } from "./data/transactions.js";
import {
  setupControls,
  syncFilterOptions,
  syncControlsFromState,
} from "./ui/controls.js";
import { renderSummary } from "./ui/summary.js";
import { createCharts } from "./ui/charts.js";
import { renderTable } from "./ui/table.js";

const $ = (id) => document.getElementById(id);

const emptyFilters = {
  month: "",
  search: "",
  category: "",
  source: "",
  reviewOnly: false,
  showExcluded: false,
};

const store = createStore({
  rows: [],
  edits: loadEdits(),
  filters: { ...emptyFilters },
  sortBy: "date-desc",
  status: "",
});

const charts = createCharts({
  categoryCanvas: $("chart-category"),
  monthCanvas: $("chart-month"),
  onCategoryClick: (category) => {
    const current = store.get().filters.category;
    store.set({
      filters: {
        ...store.get().filters,
        category: current === category ? "" : category,
      },
    });
  },
});

function clearFilters() {
  $("search").value = "";
  store.set({ filters: { ...emptyFilters } });
}

function render() {
  const { rows, edits, filters, sortBy, status } = store.get();
  const visible = applyFilters(rows, filters, edits, EXCLUDED_LABEL);
  const summary = summarize(visible, edits, EXCLUDED_LABEL);

  syncFilterOptions(rows, CATEGORIES);
  syncControlsFromState(filters, sortBy);
  renderSummary($("summary"), summary);
  charts.update(summary);
  renderTable($("rows"), visible, edits, CATEGORIES, (messageId, category) => {
    const next = { ...store.get().edits, [messageId]: category };
    saveEdits(next);
    store.set({ edits: next });
  }, sortBy);

  const empty = $("empty-state");
  const hasRows = visible.length > 0;
  empty.hidden = hasRows;
  empty.classList.toggle("hidden", hasRows);

  const parts = [`${visible.length} shown`];
  if (filters.month) parts.push(`month ${filters.month}`);
  if (filters.category) parts.push(filters.category);
  if (filters.source) parts.push(filters.source);
  if (filters.reviewOnly) parts.push("needs review");
  $("table-meta").textContent = parts.join(" · ");
  $("status").textContent = status;
}

store.subscribe(render);

function exportCsv() {
  const { rows, edits, filters } = store.get();
  const visible = applyFilters(rows, filters, edits, EXCLUDED_LABEL);
  const blob = new Blob([toCsv(visible, edits)], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "transactions_edited.csv";
  a.click();
  URL.revokeObjectURL(url);
}

async function exportYesterdayPdf() {
  const { rows, edits } = store.get();
  if (!rows.length) {
    store.set({ status: "Load transactions before downloading a PDF report." });
    return;
  }
  store.set({ status: "Building yesterday PDF..." });
  const {
    createDailyPdfReport,
    emailDailyPdfReport,
  } = await import("./ui/pdfReport.js");
  const report = buildDailyReport(rows, edits, EXCLUDED_LABEL);
  const doc = createDailyPdfReport(report);
  const filename = `expense-report-${report.dayISO}.pdf`;
  doc.save(filename);

  try {
    store.set({ status: `Downloaded PDF. Sending ${filename} by email...` });
    await emailDailyPdfReport(doc, report);
  } catch (error) {
    store.set({
      status: `Downloaded PDF, but email failed: ${error.message}. Start the mail server and sign in to Gmail.`,
    });
    return;
  }

  const count = report.summary.spendCount;
  store.set({
    status:
      `Downloaded and emailed PDF for ${report.dayISO}` +
      (count ? ` (${count} expense${count === 1 ? "" : "s"}).` : " (no expenses that day)."),
  });
}

setupControls({
  store,
  onFile: async (file) => {
    store.set({ status: `Loading ${file.name}...` });
    const rows = await loadFromFile(file);
    store.set({ rows, status: `Loaded ${rows.length} rows from ${file.name}.` });
  },
  onExport: exportCsv,
  onPdfReport: exportYesterdayPdf,
  onClearFilters: clearFilters,
});

async function bootstrap() {
  try {
    const rows = await loadFromUrl("/transactions.csv");
    store.set({ rows, status: `Loaded ${rows.length} transactions.` });
  } catch {
    store.set({
      status: "No transactions.csv found. Run `uv run expense-pull`, or load a CSV.",
    });
    render();
  }
}

bootstrap();
