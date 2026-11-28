import { ChevronLeftIcon, ChevronRightIcon } from "./icons";

interface Props {
  page: number;
  pageSize: number;
  total: number;
  onPage: (page: number) => void;
}

export function Pager({ page, pageSize, total, onPage }: Props) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  const first = (page - 1) * pageSize + 1;
  const last = Math.min(page * pageSize, total);
  return (
    <nav className="pager" aria-label="Pages">
      <span className="pager__range">
        {first}&ndash;{last} of {total}
      </span>
      <button type="button" className="btn btn--quiet" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        <ChevronLeftIcon /> Previous
      </button>
      <span className="pager__page">
        Page {page} of {pages}
      </span>
      <button type="button" className="btn btn--quiet" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next <ChevronRightIcon />
      </button>
    </nav>
  );
}
