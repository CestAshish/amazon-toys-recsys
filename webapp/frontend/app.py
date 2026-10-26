import html
import os
import random
import zlib

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://api:8000")
PALETTE = ["#FF7A59", "#FFC93C", "#5EEAD4", "#9BE564", "#B8A1FF", "#FF9EC4"]
ICONS = [("puzz", "🧩"), ("build", "🧱"), ("block", "🧱"), ("doll", "🪆"), ("plush", "🧸"), ("stuff", "🧸"),
         ("game", "🎲"), ("vehic", "🚗"), ("car", "🚗"), ("outdoor", "🪁"), ("sport", "🪁"), ("art", "🎨"),
         ("craft", "🎨"), ("figure", "🦸"), ("music", "🎵"), ("science", "🔬"), ("learn", "🔬")]

st.set_page_config(page_title="Toy Box · recommender", page_icon="🧸", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=DM+Sans:wght@400;500;700&display=swap');
.stApp { background: radial-gradient(1000px 520px at 50% -8%, #11493c 0%, #07120F 62%); color: #E8F1EC; }
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: #06100d; border-right: 1px solid #16352d; }
.block-container { max-width: 1250px; padding-top: 1.2rem; }
h1, h2, h3 { font-family: 'Bricolage Grotesque', sans-serif !important; color: #F1FAF5; letter-spacing: -.01em; }

.hero { position: relative; overflow: hidden; border: 1px solid #1f4a3f; border-radius: 30px;
        padding: 2.6rem 2.6rem 2.2rem; margin-bottom: 1.4rem;
        background: linear-gradient(#0d2a23aa, #0a1a16aa),
                    repeating-linear-gradient(90deg, #ffffff08 0 1px, transparent 1px 90px); }
.hero h1 { font-size: clamp(2.2rem, 5vw, 3.8rem); font-weight: 800; line-height: 1.02; margin: .6rem 0 .6rem; max-width: 11em; }
.hero h1 span { color: #5EEAD4; }
.hero p { color: #A9C9BE; max-width: 34rem; font-size: 1.05rem; margin: 0; }
.pill { display: inline-flex; align-items: center; gap: .5rem; padding: .3rem .8rem; border: 1px solid #1f4a3f;
        border-radius: 99px; font-size: .82rem; background: #0a1a16; color: #BFE3D6; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #5EEAD4; box-shadow: 0 0 0 0 #5EEAD488; animation: ping 2s infinite; }
.dot.demo { background: #FFC93C; animation: none; }
@keyframes ping { 70% { box-shadow: 0 0 0 9px #5EEAD400; } 100% { box-shadow: 0 0 0 0 #5EEAD400; } }
.toys span { position: absolute; font-size: 2.6rem; animation: drift 7s ease-in-out infinite; filter: drop-shadow(0 8px 14px #0008); }
@keyframes drift { 0%,100% { transform: translateY(0) rotate(-6deg); } 50% { transform: translateY(-16px) rotate(8deg); } }
@media (prefers-reduced-motion: reduce) { .toys span, .dot { animation: none; } }

.stTabs [data-baseweb="tab-list"] { gap: 0; border: 1px solid #1f4a3f; border-radius: 14px; padding: 4px; background: #0a1a16; }
.stTabs [data-baseweb="tab"] { flex: 1; justify-content: center; height: 44px; border-radius: 10px; color: #9fc4b8; font-weight: 500; }
.stTabs [aria-selected="true"] { background: #E4EAE6; color: #0B1F1A !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

.feature { display: grid; grid-template-columns: 1.1fr 1fr; background: #E4EAE6; color: #0B1F1A; border-radius: 22px;
           overflow: hidden; margin: 1rem 0 .6rem; border: 1px solid #ffffff22; }
.feature .fl { padding: 1.8rem 2rem; display: flex; flex-direction: column; gap: .7rem; justify-content: center; }
.feature h2 { color: #0B1F1A !important; font-size: 1.9rem; margin: 0; line-height: 1.1; }
.feature p { margin: 0; color: #35524a; max-width: 30rem; }
.feature .fr { display: flex; align-items: center; justify-content: center; min-height: 250px; border-left: 1px solid #0b1f1a22; }
.feature .fr img { max-height: 230px; max-width: 85%; object-fit: contain; }
.emo { font-size: 6rem; }
.tag { align-self: flex-start; font-size: .8rem; padding: .2rem .7rem; border-radius: 8px; background: #CDE9E1; color: #0f5a49; }
@media (max-width: 760px) { .feature { grid-template-columns: 1fr; } }

.card { background: #EEF2EE; color: #0B1F1A; border: 3px solid #2f7d6a; border-radius: 26px; overflow: hidden;
        box-shadow: 0 6px 0 #2f7d6a; transition: transform .15s, box-shadow .15s; }
.card:hover { transform: translateY(-3px); box-shadow: 0 9px 0 #2f7d6a; }
.thumb { height: 165px; display: flex; align-items: center; justify-content: center; }
.thumb img { max-height: 145px; max-width: 88%; object-fit: contain; }
.thumb .emo { font-size: 4.2rem; }
.body { padding: .75rem .95rem .95rem; }
.title { font-weight: 700; font-size: .92rem; line-height: 1.25; height: 2.3rem; overflow: hidden; }
.chips { display: flex; gap: .35rem; flex-wrap: wrap; margin-top: .55rem; }
.chip { font-size: .72rem; padding: .15rem .55rem; border-radius: 99px; background: #DCE6E0; color: #1c3a32; }
.chip.model { background: #0B1F1A; color: #5EEAD4; }
.chip.hot { background: #FFC93C; color: #3a2d00; font-weight: 700; }

.stage { margin: .35rem 0 1rem; }
.stage .row { display: flex; justify-content: space-between; font-size: .92rem; margin-bottom: .3rem; }
.bar { height: 12px; border-radius: 99px; background: #0f2b24; overflow: hidden; }
.bar i { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, #5EEAD4, #9BE564); }

div.stButton > button { border-radius: 99px; border: 2px solid #2f7d6a; background: #0a1a16; color: #E8F1EC; font-weight: 500; }
div.stButton > button:hover { border-color: #5EEAD4; color: #5EEAD4; }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- demo data
CATS = {
    "Puzzles": ["Jigsaw 500pc", "Wooden Puzzle", "3D Puzzle Globe", "Brain Teaser Cube"],
    "Building Toys": ["Brick Set", "Magnetic Tiles", "Marble Run", "Castle Blocks"],
    "Dolls & Plush": ["Plush Bear", "Dollhouse", "Fashion Doll", "Weighted Teddy"],
    "Board Games": ["Strategy Game", "Family Card Game", "Trivia Night", "Co-op Adventure"],
    "Vehicles": ["RC Truck", "Train Set", "Race Car Track", "Diecast Cars"],
    "Outdoor Play": ["Kite", "Water Blaster", "Bubble Machine", "Sidewalk Chalk"],
    "Arts & Crafts": ["Paint Kit", "Bead Studio", "Clay Set", "Sticker Factory"],
    "Action Figures": ["Hero Pack", "Dino Set", "Robot Fighter", "Space Crew"],
}
ADJ = ["Mighty", "Tiny", "Rainbow", "Cosmic", "Cozy", "Turbo", "Giant", "Secret", "Lucky", "Wonder"]
_r = random.Random(7)
DEMO_ITEMS = [
    {"item_idx": i, "category": list(CATS)[i % 8],
     "title": f"{_r.choice(ADJ)} {_r.choice(CATS[list(CATS)[i % 8]])}"}
    for i in range(64)
]


def demo_rec(model, k, ranker=True):
    picks = random.sample(DEMO_ITEMS, min(k, len(DEMO_ITEMS)))
    items = [dict(p, score=round(0.96 - j * 0.035 - random.random() * 0.02, 2)) for j, p in enumerate(picks)]
    if ranker:
        t = {"db": 3 + random.random() * 2, "user_tower": 1 + random.random(), "faiss": .6 + random.random() * .5,
             "ranker": 8 + random.random() * 3}
        t["total"] = sum(t.values()) + 1
    else:
        t = {"db": 3 + random.random() * 2}
        t["total"] = t["db"] + 1
    return {"model": model, "items": items, "timings_ms": t}


# ---------------------------------------------------------------- data access
def api(path, **params):
    r = requests.get(f"{API_URL}{path}", params=params, timeout=10)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=20)
def api_is_live():
    try:
        api("/recommendations/popular", k=1)
        return True
    except Exception:
        return False


def call(path, demo, mock, **params):
    if not demo:
        try:
            return api(path, **params)
        except Exception:
            pass
    return mock()


def cat_of(it):
    return str(it.get("category") or it.get("category_l2") or "Toys")


def icon_for(cat):
    c = cat.lower()
    return next((ic for kw, ic in ICONS if kw in c), "🎁")


def thumb_html(it):
    img = it.get("image_url")
    return f'<img src="{html.escape(img)}" alt="">' if img else f'<span class="emo">{icon_for(cat_of(it))}</span>'


# ---------------------------------------------------------------- UI pieces
def card(it, model):
    cat = cat_of(it)
    color = PALETTE[zlib.crc32(cat.encode()) % len(PALETTE)]
    s = it.get("score")
    hot = f'<span class="chip hot">{int(s * 100)}% match</span>' if isinstance(s, (int, float)) and 0 < s <= 1 else ""
    return (f'<div class="card"><div class="thumb" style="background:{color}40">{thumb_html(it)}</div>'
            f'<div class="body"><div class="title">{html.escape(str(it.get("title", "")))}</div>'
            f'<div class="chips"><span class="chip">{html.escape(cat)}</span>{hot}'
            f'<span class="chip model">{html.escape(model)}</span></div></div></div>')


def feature(it, model, note):
    cat = cat_of(it)
    return (f'<div class="feature"><div class="fl"><span class="tag">{icon_for(cat)} {html.escape(cat)}</span>'
            f'<h2>{html.escape(str(it.get("title", "")))}</h2><p>{html.escape(note)}</p>'
            f'<span class="chip model" style="align-self:flex-start">{html.escape(model)}</span></div>'
            f'<div class="fr">{thumb_html(it)}</div></div>')


def shelf(data, key, note="Top pick", per_row=5, hero_item=True):
    items = data.get("items", [])
    model = data.get("model", "")
    if not items:
        st.info("Nothing to show yet. Pick another user or check that the API is running.")
        return
    cats = sorted({cat_of(i) for i in items})
    labels = {f"{icon_for(c)} {c}": c for c in cats}
    choice = st.pills("Shelf", ["All"] + list(labels), default="All", key=f"pill-{key}", label_visibility="collapsed")
    if choice and choice != "All":
        items = [i for i in items if cat_of(i) == labels[choice]]
    if not items:
        return
    if hero_item:
        st.markdown(feature(items[0], model, note), unsafe_allow_html=True)
        if st.button("See similar items", key=f"{key}-feat"):
            st.session_state.item = items[0]["item_idx"]
            st.rerun()
        items = items[1:]
    for start in range(0, len(items), per_row):
        cols = st.columns(per_row)
        for col, it in zip(cols, items[start:start + per_row]):
            with col:
                st.markdown(card(it, model), unsafe_allow_html=True)
                if st.button("See similar", key=f"{key}-{it['item_idx']}", use_container_width=True):
                    st.session_state.item = it["item_idx"]
                    st.rerun()
                st.write("")


def under_the_hood(data):
    t = data.get("timings_ms", {})
    names = {"db": "History from PostgreSQL", "user_tower": "User tower encodes your history",
             "faiss": "FAISS finds 100 candidates", "features": "Ranking features for each candidate",
             "ranker": "LightGBM re-ranks the 100 candidates"}
    total = t.get("total") or sum(v for k, v in t.items() if k != "total") or 1
    st.markdown(f"### How this row was made\nModel: **{data.get('model', '')}** · total **{total:.1f} ms**")
    for key, label in names.items():
        if key in t:
            pct = max(4, t[key] / total * 100)
            st.markdown(f'<div class="stage"><div class="row"><span>{label}</span><b>{t[key]:.1f} ms</b></div>'
                        f'<div class="bar"><i style="width:{pct:.0f}%"></i></div></div>', unsafe_allow_html=True)
    st.caption("Logged-out visitors get the popularity list (database only). Logged-in users get the full pipeline.")


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Your account")
    force_demo = st.toggle("Use demo data", value=False, help="Show the page with fake products, without the API.")
    demo = force_demo or not api_is_live()
    # sample the demo users once per session: a new sample on every rerun would drop the user just selected
    if st.session_state.get("users_demo") != demo:
        users = call("/users/sample", demo, lambda: {"users": [1042, 8821, 15730, 22091, 40117, 77215]})
        users = users.get("users", users) if isinstance(users, dict) else users
        st.session_state.users = [u["user_idx"] if isinstance(u, dict) else u for u in users]
        st.session_state.users_demo = demo
    users = st.session_state.users
    user = st.selectbox("Log in as", [None] + users, format_func=lambda u: "Logged out" if u is None else f"User {u}")
    k = st.slider("Items per row", 5, 15, 10, step=5)
    if st.button("Shuffle recommendations", use_container_width=True):
        st.rerun()
    if user is not None:
        with st.expander("Recent history"):
            hist = call(f"/users/{user}/history", demo, lambda: {"items": random.Random(user).sample(DEMO_ITEMS, 6)})
            hist = hist.get("items", hist) if isinstance(hist, dict) else hist
            for h in hist[:10]:
                st.caption(f"• {h.get('title', h.get('item_idx'))}")

# ---------------------------------------------------------------- hero
dot = "demo" if demo else ""
status = "Demo data · API not connected" if demo else "Live - API connected"
st.markdown(
    f"""
<div class="hero">
  <div class="toys"><span style="right:9%;top:14%">🧩</span><span style="right:22%;bottom:12%;animation-delay:-2s">🧸</span>
  <span style="right:4%;bottom:18%;animation-delay:-4s">🪁</span><span style="right:30%;top:10%;animation-delay:-5s">🎲</span></div>
  <span class="pill"><i class="dot {dot}"></i>{status}</span>
  <h1>A toy shelf that <span>knows your taste.</span></h1>
  <p>We read your review history, find 100 look-alikes in 91,000 products, then a ranker keeps the ten you are most likely to love.</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- item page
if st.session_state.get("item") is not None:
    iid = st.session_state.item
    if st.button("← Back to the shelf"):
        st.session_state.item = None
        st.rerun()
    item = call(f"/items/{iid}", demo, lambda: DEMO_ITEMS[iid % len(DEMO_ITEMS)])
    sim = call(f"/items/{iid}/similar", demo, lambda: demo_rec("Embedding cosine", 10, ranker=False), k=10)
    st.markdown(feature(item, sim.get("model", ""), "Products people with similar taste also reviewed."), unsafe_allow_html=True)
    st.subheader("Similar items")
    shelf(sim, "sim", hero_item=False)
    st.stop()

# ---------------------------------------------------------------- home
if user is None:
    tab_pop, tab_hood = st.tabs(["Popular right now", "Under the hood"])
    pop = call("/recommendations/popular", demo, lambda: demo_rec("Popular right now", k, ranker=False), k=k)
    with tab_pop:
        shelf(pop, "pop", note="Most reviewed in the last 14 days")
        st.caption("Log in from the sidebar to see picks based on your own reviews.")
    with tab_hood:
        under_the_hood(pop)
else:
    tab_you, tab_like, tab_pop, tab_hood = st.tabs(["For you", "Because you liked", "Popular right now", "Under the hood"])
    rec = call(f"/recommendations/user/{user}", demo, lambda: demo_rec("Two-tower + LightGBM", k), k=k)
    with tab_you:
        shelf(rec, "rec", note="Your best match from 100 candidates")
    with tab_like:
        bl = call(f"/recommendations/user/{user}/because-you-liked", demo,
                  lambda: dict(demo_rec("Embedding cosine", 10, ranker=False), based_on=random.choice(DEMO_ITEMS)))
        base = bl.get("based_on") or bl.get("source_item") or {}
        shelf(bl, "byl", note=f"Because you liked: {base.get('title', 'a recent favourite')}")
    with tab_pop:
        shelf(call("/recommendations/popular", demo, lambda: demo_rec("Popular right now", 10, ranker=False), k=10),
              "pop", note="Most reviewed in the last 14 days")
    with tab_hood:
        under_the_hood(rec)
