// Loading, empty and error states for the contract table area.

export function TableSkeleton({ rows = 8 }: { rows?: number }) {
  return (
    <div className="skeleton" aria-hidden="true">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="skeleton__row">
          <span className="skeleton__bar skeleton__bar--short" />
          <span className="skeleton__bar" />
          <span className="skeleton__bar skeleton__bar--mid" />
          <span className="skeleton__bar skeleton__bar--short" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ message, onClear }: { message: string; onClear: (() => void) | null }) {
  return (
    <div className="state">
      <p className="state__title">{message}</p>
      {onClear && (
        <button type="button" className="btn" onClick={onClear}>
          Show all contracts
        </button>
      )}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="state state--error" role="alert">
      <p className="state__title">Contracts couldn&rsquo;t be loaded.</p>
      <p className="state__body">{message}</p>
      <button type="button" className="btn" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}
