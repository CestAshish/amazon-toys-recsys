import { useEffect } from "react";

const STAGES = {
  db: ["PostgreSQL", "Read the history and the product details"],
  user_tower: ["User tower", "Encode the liked items into one 128-d vector"],
  faiss: ["FAISS", "Inner-product search over 91,447 product vectors, keep 100"],
  features: ["Ranking features", "20 user, item, cross and time features per candidate"],
  ranker: ["LightGBM", "LambdaRank model scores and re-orders the 100 candidates"],
  search: ["Neighbour lookup", "Precomputed cosine neighbours of the product embedding"],
  sampling: ["Sampling", "Draw the shown items from the top 30 (softmax, T = 0.5)"],
};

export const MODEL_INFO = {
  "Two-tower + LightGBM": "Two-tower retrieval → FAISS top 100 → LightGBM re-rank",
  "Two-tower": "Two-tower retrieval → FAISS (ranker not loaded)",
  "Popular right now": "Most liked products of the last 14 days",
  "Because you liked": "Cosine neighbours of one product you liked",
  "Embedding similarity": "Cosine similarity of learned item embeddings",
};

export default function Pipeline({ data, title, onClose }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const t = data?.timings_ms || {};
  const total = t.total || 1;
  const steps = Object.keys(STAGES).filter((k) => k in t);
  return (
    <div className="scrim" onClick={onClose}>
      <aside className="drawer" role="dialog" aria-label="How this row was made" onClick={(e) => e.stopPropagation()}>
        <button className="icon-btn close" onClick={onClose} aria-label="Close">×</button>
        <p className="eyebrow">How this row was made</p>
        <h2>{title}</h2>
        <p className="drawer-model"><span className="badge">{data?.model}</span></p>
        <p className="muted">{MODEL_INFO[data?.model] || ""}</p>
        <div className="total">
          <span>{total.toFixed(1)}</span> ms on the server for this request
        </div>
        <ol className="stages">
          {steps.map((k) => (
            <li key={k}>
              <div className="stage-head">
                <b>{STAGES[k][0]}</b>
                <span>{t[k].toFixed(1)} ms</span>
              </div>
              <div className="track"><i style={{ width: `${Math.max(2, (t[k] / total) * 100)}%` }} /></div>
              <p>{STAGES[k][1]}</p>
            </li>
          ))}
        </ol>
        <p className="muted small">Timings come from the API response. Click shuffle to sample a new set from the same candidates.</p>
      </aside>
    </div>
  );
}
