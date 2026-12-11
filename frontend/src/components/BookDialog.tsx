import { useState } from "react";
import { Link } from "react-router";

import { ApiError } from "../api/client";
import { useBook } from "../api/hooks";
import type { Event } from "../api/types";
import { CATEGORY, formatPrice, total, when } from "../lib/format";
import { Button } from "./Button";
import { Dialog } from "./Dialog";
import { useToast } from "./Toast";

const plural = (n: number) => `${n} ${n === 1 ? "ticket" : "tickets"}`;

export function BookDialog({ event, onClose }: { event: Event; onClose: () => void }) {
  const [qty, setQty] = useState(1);
  const book = useBook();
  const toast = useToast();
  const max = event.seats_available;
  const valid = Number.isInteger(qty) && qty >= 1 && qty <= max;

  function confirm() {
    book.mutate(
      { eventId: event.id, tickets: qty },
      { onSuccess: () => toast(`Booked ${plural(qty)} for ${event.name}`) },
    );
  }

  return (
    <Dialog title={`Book ${event.name}`} onClose={onClose}>
      <p className="mt-1 text-ink-soft">
        {when(event.starts_at).full}
        <br />
        {event.venue}
      </p>

      {book.isSuccess ? (
        <Booked event={event} qty={qty} onClose={onClose} />
      ) : (
        <>
          <div className="mt-6 flex items-end justify-between gap-4">
            <div>
              <label htmlFor="qty" className="block text-sm font-semibold">
                Tickets
              </label>
              <div className="mt-1.5 flex items-center gap-2">
                <Stepper label="One fewer ticket" onClick={() => setQty((q) => q - 1)} disabled={qty <= 1}>
                  −
                </Stepper>
                <input
                  id="qty"
                  type="number"
                  inputMode="numeric"
                  min={1}
                  max={max}
                  value={Number.isNaN(qty) ? "" : qty}
                  onChange={(e) => setQty(e.target.valueAsNumber)}
                  aria-invalid={!valid || undefined}
                  aria-describedby="qty-help"
                  className="nums h-11 w-16 rounded-lg border border-line text-center text-lg font-semibold"
                />
                <Stepper label="One more ticket" onClick={() => setQty((q) => q + 1)} disabled={qty >= max}>
                  +
                </Stepper>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm text-ink-soft">
                {formatPrice(event.price)} × {Number.isNaN(qty) ? 0 : qty}
              </p>
              <p className="nums font-display text-4xl leading-none font-bold">
                {valid ? formatPrice(total(event.price, qty)) : "–"}
              </p>
            </div>
          </div>
          <p id="qty-help" className={`mt-2 text-sm ${valid ? "text-ink-soft" : "font-medium text-danger"}`}>
            {valid ? `${max.toLocaleString("en-IN")} seats left` : `Choose between 1 and ${max} tickets`}
          </p>

          {book.error && (
            <p role="alert" className="mt-4 rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
              {book.error instanceof ApiError ? book.error.message : "Booking failed. Try again."}
            </p>
          )}

          <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <Button variant="quiet" onClick={onClose}>
              Cancel
            </Button>
            <Button onClick={confirm} disabled={!valid} busy={book.isPending}>
              Confirm booking
            </Button>
          </div>
        </>
      )}
    </Dialog>
  );
}

function Stepper({ label, children, ...rest }: { label: string; children: string; onClick: () => void; disabled: boolean }) {
  return (
    <button
      type="button"
      aria-label={label}
      className="grid size-11 place-items-center rounded-lg text-xl font-bold ring-1 ring-line hover:bg-haze disabled:opacity-40"
      {...rest}
    >
      {children}
    </button>
  );
}

/** The one celebratory moment: the stub tears off the ticket. */
function Booked({ event, qty, onClose }: { event: Event; qty: number; onClose: () => void }) {
  const tone = CATEGORY[event.category];
  return (
    <div className="mt-6">
      <div aria-hidden className="flex h-20 overflow-hidden">
        <div className="flex flex-1 items-center rounded-l-xl bg-haze px-4">
          <span className="font-display text-2xl font-bold">{plural(qty)}</span>
        </div>
        <div className={`tear ${tone.bg} ${tone.fg} flex w-24 items-center justify-center rounded-r-xl border-l-2 border-dashed border-paper font-display text-xl font-bold`}>
          Admit
        </div>
      </div>
      <h3 className="mt-5 font-display text-3xl font-bold">You're going</h3>
      <p className="mt-1 text-ink-soft">
        {plural(qty)} for {event.name}, {formatPrice(total(event.price, qty))} in total.
      </p>
      <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Link to="/bookings" className="inline-flex min-h-11 items-center justify-center rounded-lg px-4 text-sm font-semibold ring-1 ring-line hover:bg-haze">
          See my bookings
        </Link>
        <Button onClick={onClose}>Done</Button>
      </div>
    </div>
  );
}
