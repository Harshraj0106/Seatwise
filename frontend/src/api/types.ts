// Mirrors the backend's response shapes. Money stays a string ("1499.00") end to end.

export type Category = "concert" | "conference" | "sports" | "theatre";
export const CATEGORIES: Category[] = ["concert", "conference", "sports", "theatre"];

export type Role = "user" | "admin";

export type User = { id: number; email: string; name: string; role: Role };

export type Session = {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
};

export type Event = {
  id: number;
  code: string;
  name: string;
  venue: string;
  category: Category;
  starts_at: string;
  price: string;
  seats_available: number;
};

export type EventInput = Omit<Event, "id">;
export type EventUpdate = Omit<EventInput, "seats_available">;

export type Booking = {
  id: number;
  event: Pick<Event, "id" | "code" | "name" | "venue" | "category" | "starts_at">;
  tickets: number;
  unit_price: string;
  total_price: string;
  status: "confirmed" | "cancelled";
  booked_at: string;
  cancelled_at: string | null;
  can_cancel: boolean;
};

export type Filters = {
  q?: string;
  venue?: string;
  category?: Category | "";
  date_from?: string;
  date_to?: string;
  min_price?: string;
  max_price?: string;
};
