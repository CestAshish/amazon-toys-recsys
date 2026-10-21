import html
import os

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://api:8000")
PALETTE = ["#FF5A4E", "#FFC93C", "#4CC9F0", "#7BD389", "#B388EB", "#FF8FA3"]

st.set_page_config(page_title="Toy Box recommender", page_icon="🧸", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;700&family=DM+Sans:wght@400;500&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3, .hero-title { font-family: 'Fredoka', sans-serif !important; color: #1B1F3B; }
.block-container { padding-top: 1.5rem; max-width: 1250px; }
.hero { background: #1B1F3B; border-radius: 28px; padding: 2.2rem 2.4rem; margin-bottom: 1.6rem;
        position: relative; overflow: hidden; }
.hero-title { color: #fff !important; font-size: 2.6rem; font-weight: 700; margin: 0; line-height: 1.1; }
.hero-sub { color: #C9CDEB; margin-top: .5rem; font-size: 1.05rem; max-width: 34rem; }
.blob { position: absolute; border-radius: 50%; opacity: .95; animation: bob 6s ease-in-out infinite; }
@keyframes bob { 0%,100% { transform: translateY(0) rotate(0); } 50% { transform: translateY(-14px) rotate(8deg); } }
@media (prefers-reduced-motion: reduce) { .blob { animation: none; } }
.card { background: #fff; border-radius: 20px; overflow: hidden; border: 2px solid #1B1F3B;
        box-shadow: 4px 4px 0 #1B1F3B; transition: transform .15s, box-shadow .15s; height: 100%; }
.card:hover { transform: translate(-2px,-2px); box-shadow: 6px 6px 0 #1B1F3B; }
.thumb { height: 170px; display: flex; align-items: center; justify-content: center; }
.thumb img { max-height: 150px; max-width: 90%; object-fit: contain; }
.body { padding: .7rem .9rem .9rem; }
.title { font-weight: 500; font-size: .92rem; line-height: 1.25; height: 2.3rem; overflow: hidden; color: #1B1F3B; }
.chips { display: flex; gap: .35rem; flex-wrap: wrap; margin-top: .55rem; }
.chip { font-size: .72rem; padding: .15rem .55rem; border-radius: 99px; background: #EEF0FA; color: #1B1F3B; }
.chip.model { background: #1B1F3B; color: #FFC93C; }
.timing { display: inline-block; margin: .2rem .4rem .8rem 0; padding: .2rem .7rem; border-radius: 99px;
          background: #EEF0FA; font-size: .8rem; color: #1B1F3B; }
.timing b { color: #FF5A4E; }
div.stButton > button { border-radius: 99px; border: 2px solid #1B1F3B; font-weight: 500; }
</style>
""",
    unsafe_allow_html=True,
)


def api(path, **params):
    r = requests.get(f"{API_URL}{path}", params=params, timeout=10)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=300)
def sample_users():
    users = api("/users/sample")
    users = users.get("users", users) if isinstance(users, dict) else users
    return [u["user_idx"] if isinstance(u, dict) else u for u in users]


def show_timings(data):
    t = data.get("timings_ms", {})
    chips = "".join(f'<span class="timing">{k} <b>{v:.1f} ms</b></span>' for k, v in t.items())
    st.markdown(chips, unsafe_allow_html=True)


def grid(data, key, per_row=5):
    items = data.get("items", [])
    model = html.escape(data.get("model", ""))
    if not items:
        st.info("No items to show yet. Try another user or check that the API is running.")
        return
    for start in range(0, len(items), per_row):
        cols = st.columns(per_row)
        for col, it in zip(cols, items[start:start + per_row]):
            color = PALETTE[hash(it.get("category", "")) % len(PALETTE)]
            img = it.get("image_url")
            thumb = f'<img src="{html.escape(img)}" alt="">' if img else "🧸"
            with col:
                st.markdown(
                    f'<div class="card"><div class="thumb" style="background:{color}33">{thumb}</div>'
                    f'<div class="body"><div class="title">{html.escape(str(it.get("title", "")))}</div>'
                    f'<div class="chips"><span class="chip">{html.escape(str(it.get("category", "")))}</span>'
                    f'<span class="chip model">{model}</span></div></div></div>',
                    unsafe_allow_html=True,
                )
                if st.button("See similar", key=f"{key}-{it['item_idx']}", use_container_width=True):
                    st.session_state.item = it["item_idx"]
                    st.rerun()


# ---------- Hero ----------
st.markdown(
    """
<div class="hero">
  <div class="blob" style="width:90px;height:90px;background:#FFC93C;right:9%;top:-20px"></div>
  <div class="blob" style="width:60px;height:60px;background:#FF5A4E;right:22%;bottom:18px;animation-delay:-2s"></div>
  <div class="blob" style="width:44px;height:44px;background:#4CC9F0;right:4%;bottom:30px;animation-delay:-4s"></div>
  <p class="hero-title">Toys &amp; Games, picked for you</p>
  <p class="hero-sub">Two-tower retrieval finds 100 candidates from your history. A LightGBM ranker keeps the best ten.</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------- Sidebar: login ----------
with st.sidebar:
    st.header("Your account")
    try:
        users = sample_users()
    except Exception:
        users = []
        st.warning(f"API not reachable at {API_URL}. Start it with docker compose up.")
    user = st.selectbox("Log in as", [None] + users, format_func=lambda u: "Logged out" if u is None else f"User {u}")
    k = st.slider("Items per row", 5, 15, 10, step=5)
    if st.button("Shuffle recommendations", use_container_width=True):
        st.rerun()
    if user is not None:
        with st.expander("Recent history"):
            try:
                hist = api(f"/users/{user}/history")
                hist = hist.get("items", hist) if isinstance(hist, dict) else hist
                for h in hist[:10]:
                    st.caption(f"• {h.get('title', h.get('item_idx'))}")
            except Exception as e:
                st.caption(f"Could not load history: {e}")

# ---------- Item page ----------
if st.session_state.get("item") is not None:
    iid = st.session_state.item
    if st.button("← Back to home"):
        st.session_state.item = None
        st.rerun()
    try:
        item = api(f"/items/{iid}")
        c1, c2 = st.columns([1, 3])
        if item.get("image_url"):
            c1.image(item["image_url"])
        c2.header(item.get("title", f"Item {iid}"))
        c2.write(f"Category: **{item.get('category_l2', item.get('category', '?'))}**")
        if item.get("price"):
            c2.write(f"Price: **${item['price']:.2f}**")
        st.subheader("Similar items")
        data = api(f"/items/{iid}/similar", k=10)
        show_timings(data)
        grid(data, "sim")
    except Exception as e:
        st.error(f"Could not load this item: {e}")
    st.stop()

# ---------- Home ----------
try:
    if user is None:
        st.subheader("Popular right now")
        data = api("/recommendations/popular", k=k)
        show_timings(data)
        grid(data, "pop")
        st.caption("Log in from the sidebar to see recommendations based on your reviews.")
    else:
        st.subheader("Recommended for you")
        data = api(f"/recommendations/user/{user}", k=k)
        show_timings(data)
        grid(data, "rec")

        st.subheader("Because you liked…")
        bl = api(f"/recommendations/user/{user}/because-you-liked")
        base = bl.get("based_on") or bl.get("source_item") or {}
        if base:
            st.caption(f"Based on: {base.get('title', base.get('item_idx'))}")
        grid(bl, "byl")

        st.subheader("Popular right now")
        grid(api("/recommendations/popular", k=5), "pop")
except Exception as e:
    st.error(f"The API did not answer: {e}")
