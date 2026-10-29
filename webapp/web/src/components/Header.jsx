import { useEffect, useRef, useState } from "react";

export default function Header({ user, users, onLogin, onLogout, onShuffle, live, openSignal }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  // the hero's "Try it" button opens this menu
  useEffect(() => { if (openSignal) setOpen(true); }, [openSignal]);

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <a className="brand" href="#/">
          <span className="logo" aria-hidden="true"><i /></span>
          toybox
        </a>
        <span className={`status ${live ? "on" : live === false ? "off" : ""}`}>
          <i />{live === null ? "Connecting…" : live ? "Live model" : "API offline"}
        </span>
        <div className="actions">
          <button className="btn ghost" onClick={onShuffle} title="Sample new recommendations">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5" />
            </svg>
            <span className="hide-sm">Shuffle</span>
          </button>
          <div className="account" ref={ref}>
            <button className={`btn ${user ? "ghost" : "primary"}`} onClick={() => setOpen((o) => !o)} aria-expanded={open}>
              {user
                ? <><span className="avatar">{String(user.user_idx).slice(-2)}</span><span className="hide-sm">Shopper {user.user_idx}</span></>
                : "Sign in"}
            </button>
            {open && (
              <div className="menu" role="menu">
                <p className="menu-title">Sign in as a demo shopper</p>
                <p className="menu-note">Real reviewers from the test period. Their latest reviews feed the model live.</p>
                <ul>
                  {users.map((u) => (
                    <li key={u.user_idx}>
                      <button className={user?.user_idx === u.user_idx ? "active" : ""}
                        onClick={() => { onLogin(u); setOpen(false); }}>
                        <span className="avatar">{String(u.user_idx).slice(-2)}</span>
                        <span className="who">Shopper {u.user_idx}<small>{u.n_interactions} reviews</small></span>
                      </button>
                    </li>
                  ))}
                  {!users.length && <li className="menu-note">No shoppers: is the API running?</li>}
                </ul>
                {user && <button className="menu-out" onClick={() => { onLogout(); setOpen(false); }}>Sign out</button>}
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
