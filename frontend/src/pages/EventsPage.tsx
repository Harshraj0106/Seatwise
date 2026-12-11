import { useState } from "react";

import { useEvents } from "../api/hooks";
import type { Event, Filters } from "../api/types";
import { BookDialog } from "../components/BookDialog";
import { Button } from "../components/Button";
import { FilterPanel } from "../components/FilterPanel";
import { TicketCard, TicketSkeleton } from "../components/TicketCard";

export function EventsPage() {
  const [filters, setFilters] = useState<Filters>({});
  const [panelKey, setPanelKey] = useState(0); // remounting the panel resets its fields
  const [booking, setBooking] = useState<Event | null>(null);
  const events = useEvents(filters);
  const filtered = Object.keys(filters).some((k) => filters[k as keyof Filters]);

  function clearAll() {
    setFilters({});
    setPanelKey((k) => k + 1);
  }

  const list = events.data ?? [];

  return (
    <>
      <div>
        <h1 className="font-display text-5xl leading-none font-extrabold sm:text-7xl">What's on</h1>
        <p className="mt-3 text-ink-soft" aria-live="polite">
          {events.isSuccess &&
            (filtered ? `${list.length} matching ${list.length === 1 ? "event" : "events"}` : `${list.length} upcoming events`)}
        </p>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-[17rem_1fr] lg:gap-10">
        <FilterPanel key={panelKey} onApply={setFilters} />

        <section aria-label="Events" aria-busy={events.isPending} className="min-w-0 space-y-4">
          {events.isPending ? (
            [0, 1, 2].map((i) => <TicketSkeleton key={i} />)
          ) : events.isError ? (
            <Notice title="Couldn't load events.">
              <p>{events.error.message}</p>
              <Button className="mt-4" onClick={() => events.refetch()}>
                Try again
              </Button>
            </Notice>
          ) : list.length === 0 ? (
            filtered ? (
              <Notice title="No events match these filters.">
                <p>Try a wider date range or another category.</p>
                <Button className="mt-4" variant="quiet" onClick={clearAll}>
                  Clear filters
                </Button>
              </Notice>
            ) : (
              <Notice title="Nothing on sale right now.">
                <p>New events are added often. Check back soon.</p>
              </Notice>
            )
          ) : (
            list.map((ev, i) => (
              <TicketCard key={ev.id} event={ev} featured={!filtered && i === 0} onBook={setBooking} />
            ))
          )}
        </section>
      </div>

      {booking && <BookDialog event={booking} onClose={() => setBooking(null)} />}
    </>
  );
}

function Notice({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border-2 border-dashed border-line px-6 py-12 text-center text-ink-soft">
      <p className="font-display text-3xl font-bold text-ink">{title}</p>
      <div className="mt-2">{children}</div>
    </div>
  );
}
