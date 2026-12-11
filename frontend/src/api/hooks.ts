import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";
import type { Booking, Event, EventInput, EventUpdate, Filters } from "./types";

const hasFilters = (f: Filters) => Object.values(f).some((v) => v !== undefined && v !== "");

/** Upcoming events; switches to the search endpoint as soon as any filter is set. */
export function useEvents(filters: Filters = {}) {
  return useQuery({
    queryKey: ["events", filters],
    queryFn: () =>
      hasFilters(filters)
        ? api<Event[]>("/api/events/search", { params: filters })
        : api<Event[]>("/api/events"),
  });
}

export function useEvent(id: number) {
  return useQuery({ queryKey: ["events", "one", id], queryFn: () => api<Event>(`/api/events/${id}`) });
}

export function useMyBookings() {
  return useQuery({ queryKey: ["bookings"], queryFn: () => api<Booking[]>("/api/bookings/me") });
}

/** After anything that moves seats, both lists are stale. */
function useRefresh() {
  const queries = useQueryClient();
  return () => {
    queries.invalidateQueries({ queryKey: ["events"] });
    queries.invalidateQueries({ queryKey: ["bookings"] });
  };
}

export function useBook() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ eventId, tickets }: { eventId: number; tickets: number }) =>
      api<Booking>(`/api/events/${eventId}/book`, { method: "POST", body: { tickets } }),
    onSettled: refresh, // also on failure: a 409 means our seat count was out of date
  });
}

export function useCancel() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (bookingId: number) => api<Booking>(`/api/bookings/${bookingId}/cancel`, { method: "POST" }),
    onSettled: refresh,
  });
}

export function useCreateEvent() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (input: EventInput) => api<Event>("/api/events", { method: "POST", body: input }),
    onSuccess: refresh,
  });
}

export function useUpdateEvent(id: number) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (input: EventUpdate) => api<Event>(`/api/events/${id}`, { method: "PUT", body: input }),
    onSuccess: refresh,
  });
}

export function useDeleteEvent() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (id: number) => api<void>(`/api/events/${id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
}

export function useAddSeats() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, seats }: { id: number; seats: number }) =>
      api<Event>(`/api/events/${id}/add-seats`, { method: "POST", body: { seats } }),
    onSuccess: refresh,
  });
}
