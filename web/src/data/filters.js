// Pure data logic: no DOM, no imports. Tested in test/filters.test.js.

export function effectiveCategory(row, edits) {
  return edits[row.message_id] ?? row.category;
}

export function applyFilters(rows, filters, edits, excludedLabel) {
  const {
    month = "",
    search = "",
    category = "",
    source = "",
    reviewOnly = false,
    showExcluded = false,
  } = filters;
  const q = search.trim().toLowerCase();
  return rows.filter((row) => {
    const cat = effectiveCategory(row, edits);
    if (month && !row.date.startsWith(month)) return false;
    if (category && cat !== category) return false;
    if (source && row.source !== source) return false;
    if (q && !String(row.counterparty).toLowerCase().includes(q)) return false;
    if (reviewOnly && !/review|other/i.test(cat)) return false;
    if (!showExcluded && cat === excludedLabel) return false;
    return true;
  });
}

// Totals count spend only: excluded rows are left out.
export function summarize(rows, edits, excludedLabel) {
  const byCategory = new Map();
  const byMonth = new Map();
  let total = 0;
  let spendCount = 0;
  let reviewCount = 0;
  let largest = 0;

  for (const row of rows) {
    const category = effectiveCategory(row, edits);
    if (category === excludedLabel) continue;
    const amount = Number(row.amount_inr) || 0;
    total += amount;
    spendCount += 1;
    if (amount > largest) largest = amount;
    byCategory.set(category, (byCategory.get(category) ?? 0) + amount);
    const month = row.date.slice(0, 7);
    byMonth.set(month, (byMonth.get(month) ?? 0) + amount);
    if (/review|other/i.test(category)) reviewCount += 1;
  }

  const sortedCategories = [...byCategory.entries()].sort((a, b) => b[1] - a[1]);
  const sortedMonths = [...byMonth.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  const average = spendCount ? total / spendCount : 0;

  return {
    total,
    count: rows.length,
    spendCount,
    reviewCount,
    average,
    largest,
    byCategory: sortedCategories,
    byMonth: sortedMonths,
    topCategory: sortedCategories[0]?.[0] ?? "-",
    topCategoryAmount: sortedCategories[0]?.[1] ?? 0,
  };
}

export function sortRows(rows, sortBy = "date-desc") {
  const sorted = [...rows];
  sorted.sort((a, b) => {
    const amountA = Number(a.amount_inr) || 0;
    const amountB = Number(b.amount_inr) || 0;
    switch (sortBy) {
      case "date-asc":
        return a.date.localeCompare(b.date) || a.message_id.localeCompare(b.message_id);
      case "amount-desc":
        return amountB - amountA || b.date.localeCompare(a.date);
      case "amount-asc":
        return amountA - amountB || a.date.localeCompare(b.date);
      case "date-desc":
      default:
        return b.date.localeCompare(a.date) || a.message_id.localeCompare(b.message_id);
    }
  });
  return sorted;
}
