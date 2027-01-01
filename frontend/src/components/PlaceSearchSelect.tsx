import { Fragment, useEffect, useMemo, useRef, useState } from "react";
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
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) {
        setOpen(false);
        setQuery("");
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
        setQuery("");
        triggerRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const selected = useMemo(
    () => places.find((p) => p.place_id === value) ?? null,
    [places, value],
  );

  const sortedPlaces = useMemo(
    () =>
      [...places].sort(
        (a, b) =>
          KIND_ORDER[a.kind] - KIND_ORDER[b.kind] ||
          a.display_name.localeCompare(b.display_name),
      ),
    [places],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sortedPlaces;
    return sortedPlaces.filter(
      (p) =>
        p.display_name.toLowerCase().includes(q) ||
        p.subtitle.toLowerCase().includes(q) ||
        p.place_id.toLowerCase().includes(q),
    );
  }, [sortedPlaces, query]);

  const moveFocus = (delta: number) => {
    const buttons = Array.from(listRef.current?.querySelectorAll<HTMLButtonElement>('[role="option"]') ?? []);
    if (!buttons.length) return;
    const idx = buttons.indexOf(document.activeElement as HTMLButtonElement);
    const next = idx < 0 ? (delta > 0 ? 0 : buttons.length - 1) : (idx + delta + buttons.length) % buttons.length;
    buttons[next]?.focus();
  };

  return (
    <div
      className="place-picker"
      ref={rootRef}
      onBlur={e => {
        if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) {
          setOpen(false);
          setQuery("");
        }
      }}
      onKeyDown={(e) => {
        if (!open) return;
        if (e.key === "Enter" && e.target === searchRef.current && filtered.length) {
          e.preventDefault();
          onChange(filtered[0].place_id);
          setOpen(false);
          setQuery("");
          triggerRef.current?.focus();
        } else if (e.key === "ArrowDown") {
          e.preventDefault();
          moveFocus(1);
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          moveFocus(-1);
        }
      }}
    >
      <label className="place-picker-label" htmlFor={`${id}-trigger`}>
        {label}
      </label>
      <button
        ref={triggerRef}
        id={`${id}-trigger`}
        type="button"
        className="place-picker-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? `${id}-listbox` : undefined}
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
              ref={searchRef}
              id={`${id}-search`}
              type="search"
              aria-label={`Search ${label} places`}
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
                onClick={() => { setQuery(""); searchRef.current?.focus(); }}
              >
                <X size={13} />
              </button>
            )}
          </div>
          <span className="visually-hidden" role="status">{filtered.length} matches. Use arrow keys to select a place.</span>
          <div ref={listRef} id={`${id}-listbox`} className="place-picker-list" role="listbox" aria-label={label}>
            {filtered.length === 0 ? (
              <div role="option" aria-selected="false" aria-disabled="true" className="place-picker-empty">No matching places.</div>
            ) : (
              filtered.map((p, idx) => {
                const prevKind = idx > 0 ? filtered[idx - 1].kind : null;
                return (
                  <Fragment key={p.place_id}>
                    {p.kind !== prevKind && (
                      <div className="place-picker-group" role="presentation">{KIND_HEADING[p.kind]}</div>
                    )}
                    <button
                      type="button"
                      role="option"
                      tabIndex={-1}
                      aria-selected={p.place_id === value}
                      className={
                        "place-picker-item" + (p.place_id === value ? " selected" : "")
                      }
                      onClick={() => {
                        onChange(p.place_id);
                        setOpen(false);
                        setQuery("");
                        triggerRef.current?.focus();
                      }}
                    >
                      <span>{p.display_name}</span>
                      <small>{p.subtitle}</small>
                    </button>
                  </Fragment>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
