// Stable palette keyed by category name so charts and the table stay in sync.
const PALETTE = [
  "#0d7377",
  "#2a9d8f",
  "#e76f51",
  "#f4a261",
  "#457b9d",
  "#1d3557",
  "#6d597a",
  "#b56576",
  "#5c677d",
  "#8d99ae",
];

const cache = new Map();

export function categoryColor(name) {
  if (!name) return PALETTE[0];
  if (cache.has(name)) return cache.get(name);
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) >>> 0;
  const color = PALETTE[hash % PALETTE.length];
  cache.set(name, color);
  return color;
}
