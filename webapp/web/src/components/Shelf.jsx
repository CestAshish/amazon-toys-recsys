import { useState } from "react";
import ProductCard, { CardSkeleton } from "./ProductCard.jsx";
import Pipeline from "./Pipeline.jsx";

export default function Shelf({ title, subtitle, state, count = 10, ranked = false }) {
  const [open, setOpen] = useState(false);
  const { data, error, loading } = state;
  const items = data?.items || [];
  return (
    <section className="shelf">
      <header className="shelf-head">
        <div>
          <h2>{title}</h2>
          {subtitle && <div className="muted sub">{subtitle}</div>}
        </div>
        {data && (
          <div className="shelf-meta">
            <span className="badge">{data.model}</span>
            <button className="chip-btn" onClick={() => setOpen(true)} title="How this row was made">
              <span className="pulse" />{data.timings_ms?.total?.toFixed(0)} ms · how it works
            </button>
          </div>
        )}
      </header>
      {error ? (
        <div className="empty">Could not reach the API. Is <code>docker compose up</code> running?</div>
      ) : (
        <div className={`grid ${loading ? "is-loading" : ""}`}>
          {loading && !data
            ? Array.from({ length: count }, (_, i) => <CardSkeleton key={i} />)
            : items.map((it, i) => <ProductCard key={it.item_idx} item={it} rank={ranked ? i + 1 : null} />)}
        </div>
      )}
      {!loading && !error && items.length === 0 && <div className="empty">Nothing to show here yet.</div>}
      {open && <Pipeline data={data} title={title} onClose={() => setOpen(false)} />}
    </section>
  );
}
