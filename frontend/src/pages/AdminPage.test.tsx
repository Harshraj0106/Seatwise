import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { admin, makeEvent } from "../test/fixtures";
import { server } from "../test/server";
import { renderApp } from "../test/utils";

const hamlet = makeEvent({ name: "Hamlet", code: "HAMLET-MUM", seats_available: 40 });

function serve() {
  server.use(
    http.get("*/api/events", () => HttpResponse.json([hamlet])),
    http.get(`*/api/events/${hamlet.id}`, () => HttpResponse.json(hamlet)),
  );
}

const row = (name: string) => screen.findByRole("row", { name: new RegExp(name) });

describe("admin area", () => {
  it("lists events with their actions", async () => {
    serve();
    renderApp("/admin", { as: admin });

    const r = await row("Hamlet");
    expect(within(r).getByText("HAMLET-MUM")).toBeInTheDocument();
    expect(within(r).getByText("40")).toBeInTheDocument();
    expect(within(r).getByRole("link", { name: "Edit Hamlet" })).toHaveAttribute("href", `/admin/events/${hamlet.id}/edit`);
    expect(within(r).getByRole("button", { name: "Add seats to Hamlet" })).toBeInTheDocument();
    expect(within(r).getByRole("button", { name: "Delete Hamlet" })).toBeInTheDocument();
  });

  it("creates an event, validating fields first", async () => {
    serve();
    let body: Record<string, unknown> | undefined;
    server.use(
      http.post("*/api/events", async ({ request }) => {
        body = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ ...hamlet, ...body, id: 999 }, { status: 201 });
      }),
    );
    const { user, router } = renderApp("/admin", { as: admin });

    await user.click(await screen.findByRole("link", { name: "New event" }));
    await user.click(await screen.findByRole("button", { name: "Create event" }));
    expect(screen.getByLabelText("Event code")).toHaveAccessibleDescription("Enter a code");
    expect(screen.getByLabelText("Name")).toHaveAccessibleDescription("Enter a name");
    expect(body).toBeUndefined();

    await user.type(screen.getByLabelText("Event code"), "nh7-pune");
    await user.type(screen.getByLabelText("Name"), "NH7 Weekender");
    await user.type(screen.getByLabelText("Venue"), "Mahalaxmi Lawns, Pune");
    await user.selectOptions(screen.getByLabelText("Category"), "concert");
    await user.type(screen.getByLabelText("Starts"), "2030-12-20T19:30");
    await user.type(screen.getByLabelText("Ticket price (₹)"), "1499.50");
    await user.type(screen.getByLabelText("Seats"), "500");
    await user.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/admin"));
    expect(body).toEqual({
      code: "NH7-PUNE",
      name: "NH7 Weekender",
      venue: "Mahalaxmi Lawns, Pune",
      category: "concert",
      starts_at: new Date("2030-12-20T19:30").toISOString(),
      price: "1499.50",
      seats_available: 500,
    });
    expect(screen.getByRole("status")).toHaveTextContent("Created NH7 Weekender");
  });

  it("shows a taken code on the code field", async () => {
    serve();
    server.use(
      http.post("*/api/events", () =>
        HttpResponse.json({ detail: "Event code 'HAMLET-MUM' is already in use", code: "EVENT_CODE_TAKEN" }, { status: 409 }),
      ),
    );
    const { user } = renderApp("/admin/events/new", { as: admin });

    await user.type(await screen.findByLabelText("Event code"), "HAMLET-MUM");
    await user.type(screen.getByLabelText("Name"), "Hamlet again");
    await user.type(screen.getByLabelText("Venue"), "Here");
    await user.type(screen.getByLabelText("Starts"), "2030-12-20T19:30");
    await user.type(screen.getByLabelText("Ticket price (₹)"), "100");
    await user.type(screen.getByLabelText("Seats"), "10");
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(await screen.findByText("Event code 'HAMLET-MUM' is already in use")).toBeInTheDocument();
    expect(screen.getByLabelText("Event code")).toHaveAccessibleDescription("Event code 'HAMLET-MUM' is already in use");
  });

  it("edits an event without touching seats", async () => {
    serve();
    let body: Record<string, unknown> | undefined;
    server.use(
      http.put(`*/api/events/${hamlet.id}`, async ({ request }) => {
        body = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ ...hamlet, ...body });
      }),
    );
    const { user } = renderApp(`/admin/events/${hamlet.id}/edit`, { as: admin });

    const name = await screen.findByDisplayValue("Hamlet");
    expect(screen.queryByLabelText("Seats")).not.toBeInTheDocument();
    await user.clear(name);
    await user.type(name, "Hamlet (revival)");
    await user.click(screen.getByRole("button", { name: "Save changes" }));

    await waitFor(() => expect(body).toBeDefined());
    expect(body).toMatchObject({ name: "Hamlet (revival)", code: "HAMLET-MUM", price: "750.00" });
    expect(body).not.toHaveProperty("seats_available");
    expect(screen.getByRole("status")).toHaveTextContent("Saved Hamlet (revival)");
  });

  it("warns that deleting cancels bookings, then deletes", async () => {
    serve();
    let deleted = false;
    server.use(http.delete(`*/api/events/${hamlet.id}`, () => ((deleted = true), new HttpResponse(null, { status: 204 }))));
    const { user } = renderApp("/admin", { as: admin });

    await user.click(within(await row("Hamlet")).getByRole("button", { name: "Delete Hamlet" }));
    const dialog = screen.getByRole("dialog", { name: "Delete Hamlet?" });
    expect(dialog).toHaveTextContent("Confirmed bookings for it will be cancelled.");
    await user.click(within(dialog).getByRole("button", { name: "Delete event" }));

    await waitFor(() => expect(deleted).toBe(true));
    expect(await screen.findByRole("status")).toHaveTextContent("Deleted Hamlet");
  });

  it("adds seats with a positive whole number", async () => {
    serve();
    let body: unknown;
    server.use(
      http.post(`*/api/events/${hamlet.id}/add-seats`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ ...hamlet, seats_available: 90 });
      }),
    );
    const { user } = renderApp("/admin", { as: admin });

    await user.click(within(await row("Hamlet")).getByRole("button", { name: "Add seats to Hamlet" }));
    const dialog = screen.getByRole("dialog", { name: "Add seats to Hamlet" });
    const input = within(dialog).getByLabelText("Seats to add");

    await user.type(input, "0");
    await user.click(within(dialog).getByRole("button", { name: "Add seats" }));
    expect(input).toHaveAccessibleDescription("Enter a whole number of at least 1");

    await user.clear(input);
    await user.type(input, "50");
    await user.click(within(dialog).getByRole("button", { name: "Add seats" }));

    await waitFor(() => expect(body).toEqual({ seats: 50 }));
    expect(await screen.findByRole("status")).toHaveTextContent("Added 50 seats to Hamlet");
  });
});
