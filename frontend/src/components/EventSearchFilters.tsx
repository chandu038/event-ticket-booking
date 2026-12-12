
import { useState, type FormEvent } from "react";

export type EventFilters = {
  name: string;
  venue: string;
  category: string;
  date_from: string;
  date_to: string;
  min_price: string;
  max_price: string;
};

type Props = {
  onSearch: (filters: EventFilters) => void;
  onReset: () => void;
};

const initialFilters: EventFilters = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  min_price: "",
  max_price: "",
};

export default function EventSearchFilters({
  onSearch,
  onReset,
}: Props) {
  const [filters, setFilters] = useState<EventFilters>(initialFilters);

  function updateField(field: keyof EventFilters, value: string) {
    setFilters((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSearch(filters);
  }

  function handleReset() {
    setFilters(initialFilters);
    onReset();
  }

  const inputClass =
    "w-full rounded-lg border border-gray-300 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100";

  return (
    <form
      onSubmit={handleSubmit}
      className="mb-8 rounded-2xl border border-gray-200 bg-white p-6 shadow-sm"
    >
      <h2 className="mb-5 text-lg font-semibold text-gray-900">
        Find your next event
      </h2>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div>
          <label htmlFor="event-name" className="mb-2 block text-sm font-medium">
            Event name
          </label>
          <input
            id="event-name"
            className={inputClass}
            placeholder="Search events"
            value={filters.name}
            onChange={(e) => updateField("name", e.target.value)}
          />
        </div>

        <div>
          <label htmlFor="event-venue" className="mb-2 block text-sm font-medium">
            Venue
          </label>
          <input
            id="event-venue"
            className={inputClass}
            placeholder="Search venue"
            value={filters.venue}
            onChange={(e) => updateField("venue", e.target.value)}
          />
        </div>

        <div>
          <label htmlFor="event-category" className="mb-2 block text-sm font-medium">
            Category
          </label>
          <select
            id="event-category"
            className={inputClass}
            value={filters.category}
            onChange={(e) => updateField("category", e.target.value)}
          >
            <option value="">All categories</option>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>
        </div>

        <div>
          <label htmlFor="date-from" className="mb-2 block text-sm font-medium">
            From date
          </label>
          <input
            id="date-from"
            type="date"
            className={inputClass}
            value={filters.date_from}
            onChange={(e) => updateField("date_from", e.target.value)}
          />
        </div>

        <div>
          <label htmlFor="date-to" className="mb-2 block text-sm font-medium">
            To date
          </label>
          <input
            id="date-to"
            type="date"
            className={inputClass}
            value={filters.date_to}
            onChange={(e) => updateField("date_to", e.target.value)}
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="min-price" className="mb-2 block text-sm font-medium">
              Min price
            </label>
            <input
              id="min-price"
              type="number"
              min="0"
              step="0.01"
              className={inputClass}
              placeholder="₹ Min"
              value={filters.min_price}
              onChange={(e) => updateField("min_price", e.target.value)}
            />
          </div>

          <div>
            <label htmlFor="max-price" className="mb-2 block text-sm font-medium">
              Max price
            </label>
            <input
              id="max-price"
              type="number"
              min="0"
              step="0.01"
              className={inputClass}
              placeholder="₹ Max"
              value={filters.max_price}
              onChange={(e) => updateField("max_price", e.target.value)}
            />
          </div>
        </div>
      </div>

      <div className="mt-6 flex justify-end gap-3">
        <button
          type="button"
          onClick={handleReset}
          className="rounded-lg border border-gray-300 px-5 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
        >
          Reset
        </button>

        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Search Events
        </button>
      </div>
    </form>
  );
}
