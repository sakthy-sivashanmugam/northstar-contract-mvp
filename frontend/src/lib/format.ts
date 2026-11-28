// Display formatting. Dates are shown in full ("17 Feb 2027") per DESIGN.md.

const dateFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

const dateTimeFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

/** Format an ISO calendar date (YYYY-MM-DD) without any timezone shift. */
export function formatDate(isoDate: string): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  if (!y || !m || !d) return isoDate;
  return dateFormatter.format(new Date(Date.UTC(y, m - 1, d)));
}

export function formatDateTime(isoDateTime: string): string {
  const parsed = new Date(isoDateTime);
  return Number.isNaN(parsed.getTime()) ? isoDateTime : dateTimeFormatter.format(parsed);
}

/** Group a decimal string's integer part ("64000.00" -> "64,000.00") without float maths. */
export function formatMoney(value: string | null, currency: string): string {
  if (value === null) return "Not recorded";
  const [whole = "0", fraction] = value.split(".");
  const negative = whole.startsWith("-");
  const digits = negative ? whole.slice(1) : whole;
  const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${currency} ${negative ? "-" : ""}${grouped}${fraction !== undefined ? `.${fraction}` : ""}`;
}

/** Signed day count with a true minus sign for expired contracts. */
export function formatDays(days: number): string {
  return days < 0 ? `−${Math.abs(days)}` : String(days);
}

export function describeDays(days: number): string {
  if (days < 0) return `Ended ${Math.abs(days)} ${Math.abs(days) === 1 ? "day" : "days"} ago`;
  if (days === 0) return "Ends today";
  return `${days} ${days === 1 ? "day" : "days"} left`;
}
