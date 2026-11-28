// Category edits made in the browser, keyed by message_id. Stored per browser.
const KEY = "expense-tracker.edits.v1";

export function loadEdits() {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}

export function saveEdits(edits) {
  try {
    localStorage.setItem(KEY, JSON.stringify(edits));
  } catch {
    // storage can be full or blocked; edits still apply for this session
  }
}
