import { useCallback, useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";

import type { ExpirySummary } from "../api/types";
import { TABS, type TabId } from "../lib/buckets";

interface Props {
  active: TabId;
  summary: ExpirySummary | null;
  panelId: string;
  onSelect: (tab: TabId) => void;
}

/** File-divider tabs. Counts are whole-portfolio (they ignore search and filters). */
export function BucketTabs({ active, summary, panelId, onSelect }: Props) {
  const listRef = useRef<HTMLDivElement>(null);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const [edges, setEdges] = useState({ start: false, end: false });

  // On narrow screens the strip scrolls; fade whichever side has more tabs.
  const measure = useCallback(() => {
    const el = listRef.current;
    if (!el) return;
    setEdges({
      start: el.scrollLeft > 2,
      end: el.scrollLeft + el.clientWidth < el.scrollWidth - 2,
    });
  }, []);

  useEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure]);

  // Keep the selected tab in view when it changes (keyboard, Back button, shared link).
  useEffect(() => {
    // Horizontal only: never scroll the page itself.
    const list = listRef.current;
    const btn = refs.current[TABS.findIndex((t) => t.id === active)];
    if (list && btn) {
      const left = btn.offsetLeft; // .tabs is position: relative, so this is relative to the strip
      if (left < list.scrollLeft) list.scrollLeft = left - 8;
      else if (left + btn.offsetWidth > list.scrollLeft + list.clientWidth)
        list.scrollLeft = left + btn.offsetWidth - list.clientWidth + 8;
    }
    measure();
    // Tab widths change when the counts arrive, so re-run once the summary loads.
  }, [active, summary, measure]);

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const last = TABS.length - 1;
    const target =
      event.key === "ArrowRight" ? (index === last ? 0 : index + 1)
      : event.key === "ArrowLeft" ? (index === 0 ? last : index - 1)
      : event.key === "Home" ? 0
      : event.key === "End" ? last
      : null;
    if (target === null) return;
    event.preventDefault();
    const tab = TABS[target];
    if (!tab) return;
    refs.current[target]?.focus();
    onSelect(tab.id);
  }

  const fade = `${edges.start ? " tabs--fade-start" : ""}${edges.end ? " tabs--fade-end" : ""}`;

  return (
    <div className="tabs-row">
      <div
        ref={listRef}
        className={`tabs${fade}`}
        role="tablist"
        aria-label="Expiry buckets"
        onScroll={measure}
      >
        {TABS.map((tab, index) => {
          const selected = tab.id === active;
          const count = summary ? tab.count(summary) : null;
          return (
            <button
              key={tab.id}
              ref={(el) => {
                refs.current[index] = el;
              }}
              id={`tab-${tab.id}`}
              type="button"
              role="tab"
              className={`tab tone-${tab.tone}`}
              aria-selected={selected}
              aria-controls={panelId}
              tabIndex={selected ? 0 : -1}
              onClick={() => onSelect(tab.id)}
              onKeyDown={(e) => onKeyDown(e, index)}
            >
              {tab.tone !== "neutral" && <span className="tab__swatch" aria-hidden="true" />}
              <span>
                {tab.label}
                {tab.unit && <span className="tab__unit">{tab.unit}</span>}
              </span>
              <span className="tab__count">
                {count ?? "–"}
                {count !== null && (
                  <span className="visually-hidden">{count === 1 ? " contract" : " contracts"}</span>
                )}
              </span>
            </button>
          );
        })}
      </div>
      <p className="tabs-row__note">Counts cover the whole portfolio</p>
    </div>
  );
}
