import { effectiveCategory, sortRows } from "../data/filters.js";
import { categoryColor } from "./colors.js";

function cell(text, className) {
  const td = document.createElement("td");
  td.textContent = text ?? "";
  if (className) td.className = className;
  return td;
}

function categorySelect(messageId, current, categories, onChange) {
  const wrap = document.createElement("div");
  wrap.className = "category-cell";

  const dot = document.createElement("span");
  dot.className = "cat-dot";
  dot.style.background = categoryColor(current);
  wrap.appendChild(dot);

  const select = document.createElement("select");
  select.setAttribute("aria-label", "Category");
  for (const name of categories) {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    opt.selected = name === current;
    select.appendChild(opt);
  }
  select.addEventListener("change", () => onChange(messageId, select.value));
  wrap.appendChild(select);

  const td = document.createElement("td");
  td.appendChild(wrap);
  return td;
}

export function renderTable(tbody, rows, edits, categories, onCategoryChange, sortBy = "date-desc") {
  const sorted = sortRows(rows, sortBy);
  const fragment = document.createDocumentFragment();

  for (const row of sorted) {
    const category = effectiveCategory(row, edits);
    const tr = document.createElement("tr");
    if (/review|other/i.test(category)) tr.className = "review";

    const amount = Number(row.amount_inr);
    const counterparty = cell(row.counterparty, "counterparty");
    counterparty.title = row.counterparty ?? "";

    const source = document.createElement("td");
    const pill = document.createElement("span");
    pill.className = "source-pill";
    pill.textContent = row.source ?? "";
    pill.title = row.source ?? "";
    source.appendChild(pill);

    tr.append(
      cell(row.date),
      counterparty,
      source,
      categorySelect(row.message_id, category, categories, onCategoryChange),
      cell(
        Number.isFinite(amount) && row.amount_inr !== ""
          ? amount.toLocaleString("en-IN", { minimumFractionDigits: 2 })
          : "-",
        "num"
      )
    );
    fragment.appendChild(tr);
  }

  tbody.replaceChildren(fragment);
}
