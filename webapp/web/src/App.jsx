import { useCallback, useEffect, useState } from "react";
import { api, storage } from "./api.js";
import { useHashRoute } from "./hooks.js";
import Header from "./components/Header.jsx";
import Home from "./components/Home.jsx";
import ItemPage from "./components/ItemPage.jsx";

export default function App() {
  const route = useHashRoute();
  const [user, setUser] = useState(() => storage.get("toybox.user"));
  const [users, setUsers] = useState(() => storage.get("toybox.users") || []);
  const [nonce, setNonce] = useState(0);
  const [live, setLive] = useState(null);
  const [openSignal, setOpenSignal] = useState(0);

  useEffect(() => {
    api("/health").then((h) => setLive(h.status === "ok")).catch(() => setLive(false));
    // the demo shoppers are sampled once and kept, so the list does not change under the user
    if (!users.length) {
      api("/users/sample", { n: 12 })
        .then((u) => { setUsers(u); storage.set("toybox.users", u); })
        .catch(() => {});
    }
  }, []);

  const login = useCallback((u) => {
    setUser(u);
    storage.set("toybox.user", u);
    window.location.hash = "#/";
  }, []);
  const logout = useCallback(() => { setUser(null); storage.set("toybox.user", null); }, []);

  return (
    <>
      <Header user={user} users={users} live={live} openSignal={openSignal}
        onLogin={login} onLogout={logout} onShuffle={() => setNonce((n) => n + 1)} />
      <main className="page">
        {route.page === "item"
          ? <ItemPage id={route.id} nonce={nonce} />
          : <Home user={user} nonce={nonce} onSignIn={() => setOpenSignal((s) => s + 1)} />}
      </main>
      <footer className="foot">
        <span>toybox · EPITA Recommender Systems project</span>
        <a href="/api/docs" target="_blank" rel="noreferrer">API docs</a>
      </footer>
    </>
  );
}
