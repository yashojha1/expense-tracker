import Papa from "papaparse";

export function parseCsvText(text) {
  const { data, errors } = Papa.parse(text, { header: true, skipEmptyLines: true });
  if (errors.length) console.warn("CSV parse warnings:", errors.slice(0, 5));
  return data.filter((row) => row.message_id && row.date);
}

export async function loadFromUrl(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return parseCsvText(await res.text());
}

export async function loadFromFile(file) {
  return parseCsvText(await file.text());
}
