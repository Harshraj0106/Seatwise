import { useId } from "react";

import type { Event } from "../api/types";
import { bookingBlocker, CATEGORY, formatPrice, seatsLabel, when } from "../lib/format";
import { Button } from "./Button";

/**
 * An event as a printed ticket: date block and details on the body, price and the Book
 * action on the stub, split by a perforation. The featured ticket paints its stub in the
 * event's category colour.
 */
export function TicketCard({ event, featured = false, onBook }: { event: Event; featured?: boolean; onBook: (e: Event) => void }) {
  const titleId = useId();
  const reasonId = useId();
  const tone = CATEGORY[event.category];
  const at = when(event.starts_at);
  const blocker = bookingBlocker(event);
  const low = !blocker && event.seats_available <= 10;

  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col overflow-hidden rounded-2xl bg-paper ring-1 ring-line sm:flex-row"
    >
      <div className={`flex flex-1 gap-4 sm:gap-5 ${featured ? "p-5 sm:p-7" : "p-4 sm:p-5"}`}>
        <div
          className={`${tone.bg} ${tone.fg} flex shrink-0 flex-col items-center justify-center rounded-xl text-center ${
            featured ? "w-20 py-3 sm:w-24" : "w-16 py-2 sm:w-[4.5rem]"
          }`}
        >
          <span className="text-sm font-semibold">{at.month}</span>
          <span className={`font-display leading-none font-extrabold ${featured ? "text-5xl" : "text-4xl"}`}>
            {at.day}
          </span>
          <span className="text-sm">{at.weekday}</span>
        </div>
        <div className="min-w-0 self-center">
          {featured && <p className="mb-1 text-sm font-semibold text-ink-soft">Next up</p>}
          <h3
            id={titleId}
            className={`font-display leading-[0.95] font-bold text-balance ${featured ? "text-4xl sm:text-6xl" : "text-2xl sm:text-3xl"}`}
          >
            {event.name}
          </h3>
          <p className="mt-2 text-ink">{event.venue}</p>
          <p className="mt-0.5 text-sm text-ink-soft">
            <span className={`font-semibold ${tone.text}`}>{tone.label}</span>, starts {at.time}
          </p>
        </div>
      </div>

      <span aria-hidden className="perf at-sm" style={featured ? { borderColor: "var(--color-line)" } : undefined} />

      <div
        className={`flex items-center justify-between gap-3 sm:flex-col sm:items-stretch sm:justify-center sm:text-center ${
          featured ? `${tone.bg} ${tone.fg} p-5 sm:w-56 sm:p-7` : "p-4 sm:w-44 sm:p-5"
        }`}
      >
        <div>
          <p className={`nums font-display leading-none font-bold ${featured ? "text-5xl" : "text-3xl"}`}>
            {formatPrice(event.price)}
          </p>
          <p
            id={reasonId}
            className={`mt-1.5 text-sm font-semibold ${featured ? "" : blocker || low ? "text-danger" : "text-ink-soft"}`}
          >
            {blocker ?? seatsLabel(event.seats_available)}
          </p>
        </div>
        <Button
          onClick={() => onBook(event)}
          disabled={!!blocker}
          aria-describedby={reasonId}
          className={`min-w-24 ${featured ? "bg-paper text-ink hover:bg-paper/90" : ""}`}
        >
          Book
        </Button>
      </div>
    </article>
  );
}

export function TicketSkeleton() {
  return (
    <div aria-hidden className="flex h-32 animate-pulse overflow-hidden rounded-2xl bg-paper ring-1 ring-line">
      <div className="m-4 w-16 rounded-xl bg-haze" />
      <div className="my-6 flex-1 space-y-3">
        <div className="h-6 w-2/3 rounded bg-haze" />
        <div className="h-4 w-1/3 rounded bg-haze" />
      </div>
    </div>
  );
}
