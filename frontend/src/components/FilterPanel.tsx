import { useState, type FormEvent } from "react";

import { CATEGORIES, type Filters } from "../api/types";
import { CATEGORY } from "../lib/format";
import { hasErrors, type Errors } from "../lib/validate";
import { Button } from "./Button";
import { Field } from "./Field";

type Draft = {
  q: string;
  venue: string;
  category: string;
  from: string; // yyyy-mm-dd from the date input
  to: string;
  min: string;
  max: string;
};

const EMPTY: Draft = { q: "", venue: "", category: "", from: "", to: "", min: "", max: "" };

// Date inputs give a local calendar day; the API wants instants, so send that day's bounds.
const startOfDay = (d: string) => (d ? new Date(`${d}T00:00:00`).toISOString() : undefined);
const endOfDay = (d: string) => (d ? new Date(`${d}T23:59:59.999`).toISOString() : undefined);

function check(d: Draft): Errors<keyof Draft> {
  const neg = (v: string) => (v !== "" && Number(v) < 0 ? "Can't be negative" : undefined);
  return {
    min: neg(d.min),
    max: neg(d.max) ?? (d.min !== "" && d.max !== "" && Number(d.max) < Number(d.min) ? "Must be at least the min price" : undefined),
    to: d.from && d.to && d.to < d.from ? "Must be on or after the From date" : undefined,
  };
}

/** Search form. Nothing is sent until the form passes the same range checks the API makes. */
export function FilterPanel({ onApply }: { onApply: (f: Filters) => void }) {
  const [d, setD] = useState<Draft>(EMPTY);
  const [errors, setErrors] = useState<Errors<keyof Draft>>({});
  const [open, setOpen] = useState(false);

  const set = (key: keyof Draft) => (e: { target: { value: string } }) => setD((x) => ({ ...x, [key]: e.target.value }));

  function submit(e: FormEvent) {
    e.preventDefault();
    const found = check(d);
    setErrors(found);
    if (hasErrors(found)) return;
    onApply({
      q: d.q.trim() || undefined,
      venue: d.venue.trim() || undefined,
      category: (d.category || undefined) as Filters["category"],
      date_from: startOfDay(d.from),
      date_to: endOfDay(d.to),
      min_price: d.min || undefined,
      max_price: d.max || undefined,
    });
    setOpen(false);
  }

  function clear() {
    setD(EMPTY);
    setErrors({});
    onApply({});
  }

  return (
    <aside aria-label="Filters" className="lg:sticky lg:top-6 lg:self-start">
      <button
        type="button"
        aria-expanded={open}
        aria-controls="filter-form"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between rounded-xl bg-paper px-4 py-3 font-semibold ring-1 ring-line lg:hidden"
      >
        Filters
        <span aria-hidden>{open ? "−" : "+"}</span>
      </button>
      <form
        id="filter-form"
        onSubmit={submit}
        noValidate
        className={`${open ? "block" : "hidden"} mt-3 space-y-4 rounded-2xl bg-paper p-5 ring-1 ring-line lg:mt-0 lg:block`}
      >
        <Field label="Event name" value={d.q} onChange={set("q")} placeholder="Hamlet, derby…" />
        <Field label="Venue or city" value={d.venue} onChange={set("venue")} placeholder="Mumbai" />

        <fieldset>
          <legend className="text-sm font-semibold">Category</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {[{ value: "", label: "Any", chip: "peer-checked:bg-ink peer-checked:text-white" }, ...CATEGORIES.map((c) => ({ value: c, ...CATEGORY[c] }))].map(
              (opt) => (
                <label key={opt.value || "any"} className="cursor-pointer">
                  <input
                    type="radio"
                    name="category"
                    value={opt.value}
                    checked={d.category === opt.value}
                    onChange={set("category")}
                    className="peer sr-only"
                  />
                  <span
                    className={`block rounded-full px-3 py-1.5 text-sm font-semibold ring-1 ring-line peer-focus-visible:outline-3 peer-focus-visible:outline-concert peer-checked:ring-0 ${opt.chip}`}
                  >
                    {opt.label}
                  </span>
                </label>
              ),
            )}
          </div>
        </fieldset>

        <div className="grid grid-cols-2 gap-3">
          <Field label="From" type="date" value={d.from} onChange={set("from")} error={errors.from} />
          <Field label="To" type="date" value={d.to} onChange={set("to")} error={errors.to} />
          <Field label="Min price" type="number" inputMode="decimal" min={0} step="1" value={d.min} onChange={set("min")} error={errors.min} />
          <Field label="Max price" type="number" inputMode="decimal" min={0} step="1" value={d.max} onChange={set("max")} error={errors.max} />
        </div>

        <div className="flex gap-2 pt-1">
          <Button type="submit" className="flex-1">
            Search
          </Button>
          <Button type="button" variant="quiet" onClick={clear}>
            Clear
          </Button>
        </div>
      </form>
    </aside>
  );
}
