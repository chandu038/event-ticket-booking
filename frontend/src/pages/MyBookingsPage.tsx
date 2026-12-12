import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CalendarDays,
  CheckCircle2,
  Shield,
  Ticket,
  User,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";

import { apiRequest } from "../lib/api";
import { Button } from "../components/ui/button";
import { Card, CardContent } from "../components/ui/card";
import { Skeleton } from "../components/ui/skeleton";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";

type Booking = {
  id: number;
  event_id: number;
  ticket_count: number;
  total_price: number | string;
  booked_at: string;
  status: string;
};

type EventInfo = {
  id: number;
  code?: string;
  name: string;
  venue: string;
  date_time: string;
};

type Profile = {
  id: number;
  name: string;
  email: string;
  role: string;
};

const IST = "Asia/Kolkata";

const sentence = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).toLowerCase();

const formatMoney = (value: number | string) =>
  `₹${Number(value).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;

function formatDateTime(value?: string) {
  if (!value) return "Unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unavailable";
  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: IST,
  });
}

const isConfirmed = (b: Booking) => b.status.toLowerCase() === "confirmed";
const isCancelled = (b: Booking) => b.status.toLowerCase() === "cancelled";

// Confirmed bookings first, newest first; cancelled bookings sink to the bottom.
function sortBookings(list: Booking[]) {
  return [...list].sort((a, b) => {
    const rank = Number(isCancelled(a)) - Number(isCancelled(b));
    if (rank !== 0) return rank;
    return new Date(b.booked_at).getTime() - new Date(a.booked_at).getTime();
  });
}

export default function MyBookingsPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [events, setEvents] = useState<EventInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<Booking | null>(null);
  const [busy, setBusy] = useState(false);

  const fetchBookings = useCallback(
    () => apiRequest<Booking[]>("/api/bookings/me"),
    []
  );

  useEffect(() => {
    let active = true;

    Promise.allSettled([
      fetchBookings(),
      apiRequest<EventInfo[]>("/api/events"),
      apiRequest<Profile>("/api/auth/me"),
    ]).then(([bookingResult, eventResult, profileResult]) => {
      if (!active) return;

      if (bookingResult.status === "fulfilled") {
        setBookings(sortBookings(bookingResult.value));
      } else {
        setError(
          bookingResult.reason instanceof Error
            ? bookingResult.reason.message
            : "Could not load your bookings."
        );
      }

      if (eventResult.status === "fulfilled") setEvents(eventResult.value);
      if (profileResult.status === "fulfilled") setProfile(profileResult.value);
    }).finally(() => {
      if (active) setLoading(false);
    });

    return () => {
      active = false;
    };
  }, [fetchBookings]);

  const eventFor = (id: number) => events.find((e) => e.id === id);

  function canCancel(booking: Booking) {
    const event = eventFor(booking.event_id);
    return (
      isConfirmed(booking) &&
      !!event &&
      new Date(event.date_time).getTime() > Date.now()
    );
  }

  async function confirmCancel() {
    if (!selected || busy || !canCancel(selected)) return;

    setBusy(true);
    try {
      await apiRequest(`/api/bookings/${selected.id}/cancel`, { method: "POST" });
      toast.success("Booking cancelled", {
        description: "Your seats have been released.",
      });
      setSelected(null);
      try {
        setBookings(sortBookings(await fetchBookings()));
      } catch {
        toast.error("Cancelled, but the list could not refresh. Reload the page.");
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Cancellation failed.");
    } finally {
      setBusy(false);
    }
  }

  const confirmedCount = bookings.filter(isConfirmed).length;
  const cancelledCount = bookings.filter(isCancelled).length;

  const isAdmin = profile?.role?.toLowerCase() === "admin";
  const RoleIcon = isAdmin ? Shield : User;
  const roleLabel = isAdmin ? "Admin" : "Customer";

  return (
    <section className="space-y-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-foreground">My bookings</h1>
          <p className="mt-2 text-muted-foreground">
            Manage your tickets and upcoming experiences.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {profile && (
            <div
              className={
                isAdmin
                  ? "flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-3 py-1.5 text-xs text-primary"
                  : "flex items-center gap-2 rounded-full border border-success/30 bg-success/10 px-3 py-1.5 text-xs text-success"
              }
            >
              <RoleIcon className="size-3.5" aria-hidden="true" />
              <span className="max-w-32 truncate font-medium text-foreground">
                {profile.name}
              </span>
              <span>· {roleLabel}</span>
            </div>
          )}

          <Button asChild variant="outline">
            <Link to="/events">Explore events</Link>
          </Button>
        </div>
      </header>

      {error && (
        <p role="alert" className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
          {error}
        </p>
      )}

      {loading ? (
        <div className="space-y-4" aria-busy="true">
          {[0, 1].map((i) => (
            <Skeleton key={i} className="h-40 w-full rounded-xl" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <StatCard label="Total bookings" value={bookings.length} />
            <StatCard label="Confirmed" value={confirmedCount} tone="success" />
            <StatCard label="Cancelled" value={cancelledCount} tone="destructive" />
          </div>

          {bookings.length === 0 && !error ? (
            <Card>
              <CardContent className="flex flex-col items-center py-16 text-center">
                <Ticket className="mb-3 size-9 text-muted-foreground" aria-hidden="true" />
                <h2 className="text-lg font-semibold text-foreground">No bookings yet</h2>
                <p className="mt-2 text-sm text-muted-foreground">
                  Your tickets will appear here after you book.
                </p>
                <Button asChild className="mt-5">
                  <Link to="/events">Browse events</Link>
                </Button>
              </CardContent>
            </Card>
          ) : (
            <ul className="space-y-4">
              {bookings.map((booking) => {
                const event = eventFor(booking.event_id);
                const eligible = canCancel(booking);
                const cancelled = isCancelled(booking);

                return (
                  <li key={booking.id}>
                    <Card className={cancelled ? "border-destructive/40" : "border-success/40"}>
                      <CardContent className="p-5 sm:p-6">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="min-w-0">
                            <div className="flex flex-wrap items-center gap-2 text-xs">
                              <span className="rounded-md bg-muted px-2 py-0.5 font-medium text-foreground">
                                Booking #{booking.id}
                              </span>
                              {event?.code && (
                                <span className="rounded-md bg-sky-100 px-2 py-0.5 font-medium text-sky-800 dark:bg-sky-900/40 dark:text-sky-200">
                                  {event.code}
                                </span>
                              )}
                              <span className="rounded-md bg-amber-100 px-2 py-0.5 font-medium text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
                                Event ID {booking.event_id}
                              </span>
                            </div>
                            <h2 className="mt-2 truncate text-lg font-semibold text-foreground">
                              {event?.name ?? `Event #${booking.event_id}`}
                            </h2>
                            {event?.venue && (
                              <p className="mt-1 text-sm text-muted-foreground">{event.venue}</p>
                            )}
                          </div>

                          {cancelled ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-destructive/10 px-2.5 py-1 text-xs font-medium text-destructive">
                              <XCircle className="size-3" aria-hidden="true" />
                              {sentence("cancelled")}
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-success/10 px-2.5 py-1 text-xs font-medium text-success">
                              <CheckCircle2 className="size-3" aria-hidden="true" />
                              {sentence("confirmed")}
                            </span>
                          )}
                        </div>

                        <dl className="mt-5 grid grid-cols-2 gap-4 border-t pt-5 text-sm sm:grid-cols-4">
                          <div>
                            <dt className="text-muted-foreground">Tickets</dt>
                            <dd className="mt-1 font-semibold text-foreground">{booking.ticket_count}</dd>
                          </div>
                          <div>
                            <dt className="text-muted-foreground">Total</dt>
                            <dd className="mt-1 font-semibold text-foreground">{formatMoney(booking.total_price)}</dd>
                          </div>
                          <div>
                            <dt className="text-muted-foreground">Booked on</dt>
                            <dd className="mt-1 font-semibold text-foreground">{formatDateTime(booking.booked_at)}</dd>
                          </div>
                          <div>
                            <dt className="text-muted-foreground">Event date</dt>
                            <dd className="mt-1 font-semibold text-foreground">{formatDateTime(event?.date_time)}</dd>
                          </div>
                        </dl>

                        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t pt-4">
                          <p className="flex items-center gap-2 text-xs text-muted-foreground">
                            <CalendarDays className="size-3.5" aria-hidden="true" />
                            {cancelled
                              ? "This booking was cancelled."
                              : eligible
                                ? "Cancellation available until the event starts."
                                : "Cancellation is no longer available."}
                          </p>

                          {!cancelled && (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={!eligible || busy}
                              onClick={() => setSelected(booking)}
                            >
                              <XCircle className="mr-1.5 size-3.5" aria-hidden="true" />
                              Cancel booking
                            </Button>
                          )}
                        </div>
                      </CardContent>
                    </Card>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}

      <AlertDialog
        open={selected !== null}
        onOpenChange={(open: boolean) => {
          if (!open && !busy) setSelected(null);
        }}
      >
        <AlertDialogContent className="sm:max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle>Cancel this booking?</AlertDialogTitle>
            <AlertDialogDescription>
              Booking #{selected?.id} for event ID {selected?.event_id} will be
              marked cancelled and its tickets returned to availability. This
              cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={busy} variant={undefined} size={undefined}>Keep booking</AlertDialogCancel>
            <AlertDialogAction
              disabled={busy}
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={(e) => {
                e.preventDefault();
                void confirmCancel();
              } } variant={undefined} size={undefined}            >
              {busy ? "Cancelling…" : "Confirm cancellation"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </section>
  );
}

function StatCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone?: "success" | "destructive";
}) {
  const color =
    tone === "success"
      ? "text-success"
      : tone === "destructive"
        ? "text-destructive"
        : "text-foreground";

  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className={`mt-1 text-3xl font-bold ${color}`}>{value}</p>
      </CardContent>
    </Card>
  );
}