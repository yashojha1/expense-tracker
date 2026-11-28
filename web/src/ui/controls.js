const $ = (id) => document.getElementById(id);

function setSelectOptions(select, values, allLabel, previous) {
  const wanted = ["", ...values];
  const current = [...select.options].map((o) => o.value);
  if (current.length === wanted.length && current.every((v, i) => v === wanted[i])) {
    if (previous !== undefined) select.value = wanted.includes(previous) ? previous : "";
    return;
  }

  select.replaceChildren(
    ...wanted.map((value) => {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = value || allLabel;
      return opt;
    })
  );
  select.value = wanted.includes(previous) ? previous : "";
}

function formatMonth(ym) {
  if (!ym) return "All months";
  const [y, m] = ym.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleString("en-IN", { month: "long", year: "numeric" });
}

export function setupControls({ store, onFile, onExport, onPdfReport, onClearFilters }) {
  $("csv-file").addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (file) onFile(file);
  });

  $("month-filter").addEventListener("change", (e) =>
    store.set({ filters: { ...store.get().filters, month: e.target.value } })
  );
  $("category-filter").addEventListener("change", (e) =>
    store.set({ filters: { ...store.get().filters, category: e.target.value } })
  );
  $("source-filter").addEventListener("change", (e) =>
    store.set({ filters: { ...store.get().filters, source: e.target.value } })
  );
  $("search").addEventListener("input", (e) =>
    store.set({ filters: { ...store.get().filters, search: e.target.value } })
  );
  $("show-excluded").addEventListener("change", (e) =>
    store.set({ filters: { ...store.get().filters, showExcluded: e.target.checked } })
  );
  $("sort-by").addEventListener("change", (e) =>
    store.set({ sortBy: e.target.value })
  );

  const reviewBtn = $("review-only");
  reviewBtn.addEventListener("click", () => {
    const next = !store.get().filters.reviewOnly;
    reviewBtn.setAttribute("aria-pressed", String(next));
    store.set({ filters: { ...store.get().filters, reviewOnly: next } });
  });

  $("clear-filters").addEventListener("click", onClearFilters);
  $("empty-clear").addEventListener("click", onClearFilters);
  $("export-btn").addEventListener("click", onExport);
  $("pdf-report-btn").addEventListener("click", onPdfReport);
}

export function syncFilterOptions(rows, categories) {
  const monthSelect = $("month-filter");
  const categorySelect = $("category-filter");
  const sourceSelect = $("source-filter");

  const months = [...new Set(rows.map((r) => r.date.slice(0, 7)))].sort().reverse();
  const sources = [...new Set(rows.map((r) => r.source).filter(Boolean))].sort();
  const wantedMonths = ["", ...months];
  const currentMonths = [...monthSelect.options].map((o) => o.value);
  const monthsChanged =
    currentMonths.length !== wantedMonths.length ||
    currentMonths.some((v, i) => v !== wantedMonths[i]);

  if (monthsChanged) {
    const prevMonth = monthSelect.value;
    monthSelect.replaceChildren(
      ...wantedMonths.map((value) => {
        const opt = document.createElement("option");
        opt.value = value;
        opt.textContent = formatMonth(value);
        return opt;
      })
    );
    monthSelect.value = wantedMonths.includes(prevMonth) ? prevMonth : "";
  }

  setSelectOptions(categorySelect, categories, "All categories", categorySelect.value);
  setSelectOptions(sourceSelect, sources, "All sources", sourceSelect.value);
}

// Keep the old name for callers that only need months.
export function syncMonthOptions(rows) {
  syncFilterOptions(rows, []);
}

export function syncControlsFromState(filters, sortBy) {
  $("month-filter").value = filters.month || "";
  $("category-filter").value = filters.category || "";
  $("source-filter").value = filters.source || "";
  const search = $("search");
  const nextSearch = filters.search || "";
  // Avoid resetting caret position while the user is typing.
  if (document.activeElement !== search && search.value !== nextSearch) {
    search.value = nextSearch;
  }
  $("show-excluded").checked = Boolean(filters.showExcluded);
  $("review-only").setAttribute("aria-pressed", String(Boolean(filters.reviewOnly)));
  $("sort-by").value = sortBy || "date-desc";
}
