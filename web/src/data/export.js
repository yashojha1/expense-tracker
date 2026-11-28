import { effectiveCategory } from "./filters.js";

const COLUMNS = ["date", "subject_type", "amount_inr", "counterparty", "source", "category", "message_id"];

function quote(value) {
  return `"${String(value ?? "").replace(/"/g, '""')}"`;
}

// Writes the category the user sees (including their edits), not the one from Python.
export function toCsv(rows, edits) {
  const lines = [COLUMNS.join(",")];
  for (const row of rows) {
    const values = COLUMNS.map((col) =>
      col === "category" ? effectiveCategory(row, edits) : row[col]
    );
    lines.push(values.map(quote).join(","));
  }
  return lines.join("\n");
}
