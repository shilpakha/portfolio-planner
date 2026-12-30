const rupees = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const price = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 4 });
const units = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 4 });
const show = (format, value) =>
  value === null || value === undefined ? "–" : format.format(Number(value));

export const formatMoney = (value) => show(rupees, value);
// With the sign before the symbol: -₹500.00
export const formatRupees = (value) =>
  Number(value) < 0 ? `-₹${formatMoney(-value)}` : `₹${formatMoney(value)}`;
export const formatPrice = (value) => show(price, value);
export const formatUnits = (value) => show(units, value);

export function formatPercent(value) {
  if (value === null || value === undefined) return "–";
  return `${Number(value) > 0 ? "+" : ""}${Number(value).toFixed(2)}%`;
}

export function formatDate(day) {
  return new Date(`${day}T00:00:00`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function today() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 10);
}

// A class for colouring gains and losses. The sign in the text says the same thing.
export function tone(value) {
  const number = Number(value ?? 0);
  return number > 0 ? "gain" : number < 0 ? "loss" : "";
}
