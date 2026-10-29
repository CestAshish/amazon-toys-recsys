import { useApi } from "../hooks.js";
import Shelf from "./Shelf.jsx";
import { ProductImage } from "./ProductCard.jsx";

function Stars({ n }) {
  return <span className="stars" aria-label={`${n} out of 5`}>{"★".repeat(n)}<em>{"★".repeat(5 - n)}</em></span>;
}

function LoggedOut({ nonce, onSignIn }) {
  const pop = useApi("/recommendations/popular", { k: 10 }, nonce);
  const collage = (pop.data?.items || []).filter((i) => i.image_url).slice(0, 3);
  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Amazon Toys &amp; Games · 91,447 products</p>
          <h1>Find the toy they&rsquo;ll <span>actually</span> love.</h1>
          <p className="lede">
            Sign in as a real shopper and watch the shop rebuild itself from their reviews:
            a two-tower model finds 100 candidates, LightGBM keeps the best ten, in about 30 ms.
          </p>
          <button className="btn primary lg" onClick={onSignIn}>Try it as a shopper</button>
        </div>
        <div className="hero-art" aria-hidden="true">
          {collage.map((it, i) => (
            <div key={it.item_idx} className={`tile t${i}`}><ProductImage item={it} size="tile" /></div>
          ))}
        </div>
      </section>
      <Shelf title="Popular right now" subtitle="The most liked products of the last two weeks." state={pop} />
    </>
  );
}

function LoggedIn({ user, nonce }) {
  const id = user.user_idx;
  const hist = useApi(`/users/${id}/history`, { limit: 8 });
  const forYou = useApi(`/recommendations/user/${id}`, { k: 10 }, nonce);
  const byl = useApi(`/recommendations/user/${id}/because-you-liked`, { k: 10 }, nonce);
  const pop = useApi("/recommendations/popular", { k: 10 }, nonce);
  const base = byl.data?.based_on;
  return (
    <>
      <section className="welcome">
        <div className="welcome-copy">
          <p className="eyebrow">Welcome back</p>
          <h1>Shopper {id}</h1>
          <p className="muted">
            {hist.data
              ? `${hist.data.n_interactions} reviews on record. The newest ones drive everything below.`
              : "Loading history…"}
          </p>
        </div>
        <div className="history" aria-label="Recent reviews">
          {(hist.data?.items || []).map((h) => (
            <a key={`${h.item_idx}-${h.ts}`} className="hist" href={`#/item/${h.item_idx}`} title={h.title}>
              <ProductImage item={h} size="mini" />
              <Stars n={h.rating} />
            </a>
          ))}
        </div>
      </section>
      <Shelf title="Picked for you" subtitle="Ranked for you from 100 candidates, refreshed on every visit."
        state={forYou} ranked />
      <Shelf
        title="Because you liked"
        subtitle={base && (
          <a className="based-on" href={`#/item/${base.item_idx}`} title={base.title}>
            <ProductImage item={base} size="mini" />
            <span>{base.title}</span>
          </a>
        )}
        state={byl}
      />
      <Shelf title="Popular right now" subtitle="What everyone else is liking these two weeks." state={pop} />
    </>
  );
}

export default function Home({ user, nonce, onSignIn }) {
  return user
    ? <LoggedIn key={user.user_idx} user={user} nonce={nonce} />
    : <LoggedOut nonce={nonce} onSignIn={onSignIn} />;
}
