import { useId, useState } from "react";
import { Link } from "react-router";

import { ApiError } from "../api/client";
import { useCancel, useMyBookings } from "../api/hooks";
import type { Booking } from "../api/types";
import { Button } from "../components/Button";
import { Dialog } from "../components/Dialog";
import { TicketSkeleton } from "../components/TicketCard";
import { useToast } from "../components/Toast";
import { CATEGORY, formatPrice, when } from "../lib/format";

const plural = (n: number) => `${n} ${n === 1 ? "ticket" : "tickets"}`;

export function MyBookingsPage() {
  const bookings = useMyBookings();
  const [target, setTarget] = useState<Booking | null>(null);
  const list = bookings.data ?? [];

  return (
    <>
      <h1 className="font-display text-5xl leading-none font-extrabold sm:text-7xl">My bookings</h1>

      <section aria-label="Bookings" aria-busy={bookings.isPending} className="mt-8 max-w-3xl space-y-4">
        {bookings.isPending ? (
          [0, 1].map((i) => <TicketSkeleton key={i} />)
        ) : bookings.isError ? (
          <div role="alert" className="rounded-2xl border-2 border-dashed border-line px-6 py-12 text-center">
            <p className="font-display text-3xl font-bold">Couldn't load your bookings.</p>
            <p className="mt-2 text-ink-soft">{bookings.error.message}</p>
            <Button className="mt-4" onClick={() => bookings.refetch()}>
              Try again
            </Button>
          </div>
        ) : list.length === 0 ? (
          <div className="rounded-2xl border-2 border-dashed border-line px-6 py-12 text-center">
            <p className="font-display text-3xl font-bold">You haven't booked anything yet.</p>
            <Link to="/" className="mt-4 inline-block font-semibold underline underline-offset-4">
              Browse events
            </Link>
          </div>
        ) : (
          list.map((b) => <BookingTicket key={b.id} booking={b} onCancel={setTarget} />)
        )}
      </section>

      {target && <CancelDialog booking={target} onClose={() => setTarget(null)} />}
    </>
  );
}

function BookingTicket({ booking: b, onCancel }: { booking: Booking; onCancel: (b: Booking) => void }) {
  const titleId = useId();
  const tone = CATEGORY[b.event.category];
  const at = when(b.event.starts_at);
  const cancelled = b.status === "cancelled";

  return (
    <article aria-labelledby={titleId} className="flex flex-col overflow-hidden rounded-2xl bg-paper ring-1 ring-line sm:flex-row">
      <div className={`flex flex-1 gap-4 p-4 sm:p-5 ${cancelled ? "opacity-60" : ""}`}>
        <div
          className={`flex w-16 shrink-0 flex-col items-center justify-center rounded-xl py-2 text-center ${
            cancelled ? "bg-haze text-ink-soft" : `${tone.bg} ${tone.fg}`
          }`}
        >
          <span className="text-sm font-semibold">{at.month}</span>
          <span className="font-display text-4xl leading-none font-extrabold">{at.day}</span>
          <span className="text-sm">{at.weekday}</span>
        </div>
        <div className="min-w-0 self-center">
          <h2 id={titleId} className={`font-display text-2xl leading-tight font-bold sm:text-3xl ${cancelled ? "line-through decoration-2" : ""}`}>
            {b.event.name}
          </h2>
          <p className="mt-1">{b.event.venue}</p>
          <p className="mt-0.5 text-sm text-ink-soft">Starts {at.time}, booking #{b.id}</p>
        </div>
      </div>

      <span aria-hidden className="perf at-sm" />

      <div className="flex items-center justify-between gap-3 p-4 sm:w-48 sm:flex-col sm:items-stretch sm:justify-center sm:p-5 sm:text-center">
        <div>
          <p className="font-semibold">{plural(b.tickets)}</p>
          <p className="nums font-display text-3xl leading-none font-bold">{formatPrice(b.total_price)}</p>
        </div>
        {cancelled ? (
          <p className="rounded-full bg-haze px-3 py-1.5 text-sm font-semibold text-ink-soft">Cancelled</p>
        ) : b.can_cancel ? (
          <Button variant="quiet" onClick={() => onCancel(b)}>
            Cancel booking
          </Button>
        ) : (
          <p className="text-sm font-semibold text-ink-soft">Event has started</p>
        )}
      </div>
    </article>
  );
}

function CancelDialog({ booking: b, onClose }: { booking: Booking; onClose: () => void }) {
  const cancel = useCancel();
  const toast = useToast();

  function confirm() {
    cancel.mutate(b.id, {
      onSuccess: () => {
        toast(`Cancelled ${plural(b.tickets)} for ${b.event.name}`);
        onClose();
      },
    });
  }

  return (
    <Dialog title="Cancel this booking?" onClose={onClose}>
      <p className="mt-2 text-ink-soft">
        {plural(b.tickets)} for {b.event.name} on {when(b.event.starts_at).full}. The seats go back on sale and this
        can't be undone.
      </p>
      {cancel.error && (
        <p role="alert" className="mt-4 rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
          {cancel.error instanceof ApiError ? cancel.error.message : "Couldn't cancel. Try again."}
        </p>
      )}
      <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Button variant="quiet" onClick={onClose}>
          Keep booking
        </Button>
        <Button variant="danger" onClick={confirm} busy={cancel.isPending}>
          Yes, cancel it
        </Button>
      </div>
    </Dialog>
  );
}
