import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import type { Event } from "../api/types";
import { asha, inDays, makeEvent } from "../test/fixtures";
import { server } from "../test/server";
import { renderApp } from "../test/utils";

function serve(events: Event[]) {
  server.use(http.get("*/api/events", () => HttpResponse.json(events)));
}

const ticket = (name: string) => screen.findByRole("article", { name });

describe("events dashboard", () => {
  it("shows upcoming events as tickets, soonest first as 'Next up'", async () => {
    serve([
      makeEvent({ name: "Hamlet", price: "750.00", seats_available: 40 }),
      makeEvent({ name: "Python Bharat Conf", category: "conference", price: "0.00", starts_at: inDays(9) }),
    ]);
    renderApp("/", { as: asha });

    const hamlet = await ticket("Hamlet");
    expect(within(hamlet).getByText("Next up")).toBeInTheDocument();
    expect(within(hamlet).getByText("₹750")).toBeInTheDocument();
    expect(within(hamlet).getByText("40 seats left")).toBeInTheDocument();
    expect(within(hamlet).getByText("Prithvi Theatre, Mumbai")).toBeInTheDocument();
    expect(within(await ticket("Python Bharat Conf")).getByText("Free")).toBeInTheDocument();
  });

  it("disables Book with a visible reason when sold out or already started", async () => {
    serve([
      makeEvent({ name: "Full House", seats_available: 0 }),
      makeEvent({ name: "Doors Open", starts_at: inDays(-0.01) }),
      makeEvent({ name: "Few Left", seats_available: 3 }),
    ]);
    renderApp("/", { as: asha });

    const full = await ticket("Full House");
    expect(within(full).getByRole("button", { name: "Book" })).toBeDisabled();
    expect(within(full).getByText("Sold out")).toBeInTheDocument();

    const started = await ticket("Doors Open");
    expect(within(started).getByRole("button", { name: "Book" })).toBeDisabled();
    expect(within(started).getByText("Already started")).toBeInTheDocument();

    const few = await ticket("Few Left");
    expect(within(few).getByRole("button", { name: "Book" })).toBeEnabled();
    expect(within(few).getByText("Only 3 left")).toBeInTheDocument();
  });

  it("books a chosen number of tickets from the quantity picker", async () => {
    const ev = makeEvent({ name: "Hamlet", price: "750.00", seats_available: 3 });
    serve([ev]);
    let sent: unknown;
    server.use(
      http.post(`*/api/events/${ev.id}/book`, async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({}, { status: 201 });
      }),
    );
    const { user } = renderApp("/", { as: asha });

    await user.click(within(await ticket("Hamlet")).getByRole("button", { name: "Book" }));
    const dialog = screen.getByRole("dialog", { name: "Book Hamlet" });
    const more = within(dialog).getByRole("button", { name: "One more ticket" });

    await user.click(more);
    await user.click(more);
    expect(within(dialog).getByLabelText("Tickets")).toHaveValue(3);
    expect(more).toBeDisabled(); // can't pick more than the seats left
    expect(within(dialog).getByText("₹2,250")).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "Confirm booking" }));

    expect(await within(dialog).findByRole("heading", { name: "You're going" })).toBeInTheDocument();
    expect(sent).toEqual({ tickets: 3 });
    expect(screen.getByRole("status")).toHaveTextContent("Booked 3 tickets for Hamlet");
  });

  it("shows the server's reason when a booking is refused", async () => {
    const ev = makeEvent({ name: "Hamlet", seats_available: 2 });
    serve([ev]);
    server.use(
      http.post(`*/api/events/${ev.id}/book`, () =>
        HttpResponse.json({ detail: "Only 1 seats left", code: "NOT_ENOUGH_SEATS" }, { status: 409 }),
      ),
    );
    const { user } = renderApp("/", { as: asha });

    await user.click(within(await ticket("Hamlet")).getByRole("button", { name: "Book" }));
    const dialog = screen.getByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: "Confirm booking" }));

    expect(await within(dialog).findByRole("alert")).toHaveTextContent("Only 1 seats left");
  });

  it("closes the booking dialog with Escape", async () => {
    serve([makeEvent({ name: "Hamlet" })]);
    const { user } = renderApp("/", { as: asha });

    await user.click(within(await ticket("Hamlet")).getByRole("button", { name: "Book" }));
    await user.keyboard("{Escape}");

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("searches with the chosen filters", async () => {
    serve([makeEvent({ name: "Hamlet" })]);
    let query = "";
    server.use(
      http.get("*/api/events/search", ({ request }) => {
        query = new URL(request.url).search;
        return HttpResponse.json([makeEvent({ name: "Sundowner Beach Festival", category: "concert" })]);
      }),
    );
    const { user } = renderApp("/", { as: asha });
    await ticket("Hamlet");

    await user.type(screen.getByLabelText("Event name"), "sun");
    await user.click(screen.getByRole("radio", { name: "Concert" }));
    await user.type(screen.getByLabelText("Max price"), "4000");
    await user.click(screen.getByRole("button", { name: "Search" }));

    expect(await ticket("Sundowner Beach Festival")).toBeInTheDocument();
    expect(new URLSearchParams(query).get("q")).toBe("sun");
    expect(new URLSearchParams(query).get("category")).toBe("concert");
    expect(new URLSearchParams(query).get("max_price")).toBe("4000");
  });

  it("catches an inverted price range before searching", async () => {
    serve([]);
    const { user } = renderApp("/", { as: asha });

    await user.type(await screen.findByLabelText("Min price"), "900");
    await user.type(screen.getByLabelText("Max price"), "100");
    await user.click(screen.getByRole("button", { name: "Search" }));

    expect(screen.getByLabelText("Max price")).toHaveAccessibleDescription("Must be at least the min price");
  });

  it("offers to clear filters when a search finds nothing", async () => {
    serve([makeEvent({ name: "Hamlet" })]);
    server.use(http.get("*/api/events/search", () => HttpResponse.json([])));
    const { user } = renderApp("/", { as: asha });
    await ticket("Hamlet");

    await user.type(screen.getByLabelText("Event name"), "cricket");
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("No events match these filters.")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Clear filters" }));
    expect(await ticket("Hamlet")).toBeInTheDocument();
  });

  it("explains and offers a retry when events can't be loaded", async () => {
    let fail = true;
    server.use(
      http.get("*/api/events", () =>
        fail
          ? HttpResponse.json({ detail: "Internal server error", code: "INTERNAL_ERROR" }, { status: 500 })
          : HttpResponse.json([makeEvent({ name: "Hamlet" })]),
      ),
    );
    const { user } = renderApp("/", { as: asha });

    expect(await screen.findByText("Couldn't load events.", {}, { timeout: 4000 })).toBeInTheDocument();
    fail = false;
    await user.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(async () => expect(await ticket("Hamlet")).toBeInTheDocument());
  });
});
