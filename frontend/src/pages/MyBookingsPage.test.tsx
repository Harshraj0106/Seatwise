import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import type { Booking } from "../api/types";
import { asha, inDays, makeBooking, makeEvent } from "../test/fixtures";
import { server } from "../test/server";
import { renderApp } from "../test/utils";

function serve(bookings: Booking[]) {
  server.use(http.get("*/api/bookings/me", () => HttpResponse.json(bookings)));
}

const ticket = (name: string) => screen.findByRole("article", { name });

describe("my bookings", () => {
  it("shows Cancel only on bookings that can still be cancelled", async () => {
    const past = makeEvent({ name: "Last Week's Gig", starts_at: inDays(-7) });
    serve([
      makeBooking({ event: { ...makeEvent({ name: "Hamlet" }) }, can_cancel: true }),
      makeBooking({ event: { ...makeEvent({ name: "Called Off" }) }, status: "cancelled", cancelled_at: inDays(-1), can_cancel: false }),
      makeBooking({ event: past, can_cancel: false }),
    ]);
    renderApp("/bookings", { as: asha });

    expect(within(await ticket("Hamlet")).getByRole("button", { name: "Cancel booking" })).toBeInTheDocument();

    const cancelled = await ticket("Called Off");
    expect(within(cancelled).queryByRole("button", { name: "Cancel booking" })).not.toBeInTheDocument();
    expect(within(cancelled).getByText("Cancelled")).toBeInTheDocument();

    const done = await ticket("Last Week's Gig");
    expect(within(done).queryByRole("button", { name: "Cancel booking" })).not.toBeInTheDocument();
    expect(within(done).getByText("Event has started")).toBeInTheDocument();
  });

  it("shows tickets and the price paid", async () => {
    serve([makeBooking({ event: { ...makeEvent({ name: "Hamlet" }) }, tickets: 3, total_price: "2250.00" })]);
    renderApp("/bookings", { as: asha });

    const hamlet = await ticket("Hamlet");
    expect(within(hamlet).getByText("3 tickets")).toBeInTheDocument();
    expect(within(hamlet).getByText("₹2,250")).toBeInTheDocument();
  });

  it("asks before cancelling, then cancels", async () => {
    const booking = makeBooking({ event: { ...makeEvent({ name: "Hamlet" }) }, tickets: 2 });
    let cancelled = false;
    server.use(
      http.get("*/api/bookings/me", () =>
        HttpResponse.json([cancelled ? { ...booking, status: "cancelled", can_cancel: false } : booking]),
      ),
      http.post(`*/api/bookings/${booking.id}/cancel`, () => {
        cancelled = true;
        return HttpResponse.json({ ...booking, status: "cancelled", can_cancel: false });
      }),
    );
    const { user } = renderApp("/bookings", { as: asha });

    await user.click(within(await ticket("Hamlet")).getByRole("button", { name: "Cancel booking" }));
    const dialog = screen.getByRole("dialog", { name: "Cancel this booking?" });
    expect(dialog).toHaveTextContent("2 tickets for Hamlet");
    await user.click(within(dialog).getByRole("button", { name: "Yes, cancel it" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Cancelled 2 tickets for Hamlet");
    expect(await within(await ticket("Hamlet")).findByText("Cancelled")).toBeInTheDocument();
  });

  it("keeps the booking when you back out of the confirmation", async () => {
    const booking = makeBooking({ event: { ...makeEvent({ name: "Hamlet" }) } });
    serve([booking]);
    let calls = 0;
    server.use(http.post(`*/api/bookings/${booking.id}/cancel`, () => (calls++, HttpResponse.json(booking))));
    const { user } = renderApp("/bookings", { as: asha });

    await user.click(within(await ticket("Hamlet")).getByRole("button", { name: "Cancel booking" }));
    await user.click(screen.getByRole("button", { name: "Keep booking" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(calls).toBe(0);
  });

  it("points to the events page when there are no bookings", async () => {
    serve([]);
    renderApp("/bookings", { as: asha });

    expect(await screen.findByText("You haven't booked anything yet.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Browse events" })).toHaveAttribute("href", "/");
  });
});
