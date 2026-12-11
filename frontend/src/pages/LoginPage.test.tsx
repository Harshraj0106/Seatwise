import { screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { asha, sessionFor } from "../test/fixtures";
import { server } from "../test/server";
import { renderApp } from "../test/utils";

function noEvents() {
  server.use(http.get("*/api/events", () => HttpResponse.json([])));
}

describe("login", () => {
  it("shows inline errors and sends nothing when fields are empty or malformed", async () => {
    let calls = 0;
    server.use(http.post("*/api/auth/login", () => (calls++, HttpResponse.json({}))));
    const { user } = renderApp("/login");

    await user.click(screen.getByRole("button", { name: "Log in" }));

    expect(screen.getByLabelText("Email")).toHaveAccessibleDescription("Enter your email");
    expect(screen.getByLabelText("Password")).toHaveAccessibleDescription("Enter your password");
    expect(screen.getByLabelText("Email")).toHaveAttribute("aria-invalid", "true");

    await user.type(screen.getByLabelText("Email"), "asha@");
    await user.click(screen.getByRole("button", { name: "Log in" }));

    expect(screen.getByLabelText("Email")).toHaveAccessibleDescription("Enter a valid email address");
    expect(calls).toBe(0);
  });

  it("logs in and lands on the events page", async () => {
    noEvents();
    let sent: unknown;
    server.use(
      http.post("*/api/auth/login", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json(sessionFor(asha));
      }),
    );
    const { user } = renderApp("/login");

    await user.type(screen.getByLabelText("Email"), "asha@example.com");
    await user.type(screen.getByLabelText("Password"), "s3cret-pass");
    await user.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("heading", { name: "What's on" })).toBeInTheDocument();
    expect(sent).toEqual({ email: "asha@example.com", password: "s3cret-pass" });
    expect(screen.getByText("Asha Rao")).toBeInTheDocument();
  });

  it("shows the server's message when the credentials are wrong", async () => {
    server.use(
      http.post("*/api/auth/login", () =>
        HttpResponse.json({ detail: "Invalid email or password", code: "INVALID_CREDENTIALS" }, { status: 401 }),
      ),
    );
    const { user } = renderApp("/login");

    await user.type(screen.getByLabelText("Email"), "asha@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong-pass");
    await user.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password");
    expect(screen.getByRole("button", { name: "Log in" })).toBeEnabled();
  });

  it("sends you back to the page you asked for after logging in", async () => {
    server.use(
      http.post("*/api/auth/login", () => HttpResponse.json(sessionFor(asha))),
      http.get("*/api/bookings/me", () => HttpResponse.json([])),
    );
    const { user, router } = renderApp("/bookings");

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    await user.type(screen.getByLabelText("Email"), "asha@example.com");
    await user.type(screen.getByLabelText("Password"), "s3cret-pass");
    await user.click(screen.getByRole("button", { name: "Log in" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/bookings"));
  });
});
