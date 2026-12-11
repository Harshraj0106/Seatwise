import { useEvents } from "../api/hooks";

export function EventsPage() {
  const events = useEvents();
  return (
    <>
      <h1 className="font-display text-5xl font-extrabold">What's on</h1>
      <p className="mt-2 text-ink-soft">{events.data?.length ?? 0} upcoming events</p>
    </>
  );
}
