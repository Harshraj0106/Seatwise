import type { Booking, Event, Session, User } from "../api/types";

export const asha: User = { id: 1, email: "asha@example.com", name: "Asha Rao", role: "user" };
export const admin: User = { id: 2, email: "admin@example.com", name: "Admin", role: "admin" };

export function sessionFor(user: User): Session {
  return { access_token: `token-${user.id}`, token_type: "bearer", expires_in: 3600, user };
}

const DAY = 24 * 60 * 60 * 1000;

/** An ISO time relative to the real clock, e.g. inDays(2) or inDays(-1) for a started event. */
export function inDays(days: number) {
  return new Date(Date.now() + days * DAY).toISOString();
}

let nextId = 100;

export function makeEvent(overrides: Partial<Event> = {}): Event {
  const id = overrides.id ?? nextId++;
  return {
    id,
    code: `EV-${id}`,
    name: "Hamlet",
    venue: "Prithvi Theatre, Mumbai",
    category: "theatre",
    starts_at: inDays(5),
    price: "750.00",
    seats_available: 40,
    ...overrides,
  };
}

export function makeBooking(overrides: Partial<Booking> = {}): Booking {
  const ev = makeEvent();
  return {
    id: nextId++,
    event: { id: ev.id, code: ev.code, name: ev.name, venue: ev.venue, category: ev.category, starts_at: ev.starts_at },
    tickets: 2,
    unit_price: "750.00",
    total_price: "1500.00",
    status: "confirmed",
    booked_at: inDays(-1),
    cancelled_at: null,
    can_cancel: true,
    ...overrides,
  };
}
