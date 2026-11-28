import { applyFilters, effectiveCategory, sortRows, summarize } from "./filters.js";

/** Local calendar date as YYYY-MM-DD. */
export function formatDateISO(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

/** Report day = current local day minus 1. */
export function previousDayISO(now = new Date()) {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  d.setDate(d.getDate() - 1);
  return formatDateISO(d);
}

export function rowsForDay(rows, dayISO, edits, excludedLabel) {
  return applyFilters(
    rows,
    { month: "", search: "", category: "", source: "", reviewOnly: false, showExcluded: false },
    edits,
    excludedLabel
  ).filter((row) => row.date === dayISO);
}

/**
 * Builds the daily report payload used by the PDF exporter.
 * Day defaults to yesterday (current day - 1).
 */
export function buildDailyReport(rows, edits, excludedLabel, now = new Date()) {
  const dayISO = previousDayISO(now);
  const dayRows = sortRows(rowsForDay(rows, dayISO, edits, excludedLabel), "amount-desc");
  const summary = summarize(dayRows, edits, excludedLabel);
  const tableRows = dayRows.map((row) => ({
    date: row.date,
    counterparty: row.counterparty ?? "",
    source: row.source ?? "",
    category: effectiveCategory(row, edits),
    amount: Number(row.amount_inr) || 0,
  }));

  return {
    dayISO,
    summary,
    tableRows,
  };
}
