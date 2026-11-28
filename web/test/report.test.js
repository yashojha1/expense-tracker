import { test } from "node:test";
import assert from "node:assert/strict";
import { buildDailyReport, previousDayISO, rowsForDay } from "../src/data/report.js";

const EXCL = "Excluded: transfers & investments";

const rows = [
  {
    message_id: "1",
    date: "2026-11-25",
    amount_inr: "100.00",
    counterparty: "ZOMATO",
    source: "HDFC A/c 2194",
    category: "Food & dining",
  },
  {
    message_id: "2",
    date: "2026-11-25",
    amount_inr: "500",
    counterparty: "CRED Club",
    source: "HDFC A/c 2194",
    category: EXCL,
  },
  {
    message_id: "3",
    date: "2026-11-24",
    amount_inr: "200",
    counterparty: "Uber",
    source: "ICICI CC XX1000",
    category: "Travel & transport",
  },
];

test("previousDayISO is current local day minus 1", () => {
  assert.equal(previousDayISO(new Date(2026, 10, 26, 15, 30)), "2026-11-25");
  assert.equal(previousDayISO(new Date(2026, 0, 1, 0, 5)), "2025-12-31");
});

test("rowsForDay keeps only that calendar day and drops excluded", () => {
  const day = rowsForDay(rows, "2026-11-25", {}, EXCL);
  assert.deepEqual(day.map((r) => r.message_id), ["1"]);
});

test("buildDailyReport uses yesterday and summarizes spend", () => {
  const report = buildDailyReport(rows, {}, EXCL, new Date(2026, 10, 26));
  assert.equal(report.dayISO, "2026-11-25");
  assert.equal(report.summary.total, 100);
  assert.equal(report.summary.spendCount, 1);
  assert.equal(report.tableRows.length, 1);
  assert.equal(report.tableRows[0].counterparty, "ZOMATO");
});
