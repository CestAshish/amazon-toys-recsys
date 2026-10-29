export function ProductImage({ item, size = "card" }) {
  if (item?.image_url) {
    return <img className={`img img-${size}`} src={item.image_url} alt="" loading="lazy" />;
  }
  return (
    <div className={`img img-${size} img-empty`} aria-hidden="true">
      <span>{(item?.category || "Toy").slice(0, 1)}</span>
    </div>
  );
}

export function price(p) {
  return p == null || Number.isNaN(Number(p)) ? null : `$${Number(p).toFixed(2)}`;
}

export default function ProductCard({ item, rank }) {
  const p = price(item.price);
  return (
    <a className="card" href={`#/item/${item.item_idx}`}>
      <div className="card-well">
        {rank != null && <span className="rank">{rank}</span>}
        <ProductImage item={item} />
      </div>
      <div className="card-body">
        {item.store && <div className="store">{item.store}</div>}
        <div className="title">{item.title}</div>
        <div className="card-foot">
          {p ? <span className="price">{p}</span> : <span className="price muted">Price n/a</span>}
          {item.category && <span className="cat">{item.category}</span>}
        </div>
      </div>
    </a>
  );
}

export function CardSkeleton() {
  return (
    <div className="card skeleton" aria-hidden="true">
      <div className="card-well" />
      <div className="card-body">
        <div className="bar w40" /><div className="bar" /><div className="bar w70" />
      </div>
    </div>
  );
}
