import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { loadSession } from "./auth/storage";
import { admin, asha } from "./test/fixtures";
import { server } from "./test/server";
import { renderApp } from "./test/utils";

function apiReturns(events: unknown[] = []) {
  server.use(
    http.get("*/api/events", () => HttpResponse.json(events)),
    http.get("*/api/events/search", () => HttpResponse.json(events)),
  );
}

describe("route guards", () => {
  it("sends anonymous visitors to log in", async () => {
    renderApp("/");

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
  });

  it("hides admin pages and the Admin link from regular users", async () => {
    apiReturns();
    renderApp("/admin", { as: asha });

    expect(await screen.findByRole("heading", { name: "Admins only" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Admin" })).not.toBeInTheDocument();
  });

  it("shows the Admin link to admins", async () => {
    apiReturns();
    renderApp("/", { as: admin });

    expect(await screen.findByRole("link", { name: "Admin" })).toBeInTheDocument();
  });

  it("logs out and explains why when the token stops working", async () => {
    server.use(
      http.get("*/api/events", () =>
        HttpResponse.json({ detail: "Invalid or expired token", code: "INVALID_TOKEN" }, { status: 401 }),
      ),
    );
    renderApp("/", { as: asha });

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Your session has ended. Log in again.");
    expect(loadSession()).toBeNull();
  });

  it("logs out from the header", async () => {
    apiReturns();
    const { user } = renderApp("/", { as: asha });

    await user.click(await screen.findByRole("button", { name: "Log out" }));

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    expect(loadSession()).toBeNull();
  });
});
