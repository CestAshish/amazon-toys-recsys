import { useApi } from "../hooks.js";
import Shelf from "./Shelf.jsx";
import { ProductImage, price } from "./ProductCard.jsx";

export default function ItemPage({ id, nonce }) {
  const item = useApi(`/items/${id}`);
  const sim = useApi(`/items/${id}/similar`, { k: 10 }, nonce);
  const it = item.data;
  return (
    <>
      <a className="back" href="#/">← Back to the shop</a>
      {item.error ? (
        <div className="empty">This product is not in the catalogue.</div>
      ) : (
        <section className={`product ${it ? "" : "skeleton"}`}>
          <div className="product-well">{it && <ProductImage item={it} size="hero" />}</div>
          <div className="product-info">
            {it ? (
              <>
                <p className="eyebrow">{it.category || "Toys & Games"}</p>
                <h1>{it.title}</h1>
                {it.store && <p className="muted">by <b>{it.store}</b></p>}
                <p className="big-price">{price(it.price) || "Price not listed"}</p>
                <div className="note">
                  <b>Why these suggestions?</b> Every product has a vector learned by the two-tower model from
                  who reviewed what. The row below shows the products whose vectors point in the closest direction.
                </div>
              </>
            ) : (<><div className="bar w40" /><div className="bar" /><div className="bar w70" /></>)}
          </div>
        </section>
      )}
      <Shelf title="Similar items" subtitle="Nearest neighbours by cosine similarity of the learned embeddings."
        state={sim} />
    </>
  );
}
