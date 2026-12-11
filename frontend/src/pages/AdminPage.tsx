import { useState, type FormEvent } from "react";
import { Link } from "react-router";

import { ApiError } from "../api/client";
import { useAddSeats, useDeleteEvent, useEvents } from "../api/hooks";
import type { Event } from "../api/types";
import { Button } from "../components/Button";
import { Dialog } from "../components/Dialog";
import { Field } from "../components/Field";
import { useToast } from "../components/Toast";
import { CATEGORY, formatPrice, when } from "../lib/format";

type Action = { kind: "delete" | "seats"; event: Event } | null;

export function AdminPage() {
  const events = useEvents();
  const [action, setAction] = useState<Action>(null);
  const list = events.data ?? [];

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl leading-none font-extrabold sm:text-7xl">Manage events</h1>
          <p className="mt-3 text-ink-soft">Upcoming events. Changes go live immediately.</p>
        </div>
        <Link
          to="/admin/events/new"
          className="inline-flex min-h-11 items-center rounded-lg bg-ink px-4 text-sm font-semibold text-white hover:bg-ink/90"
        >
          New event
        </Link>
      </div>

      <div className="mt-8 overflow-x-auto rounded-2xl bg-paper ring-1 ring-line">
        {events.isPending ? (
          <p className="p-6 text-ink-soft">Loading events…</p>
        ) : events.isError ? (
          <p role="alert" className="p-6 text-danger">
            Couldn't load events. {events.error.message}
          </p>
        ) : list.length === 0 ? (
          <p className="p-6 text-ink-soft">No upcoming events. Create one to put it on sale.</p>
        ) : (
          <table className="w-full min-w-[44rem] text-left text-sm">
            <thead className="border-b border-line text-ink-soft">
              <tr>
                <th scope="col" className="px-4 py-3 font-semibold">Event</th>
                <th scope="col" className="px-4 py-3 font-semibold">Starts</th>
                <th scope="col" className="px-4 py-3 text-right font-semibold">Price</th>
                <th scope="col" className="px-4 py-3 text-right font-semibold">Seats left</th>
                <th scope="col" className="px-4 py-3"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {list.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold">{ev.name}</p>
                    <p className="text-ink-soft">
                      <span className={`font-semibold ${CATEGORY[ev.category].text}`}>{CATEGORY[ev.category].label}</span>{" "}
                      <span>{ev.code}</span>
                    </p>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">{when(ev.starts_at).full}</td>
                  <td className="nums px-4 py-3 text-right">{formatPrice(ev.price)}</td>
                  <td className={`nums px-4 py-3 text-right ${ev.seats_available === 0 ? "font-semibold text-danger" : ""}`}>
                    {ev.seats_available === 0 ? "Sold out" : ev.seats_available.toLocaleString("en-IN")}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-1">
                      <Link
                        to={`/admin/events/${ev.id}/edit`}
                        aria-label={`Edit ${ev.name}`}
                        className="rounded-md px-3 py-2 font-semibold hover:bg-haze"
                      >
                        Edit
                      </Link>
                      <button
                        aria-label={`Add seats to ${ev.name}`}
                        onClick={() => setAction({ kind: "seats", event: ev })}
                        className="rounded-md px-3 py-2 font-semibold whitespace-nowrap hover:bg-haze"
                      >
                        Add seats
                      </button>
                      <button
                        aria-label={`Delete ${ev.name}`}
                        onClick={() => setAction({ kind: "delete", event: ev })}
                        className="rounded-md px-3 py-2 font-semibold text-danger hover:bg-danger/10"
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {action?.kind === "delete" && <DeleteDialog event={action.event} onClose={() => setAction(null)} />}
      {action?.kind === "seats" && <SeatsDialog event={action.event} onClose={() => setAction(null)} />}
    </>
  );
}

function ErrorLine({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="mt-4 rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
      {error instanceof ApiError ? error.message : "Something went wrong. Try again."}
    </p>
  );
}

function DeleteDialog({ event, onClose }: { event: Event; onClose: () => void }) {
  const del = useDeleteEvent();
  const toast = useToast();

  return (
    <Dialog title={`Delete ${event.name}?`} onClose={onClose}>
      <p className="mt-2 text-ink-soft">
        It disappears from the events list. Confirmed bookings for it will be cancelled.
      </p>
      <ErrorLine error={del.error} />
      <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Button variant="quiet" onClick={onClose}>
          Keep event
        </Button>
        <Button
          variant="danger"
          busy={del.isPending}
          onClick={() =>
            del.mutate(event.id, {
              onSuccess: () => {
                toast(`Deleted ${event.name}`);
                onClose();
              },
            })
          }
        >
          Delete event
        </Button>
      </div>
    </Dialog>
  );
}

function SeatsDialog({ event, onClose }: { event: Event; onClose: () => void }) {
  const add = useAddSeats();
  const toast = useToast();
  const [value, setValue] = useState("");
  const [error, setError] = useState<string>();

  function submit(e: FormEvent) {
    e.preventDefault();
    const n = Number(value);
    if (!/^\d+$/.test(value) || n < 1) return setError("Enter a whole number of at least 1");
    if (n > 100_000) return setError("Add at most 100,000 seats at a time");
    setError(undefined);
    add.mutate(
      { id: event.id, seats: n },
      {
        onSuccess: () => {
          toast(`Added ${n} seats to ${event.name}`);
          onClose();
        },
      },
    );
  }

  return (
    <Dialog title={`Add seats to ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} noValidate>
        <p className="mt-2 text-ink-soft">{event.seats_available} seats are left now.</p>
        <div className="mt-5">
          <Field label="Seats to add" type="number" inputMode="numeric" min={1} value={value} onChange={(e) => setValue(e.target.value)} error={error} />
        </div>
        <ErrorLine error={add.error} />
        <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button type="button" variant="quiet" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" busy={add.isPending}>
            Add seats
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
