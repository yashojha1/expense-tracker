import { test } from "node:test";
import assert from "node:assert/strict";
import { applyFilters, summarize, sortRows } from "../src/data/filters.js";
import { toCsv } from "../src/data/export.js";

const EXCL = "Excluded: transfers & investments";

const rows = [
  { message_id: "1", date: "2026-01-05", subject_type: "upi_debit", amount_inr: "100.00",
    counterparty: "ZOMATO", source: "HDFC A/c 2194", category: "Food & dining" },
  { message_id: "2", date: "2026-02-10", subject_type: "upi_debit", amount_inr: "500",
    counterparty: "CRED Club", source: "HDFC A/c 2194", category: EXCL },
  { message_id: "3", date: "2026-02-11", subject_type: "card_purchase_alert", amount_inr: "200",
    counterparty: "Unknown, \"quoted\"", source: "ICICI CC XX1000", category: "Other / unclear" },
];

test("excluded rows are hidden unless showExcluded is set", () => {
  const hidden = applyFilters(rows, { showExcluded: false }, {}, EXCL);
  assert.equal(hidden.length, 2);
  const shown = applyFilters(rows, { showExcluded: true }, {}, EXCL);
  assert.equal(shown.length, 3);
});

test("month and search filters combine", () => {
  const out = applyFilters(rows, { month: "2026-02", search: "unknown" }, {}, EXCL);
  assert.deepEqual(out.map((r) => r.message_id), ["3"]);
});

test("summarize counts spend only and groups by category and month", () => {
  const s = summarize(rows, {}, EXCL);
  assert.equal(s.total, 300);
  assert.equal(s.spendCount, 2);
  assert.equal(s.reviewCount, 1);
  assert.equal(s.topCategory, "Other / unclear");
  assert.deepEqual(s.byMonth, [["2026-01", 100], ["2026-02", 200]]);
});

test("a user's category edit overrides the one from Python", () => {
  const edits = { "1": EXCL };
  const s = summarize(rows, edits, EXCL);
  assert.equal(s.total, 200);
  assert.equal(s.spendCount, 1);
});

test("toCsv quotes values and uses the edited category", () => {
  const csv = toCsv(rows.slice(0, 1).concat(rows.slice(2)), { "1": "Shopping" });
  const lines = csv.split("\n");
  assert.equal(lines[0], "date,subject_type,amount_inr,counterparty,source,category,message_id");
  assert.match(lines[1], /"Shopping"/);
  assert.match(lines[2], /"Unknown, ""quoted"""/);
});

test("category, source, and reviewOnly filters work", () => {
  const byCat = applyFilters(rows, { category: "Food & dining" }, {}, EXCL);
  assert.deepEqual(byCat.map((r) => r.message_id), ["1"]);

  const bySource = applyFilters(rows, { source: "ICICI CC XX1000", showExcluded: true }, {}, EXCL);
  assert.deepEqual(bySource.map((r) => r.message_id), ["3"]);

  const review = applyFilters(rows, { reviewOnly: true, showExcluded: true }, {}, EXCL);
  assert.deepEqual(review.map((r) => r.message_id), ["3"]);
});

test("summarize includes average and largest", () => {
  const s = summarize(rows, {}, EXCL);
  assert.equal(s.average, 150);
  assert.equal(s.largest, 200);
  assert.equal(s.topCategoryAmount, 200);
});

test("sortRows orders by date and amount", () => {
  const byAmount = sortRows(rows, "amount-desc");
  assert.deepEqual(byAmount.map((r) => r.message_id), ["2", "3", "1"]);
  const byDate = sortRows(rows, "date-asc");
  assert.deepEqual(byDate.map((r) => r.message_id), ["1", "2", "3"]);
});
