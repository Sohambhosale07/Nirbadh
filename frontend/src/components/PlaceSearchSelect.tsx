import { useMemo, useState } from "react";
import { Search, X } from "lucide-react";
import type { PlaceInfo } from "../types/contractC";

interface Props {
  id: string;
  label: string;
  places: PlaceInfo[];
  value: string;
  onChange: (placeId: string) => void;
}

const KIND_ORDER: Record<PlaceInfo["kind"], number> = {
  origin: 0,
  facility: 1,
  stop: 2,
};

const KIND_HEADING: Record<PlaceInfo["kind"], string> = {
  origin: "Zones",
  facility: "Facilities",
  stop: "Bus stops",
};

export function PlaceSearchSelect({ id, label, places, value, onChange }: Props) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  const selected = useMemo(
    () => places.find((p) => p.place_id === value) ?? null,
    [places, value],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = q
      ? places.filter(
          (p) =>
            p.display_name.toLowerCase().includes(q) ||
            p.subtitle.toLowerCase().includes(q) ||
            p.place_id.toLowerCase().includes(q),
        )
      : places;
    return [...list].sort(
      (a, b) =>
        KIND_ORDER[a.kind] - KIND_ORDER[b.kind] ||
        a.display_name.localeCompare(b.display_name),
    );
  }, [places, query]);

  return (
    <div className="place-picker">
      <label className="place-picker-label" htmlFor={`${id}-trigger`}>
        {label}
      </label>
      <button
        id={`${id}-trigger`}
        type="button"
        className="place-picker-trigger"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="place-picker-value">
          <strong>{selected ? selected.display_name : "Select a place"}</strong>
          {selected && <small>{selected.subtitle}</small>}
        </span>
      </button>

      {open && (
        <div className="place-picker-dropdown" role="region" aria-label={`${label} place search`}>
          <div className="place-picker-search">
            <Search size={14} aria-hidden="true" />
            <input
              id={`${id}-search`}
              type="search"
              placeholder="Search zone, stop, or facility…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              autoFocus
            />
            {query && (
              <button
                type="button"
                className="place-picker-clear"
                aria-label="Clear search"
                onClick={() => setQuery("")}
              >
                <X size={13} />
              </button>
            )}
          </div>
          <div className="place-picker-list" role="listbox" aria-label={label}>
            {filtered.length === 0 ? (
              <p className="place-picker-empty">No matching places.</p>
            ) : (
              filtered.map((p, idx) => {
                const prevKind = idx > 0 ? filtered[idx - 1].kind : null;
                return (
                  <div key={p.place_id}>
                    {p.kind !== prevKind && (
                      <div className="place-picker-group">{KIND_HEADING[p.kind]}</div>
                    )}
                    <button
                      type="button"
                      role="option"
                      aria-selected={p.place_id === value}
                      className={
                        "place-picker-item" + (p.place_id === value ? " selected" : "")
                      }
                      onClick={() => {
                        onChange(p.place_id);
                        setOpen(false);
                        setQuery("");
                      }}
                    >
                      <span>{p.display_name}</span>
                      <small>{p.subtitle}</small>
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
