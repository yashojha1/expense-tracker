const money = (n) => "₹" + Math.round(n).toLocaleString("en-IN");

export function renderSummary(el, summary) {
  const cards = [
    {
      label: "Spend",
      value: money(summary.total),
      hint: `${summary.spendCount} counted transaction${summary.spendCount === 1 ? "" : "s"}`,
    },
    {
      label: "Average",
      value: money(summary.average),
      hint: `Largest ${money(summary.largest)}`,
    },
    {
      label: "Top category",
      value: summary.topCategory,
      hint: summary.topCategory === "-" ? "No spend yet" : money(summary.topCategoryAmount),
    },
    {
      label: "Needs review",
      value: String(summary.reviewCount),
      hint: summary.reviewCount ? "Fix categories below" : "All clear",
      warn: summary.reviewCount > 0,
    },
  ];

  el.replaceChildren(
    ...cards.map((card) => {
      const node = document.createElement("article");
      node.className = card.warn ? "card card-warn" : "card";

      const label = document.createElement("span");
      label.className = "card-label";
      label.textContent = card.label;

      const value = document.createElement("span");
      value.className = "card-value";
      value.textContent = card.value;

      const hint = document.createElement("span");
      hint.className = "card-hint";
      hint.textContent = card.hint;

      node.append(label, value, hint);
      return node;
    })
  );
}

export { money };
