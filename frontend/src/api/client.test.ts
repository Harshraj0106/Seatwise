import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";

import { server } from "../test/server";
import { api, ApiError, onSessionExpired, setToken } from "./client";

afterEach(() => {
  setToken(null);
  onSessionExpired(() => {});
});

describe("api client", () => {
  it("returns parsed JSON and sends the token as a bearer header", async () => {
    let auth: string | null = null;
    server.use(
      http.get("*/api/events", ({ request }) => {
        auth = request.headers.get("authorization");
        return HttpResponse.json([{ id: 1 }]);
      }),
    );
    setToken("abc");

    await expect(api("/api/events")).resolves.toEqual([{ id: 1 }]);
    expect(auth).toBe("Bearer abc");
  });

  it("sends JSON bodies and drops empty query params", async () => {
    let seen: { url?: string; body?: unknown } = {};
    server.use(
      http.post("*/api/things", async ({ request }) => {
        seen = { url: request.url, body: await request.json() };
        return HttpResponse.json({ ok: true }, { status: 201 });
      }),
    );

    await api("/api/things", { method: "POST", body: { tickets: 2 }, params: { q: "goa", venue: "" } });

    expect(seen.body).toEqual({ tickets: 2 });
    expect(new URL(seen.url!).search).toBe("?q=goa");
  });

  it("turns the API error shape into an ApiError", async () => {
    server.use(
      http.post("*/api/events", () =>
        HttpResponse.json(
          {
            detail: "Validation failed",
            code: "VALIDATION_ERROR",
            errors: [{ field: "price", message: "Input should be greater than or equal to 0" }],
          },
          { status: 422 },
        ),
      ),
    );

    const err: ApiError = await api("/api/events", { method: "POST", body: {} }).then(
      () => { throw new Error("expected a failure"); },
      (e) => e,
    );

    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 422, code: "VALIDATION_ERROR", message: "Validation failed" });
    expect(err.fieldErrors).toEqual({ price: "Input should be greater than or equal to 0" });
  });

  it("resolves to undefined for 204 No Content", async () => {
    server.use(http.delete("*/api/events/1", () => new HttpResponse(null, { status: 204 })));

    await expect(api("/api/events/1", { method: "DELETE" })).resolves.toBeUndefined();
  });

  it("reports an expired session when a logged-in request gets 401", async () => {
    const expired = vi.fn();
    onSessionExpired(expired);
    setToken("old");
    server.use(
      http.get("*/api/bookings/me", () =>
        HttpResponse.json({ detail: "Invalid or expired token", code: "INVALID_TOKEN" }, { status: 401 }),
      ),
    );

    await expect(api("/api/bookings/me")).rejects.toThrow("Invalid or expired token");
    expect(expired).toHaveBeenCalledOnce();
  });

  it("does not treat a failed login (no token yet) as an expired session", async () => {
    const expired = vi.fn();
    onSessionExpired(expired);
    server.use(
      http.post("*/api/auth/login", () =>
        HttpResponse.json({ detail: "Invalid email or password", code: "INVALID_CREDENTIALS" }, { status: 401 }),
      ),
    );

    await expect(api("/api/auth/login", { method: "POST", body: {} })).rejects.toThrow();
    expect(expired).not.toHaveBeenCalled();
  });

  it("gives a clear error when the server can't be reached", async () => {
    server.use(http.get("*/api/events", () => HttpResponse.error()));

    await expect(api("/api/events")).rejects.toMatchObject({
      code: "NETWORK",
      message: "Can't reach the server. Check your connection and try again.",
    });
  });
});
