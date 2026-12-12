import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  CalendarDays,
  CheckCircle2,
  Clock3,
  MapPin,
  Radio,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Ticket,
} from "lucide-react";

import { apiRequest } from "../lib/api";
import BookingModal from "../components/BookingModal";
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
  DialogTrigger,
} from "../components/ui/dialog";

type EventStatus = "upcoming" | "live" | "closed" | "started";
type TabStatus = "upcoming" | "live" | "closed";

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

type Filters = {
  name: string;
  venue: string;
  category: string;
  date_from: string;
  date_to: string;
  min_price: string;
  max_price: string;
};

// TODO: confirm these match the backend's accepted categories.
const CATEGORIES = ["concert", "conference", "sports", "theatre"] as const;

const EMPTY_FILTERS: Filters = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  min_price: "",
  max_price: "",
};

const IST = "Asia/Kolkata";

const TABS: { value: TabStatus; label: string; icon: typeof CalendarDays }[] = [
  { value: "upcoming", label: "Upcoming", icon: CalendarDays },
  { value: "live", label: "Live", icon: Radio },
  { value: "closed", label: "Closed", icon: CheckCircle2 },
];

// Sentence case: first letter capital, rest lowercase.
const sentence = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).toLowerCase();

function formatDate(value: string) {
  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: IST,
  });
}

function formatTime(value: string) {
  return new Date(value).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: IST,
  });
}

function formatPrice(value: string | number) {
  return Number(value).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

// Derives status from the actual times on every render.
function getDisplayStatus(event: EventItem, now: number): EventStatus {
  const start = new Date(event.date_time).getTime();
  if (now < start) return "upcoming";
  if (!event.end_time) return "started";
  const end = new Date(event.end_time).getTime();
  return now < end ? "live" : "closed";
}

// Re-renders every minute so statuses stay current.
function useNow(intervalMs = 60_000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), intervalMs);
    return () => window.clearInterval(id);
  }, [intervalMs]);
  return now;
}

function buildQuery(values: Filters) {
  const params = new URLSearchParams();
  if (values.name.trim()) params.set("name", values.name.trim());
  if (values.venue.trim()) params.set("venue", values.venue.trim());
  if (values.category) params.set("category", values.category);
  if (values.date_from) params.set("date_from", `${values.date_from}T00:00:00+05:30`);
  if (values.date_to) params.set("date_to", `${values.date_to}T23:59:59.999+05:30`);
  if (values.min_price !== "") params.set("min_price", values.min_price);
  if (values.max_price !== "") params.set("max_price", values.max_price);
  return params.toString();
}

function errorMessage(err: unknown, fallback: string) {
  return err instanceof Error ? err.message : fallback;
}

export default function EventsPage() {
  const navigate = useNavigate();
  const now = useNow();
  const isLoggedIn = !!sessionStorage.getItem("access_token");

  const [tab, setTab] = useState<TabStatus>("upcoming");
  const [events, setEvents] = useState<EventItem[]>([]);
  const [draft, setDraft] = useState<Filters>(EMPTY_FILTERS);
  const [activeQuery, setActiveQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [filterError, setFilterError] = useState("");
  const [selectedEvent, setSelectedEvent] = useState<EventItem | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const fetchForTab = useCallback(
    async (target: TabStatus, query: string): Promise<EventItem[]> => {
      if (target === "upcoming") {
        return apiRequest<EventItem[]>(
          query ? `/api/events/search?${query}` : "/api/events"
        );
      }
      if (target === "live") {
        return apiRequest<EventItem[]>("/api/events/by-status?status=live");
      }
      // Closed tab includes older events without an end time, shown as "Started".
      const [closed, started] = await Promise.all([
        apiRequest<EventItem[]>("/api/events/by-status?status=closed"),
        apiRequest<EventItem[]>("/api/events/by-status?status=started"),
      ]);
      return [...closed, ...started].sort(
        (a, b) => new Date(b.date_time).getTime() - new Date(a.date_time).getTime()
      );
    },
    []
  );

  useEffect(() => {
    if (!isLoggedIn) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError("");
    fetchForTab(tab, tab === "upcoming" ? activeQuery : "")
      .then((data) => active && setEvents(data))
      .catch((err) => {
        if (!active) return;
        setEvents([]);
        setError(errorMessage(err, "Unable to load events."));
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [tab, activeQuery, refreshKey, fetchForTab, isLoggedIn]);

  // Refresh lists when the user returns to the tab.
  useEffect(() => {
    const refresh = () => setRefreshKey((k) => k + 1);
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, []);

  const activeFilterCount = Object.values(draft).filter((v) => v !== "").length;

  function updateDraft<K extends keyof Filters>(key: K, value: Filters[K]) {
    setDraft((prev) => ({ ...prev, [key]: value }));
    setFilterError("");
  }

  function changeTab(next: TabStatus) {
    setTab(next);
    setSuccess("");
    setError("");
  }

  function handleApply() {
    if (draft.date_from && draft.date_to && draft.date_from > draft.date_to) {
      setFilterError("From date cannot be after To date.");
      return;
    }
    if (
      draft.min_price !== "" &&
      draft.max_price !== "" &&
      Number(draft.min_price) > Number(draft.max_price)
    ) {
      setFilterError("Minimum price cannot exceed maximum price.");
      return;
    }
    setActiveQuery(buildQuery(draft));
    setFiltersOpen(false);
    setSuccess("");
  }

  function handleReset() {
    setDraft(EMPTY_FILTERS);
    setActiveQuery("");
    setFilterError("");
    setFiltersOpen(false);
  }

  function handleBook(event: EventItem) {
    if (getDisplayStatus(event, now) !== "upcoming" || event.available_seats <= 0) return;
    if (!sessionStorage.getItem("access_token")) {
      navigate("/login", { state: { from: "/events" } });
      return;
    }
    setError("");
    setSuccess("");
    setSelectedEvent(event);
  }

  function handleBookingSuccess() {
    setSelectedEvent(null);
    setSuccess("Booking confirmed. Your tickets are in My bookings.");
    setRefreshKey((k) => k + 1);
  }

  if (!isLoggedIn) {
    return (
      <section className="mx-auto max-w-lg space-y-6 py-12 text-center">
        <div className="mx-auto flex size-14 items-center justify-center rounded-full bg-primary/10 text-primary">
          <Ticket className="size-6" aria-hidden="true" />
        </div>
        <div className="space-y-2">
          <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            Log in to view events
          </h1>
          <p className="text-sm text-muted-foreground sm:text-base">
            Sign in to see upcoming events and book your tickets.
          </p>
        </div>
        <div className="flex flex-col justify-center gap-3 sm:flex-row">
          <Button asChild>
            <Link to="/login" state={{ from: "/events" }}>Sign in</Link>
          </Button>
          <Button asChild variant="outline">
            <Link to="/register">Create an account</Link>
          </Button>
        </div>
      </section>
    );
  }

  return (
    <section className="space-y-7">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <Badge variant="secondary" className="mb-3">
            <Ticket className="mr-1 size-3" aria-hidden="true" />
            EventHub
          </Badge>
          <h1 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Discover events
          </h1>
          <p className="mt-2 text-sm text-muted-foreground sm:text-base">
            Explore upcoming, live and completed events.
          </p>
        </div>
        <Button asChild variant="outline">
          <Link to="/my-bookings">
            <Ticket className="mr-2 size-4" aria-hidden="true" />
            My bookings
          </Link>
        </Button>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-4 border-b pb-4">
        <div
          role="tablist"
          aria-label="Event status"
          className="flex w-full gap-1 overflow-x-auto rounded-xl bg-muted p-1 sm:w-auto"
        >
          {TABS.map((item) => {
            const Icon = item.icon;
            const selected = tab === item.value;
            return (
              <button
                key={item.value}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => changeTab(item.value)}
                className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition sm:flex-none ${
                  selected
                    ? "bg-background text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Icon className="size-4" aria-hidden="true" />
                {item.label}
              </button>
            );
          })}
        </div>

        {tab === "upcoming" && (
          <div className="flex items-center gap-2">
            {activeQuery && (
              <Button variant="ghost" size="sm" onClick={handleReset} disabled={busy}>
                <RotateCcw className="mr-2 size-4" aria-hidden="true" />
                Reset
              </Button>
            )}

            <Dialog open={filtersOpen} onOpenChange={setFiltersOpen}>
              <DialogTrigger asChild>
                <Button variant="outline" size="sm">
                  <SlidersHorizontal className="mr-2 size-4" aria-hidden="true" />
                  Filters
                  {activeFilterCount > 0 && (
                    <Badge variant="secondary" className="ml-2">
                      {activeFilterCount}
                    </Badge>
                  )}
                </Button>
              </DialogTrigger>

              <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
                <DialogHeader>
                  <DialogTitle>Filter events</DialogTitle>
                  <DialogDescription>
                    Find upcoming events by name, venue, category, date or price.
                  </DialogDescription>
                </DialogHeader>

                {filterError && (
                  <p role="alert" className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                    {filterError}
                  </p>
                )}

                <div className="grid gap-5 py-2">
                  <div className="space-y-2">
                    <Label htmlFor="filter-name">Event name</Label>
                    <Input
                      id="filter-name"
                      placeholder="Search by event name"
                      value={draft.name}
                      onChange={(e) => updateDraft("name", e.target.value)}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="filter-venue">Venue</Label>
                    <Input
                      id="filter-venue"
                      placeholder="Search by venue"
                      value={draft.venue}
                      onChange={(e) => updateDraft("venue", e.target.value)}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="filter-category">Category</Label>
                    <select
                      id="filter-category"
                      value={draft.category}
                      onChange={(e) => updateDraft("category", e.target.value)}
                      className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm text-foreground shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    >
                      <option value="">All categories</option>
                      {CATEGORIES.map((c) => (
                        <option key={c} value={c}>
                          {sentence(c)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label htmlFor="filter-from">From date</Label>
                      <Input
                        id="filter-from"
                        type="date"
                        value={draft.date_from}
                        onChange={(e) => updateDraft("date_from", e.target.value)}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="filter-to">To date</Label>
                      <Input
                        id="filter-to"
                        type="date"
                        value={draft.date_to}
                        onChange={(e) => updateDraft("date_to", e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label htmlFor="filter-min">Min price (₹)</Label>
                      <Input
                        id="filter-min"
                        type="number"
                        min="0"
                        step="0.01"
                        inputMode="decimal"
                        placeholder="0"
                        value={draft.min_price}
                        onChange={(e) => updateDraft("min_price", e.target.value)}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="filter-max">Max price (₹)</Label>
                      <Input
                        id="filter-max"
                        type="number"
                        min="0"
                        step="0.01"
                        inputMode="decimal"
                        placeholder="No limit"
                        value={draft.max_price}
                        onChange={(e) => updateDraft("max_price", e.target.value)}
                      />
                    </div>
                  </div>
                </div>

                <DialogFooter className="gap-2">
                  <Button variant="outline" onClick={handleReset}>
                    Reset
                  </Button>
                  <Button onClick={handleApply}>
                    <Search className="mr-2 size-4" aria-hidden="true" />
                    Apply filters
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-4 text-sm text-destructive">
          {error}
        </div>
      )}

      {success && (
        <div role="status" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-success/30 bg-success/10 p-4 text-sm text-foreground">
          <span>{success}</span>
          <Link to="/my-bookings" className="font-semibold underline underline-offset-4">
            View bookings
          </Link>
        </div>
      )}

      <div>
        <h2 className="text-xl font-semibold text-foreground">{sentence(tab)} events</h2>
        <p className="mt-1 text-sm text-muted-foreground" aria-live="polite">
          {loading
            ? "Loading events…"
            : `${events.length} event${events.length === 1 ? "" : "s"}`}
        </p>
      </div>

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-64 rounded-xl" />
          ))}
        </div>
      ) : events.length === 0 && !error ? (
        <Card>
          <CardContent className="flex flex-col items-center py-14 text-center">
            <CalendarDays className="mb-4 size-10 text-muted-foreground" aria-hidden="true" />
            <h3 className="text-lg font-semibold text-foreground">No {tab} events found</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              {tab === "upcoming"
                ? activeQuery
                  ? "No events match these filters. Try changing them."
                  : "There are no upcoming events right now. Check back later."
                : tab === "live"
                  ? "There are no events running right now."
                  : "Completed events will appear here."}
            </p>
            {tab === "upcoming" && activeQuery && (
              <Button variant="outline" onClick={handleReset} className="mt-5">
                Clear filters
              </Button>
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => {
            const status = getDisplayStatus(event, now);
            const soldOut = event.available_seats <= 0;
            const canBook = tab === "upcoming" && status === "upcoming" && !soldOut;

            return (
              <Card key={event.id} className="flex flex-col overflow-hidden py-0 shadow-sm transition-shadow hover:shadow-md">
                <CardContent className="flex flex-1 flex-col p-5 sm:p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge variant="secondary">{sentence(event.category)}</Badge>
                    {status === "upcoming" ? (
                      soldOut ? (
                        <Badge variant="destructive">Sold out</Badge>
                      ) : (
                        <Badge variant="outline" className="border-success/40 text-success">
                          Upcoming
                        </Badge>
                      )
                    ) : status === "live" ? (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-destructive/10 px-2.5 py-0.5 text-xs font-semibold text-destructive">
                        <span className="relative flex size-2">
                          <span className="absolute inline-flex size-full animate-ping rounded-full bg-destructive opacity-75" />
                          <span className="relative inline-flex size-2 rounded-full bg-destructive" />
                        </span>
                        Live
                      </span>
                    ) : status === "closed" ? (
                      <Badge variant="destructive">Event closed</Badge>
                    ) : (
                      <Badge variant="outline">Event started</Badge>
                    )}
                  </div>

                  <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
                    <span className="rounded-md bg-sky-100 px-2 py-0.5 font-medium text-sky-800 dark:bg-sky-900/40 dark:text-sky-200">
                      {event.code}
                    </span>
                    <span className="rounded-md bg-amber-100 px-2 py-0.5 font-medium text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
                      Event ID {event.id}
                    </span>
                  </div>

                  <h3 className="mt-3 line-clamp-2 text-xl font-semibold tracking-tight text-foreground">
                    {event.name}
                  </h3>

                  <ul className="mt-5 space-y-3 text-sm text-muted-foreground">
                    <li className="flex items-start gap-2">
                      <MapPin className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                      <span>{event.venue}</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CalendarDays className="size-4 shrink-0" aria-hidden="true" />
                      {formatDate(event.date_time)}
                    </li>
                    <li className="flex items-center gap-2">
                      <Clock3 className="size-4 shrink-0" aria-hidden="true" />
                      {formatTime(event.date_time)} IST
                    </li>
                    {event.end_time && (
                      <li className="flex items-center gap-2">
                        <Clock3 className="size-4 shrink-0" aria-hidden="true" />
                        Ends {formatDate(event.end_time)}, {formatTime(event.end_time)} IST
                      </li>
                    )}
                    {!event.end_time && status === "started" && (
                      <li className="text-xs">End time unknown</li>
                    )}
                  </ul>

                  <div className="mt-auto pt-6">
                    <div className="flex items-end justify-between gap-3 border-t pt-5">
                      <div>
                        <p className="text-xs text-muted-foreground">Ticket price</p>
                        <p className="mt-1 text-2xl font-bold text-foreground">
                          ₹{formatPrice(event.ticket_price)}
                        </p>
                      </div>
                      <p className="text-right text-xs text-muted-foreground">
                        {event.available_seats} seats
                        <span className="block">available</span>
                      </p>
                    </div>

                    {status === "live" || status === "closed" ? (
                      <Button className="mt-5 w-full" variant="destructive" disabled>
                        <Ticket className="mr-2 size-4" aria-hidden="true" />
                        {status === "live" ? "Event in progress" : "Event closed"}
                      </Button>
                    ) : (
                      <Button className="mt-5 w-full" disabled={!canBook} onClick={() => handleBook(event)}>
                        <Ticket className="mr-2 size-4" aria-hidden="true" />
                        {status === "started"
                          ? "Event started"
                          : soldOut
                            ? "Sold out"
                            : "Book tickets"}
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {selectedEvent && (
        <BookingModal
          key={selectedEvent.id}
          event={selectedEvent}
          onClose={() => setSelectedEvent(null)}
          onSuccess={handleBookingSuccess}
        />
      )}
    </section>
  );
}