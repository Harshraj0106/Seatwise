import type { Category, Event } from "../api/types";

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const rupeesPaise = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2 });

/** "1499.00" -> "₹1,499", "99.50" -> "₹99.50", "0.00" -> "Free". Indian digit grouping (₹1,00,000). */
export function formatPrice(price: string | number) {
  const n = Number(price);
  if (n === 0) return "Free";
  return Number.isInteger(n) ? rupees.format(n) : rupeesPaise.format(n);
}

/** price x tickets in whole paise, so 33.33 x 3 is 99.99 and not 99.99000000000001. */
export function total(price: string, tickets: number) {
  return (Math.round(Number(price) * 100) * tickets) / 100;
}

/** Date parts in the viewer's own timezone; the API sends UTC. */
export function when(iso: string) {
  const d = new Date(iso);
  const part = (opts: Intl.DateTimeFormatOptions) => d.toLocaleString("en-IN", opts);
  return {
    day: part({ day: "numeric" }),
    month: part({ month: "short" }),
    weekday: part({ weekday: "short" }),
    time: part({ hour: "numeric", minute: "2-digit" }),
    full: part({ weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }),
  };
}

export function hasStarted(ev: Pick<Event, "starts_at">, now = Date.now()) {
  return Date.parse(ev.starts_at) <= now;
}

/** Why Book is disabled, or null when it isn't. */
export function bookingBlocker(ev: Event, now = Date.now()) {
  if (hasStarted(ev, now)) return "Already started";
  if (ev.seats_available === 0) return "Sold out";
  return null;
}

export function seatsLabel(n: number) {
  return n <= 10 ? `Only ${n} left` : `${n.toLocaleString("en-IN")} seats left`;
}

// Class names are written out in full because Tailwind only generates classes it can see.
// `text` is the colour for the category name on white; marigold is darkened to pass contrast.
export const CATEGORY: Record<Category, { label: string; bg: string; fg: string; text: string; chip: string }> = {
  concert: {
    label: "Concert", bg: "bg-concert", fg: "text-ink", text: "text-[#8a5c00]",
    chip: "peer-checked:bg-concert peer-checked:text-ink",
  },
  conference: {
    label: "Conference", bg: "bg-conference", fg: "text-white", text: "text-conference",
    chip: "peer-checked:bg-conference peer-checked:text-white",
  },
  sports: {
    label: "Sports", bg: "bg-sports", fg: "text-white", text: "text-sports",
    chip: "peer-checked:bg-sports peer-checked:text-white",
  },
  theatre: {
    label: "Theatre", bg: "bg-theatre", fg: "text-white", text: "text-theatre",
    chip: "peer-checked:bg-theatre peer-checked:text-white",
  },
};
