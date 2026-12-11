import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { ApiError } from "../api/client";
import { useCreateEvent, useEvent, useUpdateEvent } from "../api/hooks";
import { CATEGORIES, type Category, type Event } from "../api/types";
import { Button } from "../components/Button";
import { Field, SelectField } from "../components/Field";
import { useToast } from "../components/Toast";
import { CATEGORY } from "../lib/format";
import { hasErrors, type Errors } from "../lib/validate";

type Form = { code: string; name: string; venue: string; category: Category; starts: string; price: string; seats: string };
type Key = keyof Form;

const BLANK: Form = { code: "", name: "", venue: "", category: "concert", starts: "", price: "", seats: "" };

/** ISO instant -> the "yyyy-mm-ddThh:mm" a datetime-local input shows, in the admin's timezone. */
function toLocalInput(iso: string) {
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

function check(f: Form, isNew: boolean, original?: Form): Errors<Key> {
  const startsChanged = !original || f.starts !== original.starts;
  return {
    code: !f.code.trim() ? "Enter a code" : /^[A-Za-z0-9-]{3,20}$/.test(f.code.trim()) ? undefined : "Use 3 to 20 letters, digits or dashes",
    name: f.name.trim() ? undefined : "Enter a name",
    venue: f.venue.trim() ? undefined : "Enter a venue",
    starts: !f.starts
      ? "Choose a start time"
      : startsChanged && new Date(f.starts).getTime() <= Date.now()
        ? "Must be in the future"
        : undefined,
    price:
      f.price === ""
        ? "Enter a price (0 for a free event)"
        : !/^\d+(\.\d{1,2})?$/.test(f.price)
          ? "Use a number with at most 2 decimal places"
          : undefined,
    seats: !isNew ? undefined : /^\d+$/.test(f.seats) ? undefined : "Enter a whole number, 0 or more",
  };
}

export function EventFormPage() {
  const { id } = useParams();
  return id ? <EditEvent id={Number(id)} /> : <EventForm />;
}

function EditEvent({ id }: { id: number }) {
  const ev = useEvent(id);
  if (ev.isPending) return <p className="text-ink-soft">Loading event…</p>;
  if (ev.isError)
    return (
      <p role="alert" className="text-danger">
        Couldn't load this event. {ev.error.message}
      </p>
    );
  return <EventForm event={ev.data} />;
}

function EventForm({ event }: { event?: Event }) {
  const isNew = !event;
  const original: Form | undefined = event && {
    code: event.code,
    name: event.name,
    venue: event.venue,
    category: event.category,
    starts: toLocalInput(event.starts_at),
    price: event.price,
    seats: String(event.seats_available),
  };
  const [f, setF] = useState<Form>(original ?? BLANK);
  const [errors, setErrors] = useState<Errors<Key>>({});
  const create = useCreateEvent();
  const update = useUpdateEvent(event?.id ?? 0);
  const save = isNew ? create : update;
  const toast = useToast();
  const navigate = useNavigate();

  const set = (key: Key) => (e: { target: { value: string } }) => setF((x) => ({ ...x, [key]: e.target.value }));

  function submit(e: FormEvent) {
    e.preventDefault();
    const found = check(f, isNew, original);
    setErrors(found);
    if (hasErrors(found)) return;

    const body = {
      code: f.code.trim().toUpperCase(),
      name: f.name.trim(),
      venue: f.venue.trim(),
      category: f.category,
      starts_at: new Date(f.starts).toISOString(),
      price: f.price,
    };
    const done = {
      onSuccess: () => {
        toast(isNew ? `Created ${body.name}` : `Saved ${body.name}`);
        navigate("/admin");
      },
      onError: (err: Error) => {
        if (!(err instanceof ApiError)) return;
        const map: Record<string, Key> = { starts_at: "starts", seats_available: "seats" };
        const fields = Object.fromEntries(Object.entries(err.fieldErrors).map(([k, v]) => [map[k] ?? k, v]));
        if (err.code === "EVENT_CODE_TAKEN") fields.code = err.message;
        setErrors(fields);
      },
    };
    if (isNew) create.mutate({ ...body, seats_available: Number(f.seats) }, done);
    else update.mutate(body, done);
  }

  const showTopError = save.error instanceof ApiError && !save.error.errors.length && save.error.code !== "EVENT_CODE_TAKEN";

  return (
    <div className="max-w-2xl">
      <Link to="/admin" className="text-sm font-semibold text-ink-soft hover:text-ink">
        Back to events
      </Link>
      <h1 className="mt-2 font-display text-5xl leading-none font-extrabold">{isNew ? "New event" : `Edit ${event.name}`}</h1>

      <form onSubmit={submit} noValidate className="mt-8 space-y-5 rounded-2xl bg-paper p-5 ring-1 ring-line sm:p-8">
        {showTopError && (
          <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
            {(save.error as ApiError).message}
          </p>
        )}
        <div className="grid gap-5 sm:grid-cols-[1fr_2fr]">
          <Field label="Event code" value={f.code} onChange={set("code")} error={errors.code} hint="3 to 20 letters, digits or dashes" autoCapitalize="characters" />
          <Field label="Name" value={f.name} onChange={set("name")} error={errors.name} />
        </div>
        <Field label="Venue" value={f.venue} onChange={set("venue")} error={errors.venue} placeholder="Prithvi Theatre, Mumbai" />
        <div className="grid gap-5 sm:grid-cols-2">
          <SelectField label="Category" value={f.category} onChange={set("category")}>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {CATEGORY[c].label}
              </option>
            ))}
          </SelectField>
          <Field label="Starts" type="datetime-local" value={f.starts} onChange={set("starts")} error={errors.starts} />
        </div>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Ticket price (₹)" type="number" inputMode="decimal" min={0} step="0.01" value={f.price} onChange={set("price")} error={errors.price} />
          {isNew ? (
            <Field label="Seats" type="number" inputMode="numeric" min={0} value={f.seats} onChange={set("seats")} error={errors.seats} />
          ) : (
            <p className="self-end text-sm text-ink-soft">
              Seats can only be added, from the events list, so bookings made while you edit are never overwritten.
            </p>
          )}
        </div>
        <div className="flex gap-2 pt-2">
          <Button type="submit" busy={save.isPending}>
            {isNew ? "Create event" : "Save changes"}
          </Button>
          <Link to="/admin" className="inline-flex min-h-11 items-center rounded-lg px-4 text-sm font-semibold ring-1 ring-line hover:bg-haze">
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
