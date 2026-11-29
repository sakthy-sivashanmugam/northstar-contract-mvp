import { useId } from "react";

import { ChevronLeftIcon, ChevronRightIcon } from "./icons";

interface Props {
  page: number;
  pageSize: number;
  pageSizeOptions: readonly number[];
  total: number;
  /** True while the requested page is being fetched. */
  busy: boolean;
  onPage: (page: number) => void;
  onPageSize: (pageSize: number) => void;
}

type PageItem = number | "gap-start" | "gap-end";

/** First, last, current and its neighbours; gaps collapse to an ellipsis. */
function pageItems(page: number, pages: number): PageItem[] {
  if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1);
  const start = Math.max(2, Math.min(page - 1, pages - 4));
  const end = Math.min(pages - 1, Math.max(page + 1, 5));
  const items: PageItem[] = [1];
  if (start > 2) items.push("gap-start");
  for (let n = start; n <= end; n += 1) items.push(n);
  if (end < pages - 1) items.push("gap-end");
  items.push(pages);
  return items;
}

export function Pager({ page, pageSize, pageSizeOptions, total, busy, onPage, onPageSize }: Props) {
  const sizeId = useId();
  if (total === 0) return null;
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const current = Math.min(page, pages);
  const first = (current - 1) * pageSize + 1;
  const last = Math.min(current * pageSize, total);

  return (
    <nav className="pager" aria-label="Pages" aria-busy={busy}>
      <label className="pager__size" htmlFor={sizeId}>
        Rows per page
        <select id={sizeId} value={pageSize} onChange={(e) => onPageSize(Number(e.target.value))}>
          {pageSizeOptions.map((size) => (
            <option key={size} value={size}>{size}</option>
          ))}
        </select>
      </label>
      <span className="pager__range" aria-live="polite">
        {first}&ndash;{last} of {total}
      </span>
      <button
        type="button"
        className="btn btn--quiet"
        disabled={current <= 1}
        onClick={() => onPage(current - 1)}
      >
        <ChevronLeftIcon /> Previous
      </button>
      <ol className="pager__pages">
        {pageItems(current, pages).map((item) =>
          typeof item === "number" ? (
            <li key={item}>
              <button
                type="button"
                className="pager__num"
                aria-current={item === current ? "page" : undefined}
                aria-label={`Page ${item}`}
                onClick={() => item !== current && onPage(item)}
              >
                {item}
              </button>
            </li>
          ) : (
            <li key={item} className="pager__gap" aria-hidden="true">&hellip;</li>
          ),
        )}
      </ol>
      <button
        type="button"
        className="btn btn--quiet"
        disabled={current >= pages}
        onClick={() => onPage(current + 1)}
      >
        Next <ChevronRightIcon />
      </button>
    </nav>
  );
}
