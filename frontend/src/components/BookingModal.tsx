import { useState, type FormEvent } from "react";
import { Minus, Plus, Ticket } from "lucide-react";

import { apiRequest } from "../lib/api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";

type Props = {
  event: {
    id: number;
    name: string;
    ticket_price: string | number;
    available_seats: number;
  };
  onClose: () => void;
  onSuccess: () => void;
};

const formatINR = (value: number) =>
  value.toLocaleString("en-IN", { maximumFractionDigits: 2 });

export default function BookingModal({ event, onClose, onSuccess }: Props) {
  const [tickets, setTickets] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const price = Number(event.ticket_price);
  const maxTickets = Math.max(event.available_seats, 0);
  const total = price * tickets;

  const isValid =
    Number.isInteger(tickets) && tickets >= 1 && tickets <= maxTickets;

  function changeTickets(next: number) {
    setError("");
    setTickets(next);
  }

  function handleInputChange(raw: string) {
    setError("");
    if (raw === "") {
      setTickets(0);
      return;
    }
    const parsed = Number(raw);
    if (Number.isNaN(parsed)) return;
    setTickets(Math.trunc(parsed));
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (loading) return;

    if (!isValid) {
      setError(
        maxTickets === 0
          ? "This event is sold out."
          : `Choose between 1 and ${maxTickets} tickets.`
      );
      return;
    }

    setLoading(true);
    setError("");

    try {
      await apiRequest(`/api/events/${event.id}/book`, {
        method: "POST",
        body: JSON.stringify({ tickets }),
      });
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Booking failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Dialog open onOpenChange={(open) => { if (!open && !loading) onClose(); }}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Ticket className="size-5 text-primary" aria-hidden="true" />
            Book tickets
          </DialogTitle>
          <DialogDescription>{event.name}</DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-5">
          {error && (
            <p role="alert" className="rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive">
              {error}
            </p>
          )}

          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>Seats available</span>
            <span className="font-medium text-foreground">{maxTickets}</span>
          </div>

          <div className="space-y-2">
            <Label htmlFor="ticket-quantity">Number of tickets</Label>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="icon"
                aria-label="Decrease tickets"
                disabled={loading || tickets <= 1}
                onClick={() => changeTickets(tickets - 1)}
              >
                <Minus className="size-4" aria-hidden="true" />
              </Button>

              <Input
                id="ticket-quantity"
                type="number"
                inputMode="numeric"
                min={1}
                max={maxTickets}
                step={1}
                value={tickets === 0 ? "" : tickets}
                onChange={(e) => handleInputChange(e.target.value)}
                className="text-center tabular-nums"
                disabled={loading}
              />

              <Button
                type="button"
                variant="outline"
                size="icon"
                aria-label="Increase tickets"
                disabled={loading || tickets >= maxTickets}
                onClick={() => changeTickets(tickets + 1)}
              >
                <Plus className="size-4" aria-hidden="true" />
              </Button>
            </div>
          </div>

          <div className="space-y-3 rounded-xl border bg-muted/40 p-4 text-sm">
            <div className="flex justify-between text-muted-foreground">
              <span>Price per ticket</span>
              <span>₹{formatINR(price)}</span>
            </div>
            <div className="flex justify-between text-muted-foreground">
              <span>Quantity</span>
              <span>× {tickets || 0}</span>
            </div>
            <div className="flex justify-between border-t pt-3 text-base font-semibold text-foreground">
              <span>Total</span>
              <span>₹{formatINR(isValid ? total : 0)}</span>
            </div>
          </div>

          <DialogFooter className="gap-2 sm:gap-2">
            <Button type="button" variant="outline" onClick={onClose} disabled={loading}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading || !isValid}>
              {loading ? "Booking…" : "Confirm booking"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}