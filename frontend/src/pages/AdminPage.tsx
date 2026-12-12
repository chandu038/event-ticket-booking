import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CalendarDays, Pencil, Plus, Trash2, Users } from "lucide-react";
import { toast } from "sonner";

import { apiRequest } from "../lib/api";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Card, CardContent } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Skeleton } from "../components/ui/skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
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

type EventItem = {
  id: number;
  code: string;
  name: string;
  venue: string;
  category: string;
  date_time: string;
  end_time: string | null;
  ticket_price: string | number;
  total_seats: number;
  available_seats: number;
};

type UserProfile = {
  id: number;
  name: string;
  email: string;
  role: string;
};

type EventForm = {
  code: string;
  name: string;
  venue: string;
  category: string;
  date_time: string;
  end_time: string;
  ticket_price: string;
  total_seats: string;
};

// TODO: confirm these match the backend's accepted categories.
const CATEGORIES = ["concert", "conference", "sports", "theatre"] as const;
const IST = "Asia/Kolkata";

// Every status the backend reports, so the admin sees all events.
const STATUSES = ["upcoming", "live", "closed", "started"] as const;

const EMPTY_FORM: EventForm = {
  code: "",
  name: "",
  venue: "",
  category: "concert",
  date_time: "",
  end_time: "",
  ticket_price: "",
  total_seats: "",
};

const sentence = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).toLowerCase();

// Converts an ISO timestamp to the value a datetime-local input expects,
// in the browser's local time.
function toLocalInputValue(iso: string | null) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}`
  );
}

function formatDateTime(iso: string | null) {
  if (!iso) return "Not set";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: IST,
  });
}

const formatMoney = (value: string | number) =>
  `₹${Number(value).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;

function errorMessage(err: unknown, fallback: string) {
  return err instanceof Error ? err.message : fallback;
}

// Loads every status in parallel. allSettled keeps the table usable if one
// status request fails. Events are sorted by start time, newest first.
async function fetchAllEvents(): Promise<EventItem[]> {
  const results = await Promise.allSettled(
    STATUSES.map((status) =>
      apiRequest<EventItem[]>(`/api/events/by-status?status=${status}`)
    )
  );

  const events = results.flatMap((result) =>
    result.status === "fulfilled" ? result.value : []
  );

  const failed = results.some((result) => result.status === "rejected");
  if (failed && events.length === 0) {
    throw new Error("Unable to load events.");
  }

  // Remove duplicates in case an event appears under more than one status.
  const unique = new Map(events.map((event) => [event.id, event]));

  return [...unique.values()].sort(
    (a, b) => new Date(b.date_time).getTime() - new Date(a.date_time).getTime()
  );
}

export default function AdminPage() {
  const navigate = useNavigate();

  const [authorized, setAuthorized] = useState(false);
  const [checking, setChecking] = useState(true);
  const [accessError, setAccessError] = useState("");

  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<EventItem | null>(null);
  const [form, setForm] = useState<EventForm>(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [seatsEvent, setSeatsEvent] = useState<EventItem | null>(null);
  const [seatsToAdd, setSeatsToAdd] = useState("");
  const [seatsError, setSeatsError] = useState("");
  const [addingSeats, setAddingSeats] = useState(false);

  const [deleteEvent, setDeleteEvent] = useState<EventItem | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadEvents = useCallback(async () => {
    setEvents(await fetchAllEvents());
  }, []);

  // ProtectedRoute already enforces admin access; this confirms the role
  // for rendering and surfaces stale-session errors.
  useEffect(() => {
    let active = true;

    async function initialize() {
      if (!sessionStorage.getItem("access_token")) {
        navigate("/login", { replace: true });
        return;
      }

      try {
        const user = await apiRequest<UserProfile>("/api/auth/me");
        if (!active) return;

        if (user.role?.toLowerCase() !== "admin") {
          setAccessError("Admin access required.");
          return;
        }

        setAuthorized(true);
        setLoading(true);
        const data = await fetchAllEvents();
        if (active) setEvents(data);
      } catch (err) {
        if (active) setAccessError(errorMessage(err, "Unable to open the admin dashboard."));
      } finally {
        if (active) {
          setLoading(false);
          setChecking(false);
        }
      }
    }

    initialize();
    return () => {
      active = false;
    };
  }, [navigate]);

  const totalSeats = events.reduce((sum, e) => sum + e.total_seats, 0);
  const availableSeats = events.reduce((sum, e) => sum + e.available_seats, 0);

  function updateForm<K extends keyof EventForm>(key: K, value: EventForm[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function openCreate() {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setFormOpen(true);
  }

  function openEdit(event: EventItem) {
    setEditing(event);
    setForm({
      code: event.code,
      name: event.name,
      venue: event.venue,
      category: event.category,
      date_time: toLocalInputValue(event.date_time),
      end_time: toLocalInputValue(event.end_time),
      ticket_price: String(event.ticket_price),
      total_seats: String(event.total_seats),
    });
    setFormError("");
    setFormOpen(true);
  }

  function closeForm() {
    if (saving) return;
    setFormOpen(false);
    setEditing(null);
    setFormError("");
  }

  async function handleSave(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (saving) return;
    setFormError("");

    const start = new Date(form.date_time);
    if (Number.isNaN(start.getTime())) {
      setFormError("Choose a valid start date and time.");
      return;
    }

    // New events must start in the future. Edits are validated by the backend.
    if (!editing && start.getTime() <= Date.now()) {
      setFormError("New events must start in the future.");
      return;
    }

    // End time is optional, but if given it must be after the start.
    let endIso: string | null = null;
    if (form.end_time) {
      const end = new Date(form.end_time);
      if (Number.isNaN(end.getTime())) {
        setFormError("Choose a valid end date and time.");
        return;
      }
      if (end.getTime() <= start.getTime()) {
        setFormError("End time must be after the start time.");
        return;
      }
      endIso = end.toISOString();
    }

    const price = Number(form.ticket_price);
    if (!Number.isFinite(price) || price < 0) {
      setFormError("Enter a valid ticket price.");
      return;
    }

    const seats = Number(form.total_seats);
    if (!Number.isInteger(seats) || seats < 1) {
      setFormError("Total seats must be a whole number of at least 1.");
      return;
    }

    const payload = {
      code: form.code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category,
      date_time: start.toISOString(),
      end_time: endIso,
      ticket_price: price,
      total_seats: seats,
    };

    setSaving(true);
    try {
      if (editing) {
        await apiRequest(`/api/events/${editing.id}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        toast.success("Event updated", { description: payload.name });
      } else {
        await apiRequest("/api/events", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        toast.success("Event created", { description: payload.name });
      }
      setFormOpen(false);
      setEditing(null);
      setForm(EMPTY_FORM);
      await loadEvents();
    } catch (err) {
      setFormError(errorMessage(err, "Unable to save event."));
    } finally {
      setSaving(false);
    }
  }

  function openAddSeats(event: EventItem) {
    setSeatsEvent(event);
    setSeatsToAdd("");
    setSeatsError("");
  }

  async function handleAddSeats(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!seatsEvent || addingSeats) return;

    const count = Number(seatsToAdd);
    if (!Number.isInteger(count) || count < 1) {
      setSeatsError("Enter a whole number of at least 1.");
      return;
    }

    setAddingSeats(true);
    setSeatsError("");
    try {
      await apiRequest(`/api/events/${seatsEvent.id}/add-seats`, {
        method: "POST",
        body: JSON.stringify({ seats: count }),
      });
      toast.success(`${count} seats added`, { description: seatsEvent.name });
      setSeatsEvent(null);
      setSeatsToAdd("");
      await loadEvents();
    } catch (err) {
      setSeatsError(errorMessage(err, "Unable to add seats."));
    } finally {
      setAddingSeats(false);
    }
  }

  async function confirmDelete() {
    if (!deleteEvent || deleting) return;
    setDeleting(true);
    try {
      await apiRequest(`/api/events/${deleteEvent.id}`, { method: "DELETE" });
      toast.success("Event deleted", { description: deleteEvent.name });
      setDeleteEvent(null);
      await loadEvents();
    } catch (err) {
      toast.error(errorMessage(err, "Unable to delete event."));
    } finally {
      setDeleting(false);
    }
  }

  if (checking) {
    return (
      <section role="status" aria-live="polite" className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-32 w-full" />
      </section>
    );
  }

  if (!authorized) {
    return (
      <Card className="mx-auto max-w-md">
        <CardContent className="p-8 text-center">
          <h1 className="text-2xl font-semibold text-foreground">Access restricted</h1>
          <p role="alert" className="mt-3 text-sm text-destructive">
            {accessError || "You need an administrator account."}
          </p>
          <Button asChild variant="outline" className="mt-6">
            <Link to="/events">Back to events</Link>
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <section className="space-y-7">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Admin dashboard</h1>
          <p className="mt-2 text-muted-foreground">
            Create events, update details and manage seating.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="mr-2 size-4" aria-hidden="true" />
          Create event
        </Button>
      </header>

      <div className="grid gap-4 sm:grid-cols-3">
        <SummaryCard icon={CalendarDays} label="All events" value={events.length} />
        <SummaryCard icon={Users} label="Total seats" value={totalSeats} />
        <SummaryCard icon={Users} label="Available seats" value={availableSeats} />
      </div>

      <Card className="overflow-hidden py-0">
        <div className="border-b p-5">
          <h2 className="text-lg font-semibold text-foreground">Manage events</h2>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : events.length === 0 ? (
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            No events yet. Create your first event to get started.
          </CardContent>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead className="bg-muted/50 text-xs text-muted-foreground">
                <tr>
                  <th scope="col" className="px-5 py-3 font-medium">Event</th>
                  <th scope="col" className="px-5 py-3 font-medium">Category</th>
                  <th scope="col" className="px-5 py-3 font-medium">Starts</th>
                  <th scope="col" className="px-5 py-3 font-medium">Ends</th>
                  <th scope="col" className="px-5 py-3 font-medium">Price</th>
                  <th scope="col" className="px-5 py-3 font-medium">Seats</th>
                  <th scope="col" className="px-5 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {events.map((event) => (
                  <tr key={event.id} className="hover:bg-muted/30">
                    <td className="px-5 py-4">
                      <p className="font-semibold text-foreground">{event.name}</p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs">
                        <span className="rounded-md bg-sky-100 px-2 py-0.5 font-medium text-sky-800 dark:bg-sky-900/40 dark:text-sky-200">
                          {event.code}
                        </span>
                        <span className="rounded-md bg-amber-100 px-2 py-0.5 font-medium text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
                          Event ID {event.id}
                        </span>
                        <span className="text-muted-foreground">{event.venue}</span>
                      </div>
                    </td>
                    <td className="px-5 py-4">
                      <Badge variant="secondary">{sentence(event.category)}</Badge>
                    </td>
                    <td className="px-5 py-4 text-muted-foreground">
                      {formatDateTime(event.date_time)}
                    </td>
                    <td className="px-5 py-4 text-muted-foreground">
                      {event.end_time ? (
                        formatDateTime(event.end_time)
                      ) : (
                        <Badge variant="outline">Not set</Badge>
                      )}
                    </td>
                    <td className="px-5 py-4 font-medium text-foreground">
                      {formatMoney(event.ticket_price)}
                    </td>
                    <td className="px-5 py-4 text-muted-foreground">
                      {event.available_seats} / {event.total_seats}
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex justify-end gap-2">
                        <Button variant="outline" size="sm" onClick={() => openEdit(event)}>
                          <Pencil className="mr-1.5 size-3.5" aria-hidden="true" />
                          Edit
                        </Button>
                        <Button variant="outline" size="sm" onClick={() => openAddSeats(event)}>
                          <Plus className="mr-1.5 size-3.5" aria-hidden="true" />
                          Seats
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          className="text-destructive hover:text-destructive"
                          onClick={() => setDeleteEvent(event)}
                        >
                          <Trash2 className="mr-1.5 size-3.5" aria-hidden="true" />
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Create / edit */}
      <Dialog open={formOpen} onOpenChange={(open: boolean) => !open && closeForm()}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>{editing ? "Edit event" : "Create event"}</DialogTitle>
            <DialogDescription>
              {editing
                ? "Changes are validated by the server, including code uniqueness and existing bookings."
                : "Event codes must be unique."}
            </DialogDescription>
          </DialogHeader>

          <form onSubmit={handleSave} className="space-y-5">
            {formError && (
              <p role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive">
                {formError}
              </p>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="event-code">Event code</Label>
                <Input id="event-code" required maxLength={50} value={form.code}
                  onChange={(e) => updateForm("code", e.target.value)} placeholder="EVT2027002" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-category">Category</Label>
                <select id="event-category" value={form.category}
                  onChange={(e) => updateForm("category", e.target.value)}
                  className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm text-foreground shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{sentence(c)}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-name">Event name</Label>
                <Input id="event-name" required value={form.name}
                  onChange={(e) => updateForm("name", e.target.value)} placeholder="Workshop on AI" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-venue">Venue</Label>
                <Input id="event-venue" required value={form.venue}
                  onChange={(e) => updateForm("venue", e.target.value)} placeholder="Convention centre" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-date">Start date & time</Label>
                <Input id="event-date" type="datetime-local" required value={form.date_time}
                  onChange={(e) => updateForm("date_time", e.target.value)} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-end">End date & time</Label>
                <Input id="event-end" type="datetime-local" value={form.end_time}
                  onChange={(e) => updateForm("end_time", e.target.value)} />
                <p className="text-xs text-muted-foreground">
                  Optional. Without it, the event shows as Started after it begins.
                </p>
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-price">Ticket price (₹)</Label>
                <Input id="event-price" type="number" min="0" step="0.01" required value={form.ticket_price}
                  onChange={(e) => updateForm("ticket_price", e.target.value)} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="event-seats">Total seats</Label>
                <Input id="event-seats" type="number" min="1" step="1" required value={form.total_seats}
                  onChange={(e) => updateForm("total_seats", e.target.value)} />
              </div>
            </div>

            <DialogFooter className="gap-2">
              <Button type="button" variant="outline" onClick={closeForm} disabled={saving}>Cancel</Button>
              <Button type="submit" disabled={saving}>
                {saving ? "Saving…" : editing ? "Update event" : "Create event"}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Add seats */}
      <Dialog open={seatsEvent !== null} onOpenChange={(open: boolean) => { if (!open && !addingSeats) setSeatsEvent(null); }}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Add seats</DialogTitle>
            <DialogDescription>
              {seatsEvent?.name} · current capacity {seatsEvent?.total_seats}
            </DialogDescription>
          </DialogHeader>

          <form onSubmit={handleAddSeats} className="space-y-5">
            {seatsError && (
              <p role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive">
                {seatsError}
              </p>
            )}
            <div className="space-y-2">
              <Label htmlFor="additional-seats">Additional seats</Label>
              <Input id="additional-seats" type="number" min="1" step="1" required
                value={seatsToAdd} onChange={(e) => setSeatsToAdd(e.target.value)} placeholder="20" />
            </div>
            <DialogFooter className="gap-2">
              <Button type="button" variant="outline" onClick={() => setSeatsEvent(null)} disabled={addingSeats}>Cancel</Button>
              <Button type="submit" disabled={addingSeats}>{addingSeats ? "Adding…" : "Add seats"}</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Delete */}
      <AlertDialog open={deleteEvent !== null} onOpenChange={(open: boolean) => { if (!open && !deleting) setDeleteEvent(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete this event?</AlertDialogTitle>
            <AlertDialogDescription>
              “{deleteEvent?.name}” will be removed. The server will refuse this if the event has bookings.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting} variant={undefined} size={undefined}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={deleting}
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={(e) => { e.preventDefault(); void confirmDelete(); } } variant={undefined} size={undefined}            >
              {deleting ? "Deleting…" : "Delete event"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </section>
  );
}

function SummaryCard({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  label: string;
  value: number;
}) {
  return (
    <Card>
      <CardContent className="flex items-center justify-between p-6">
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="mt-1 text-3xl font-bold text-foreground">{value}</p>
        </div>
        <Icon className="size-8 text-muted-foreground" aria-hidden={true} />
      </CardContent>
    </Card>
  );
}