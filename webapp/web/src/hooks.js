import { useEffect, useState } from "react";
import { api } from "./api.js";

// Fetch `path` whenever it, its params or `nonce` (the shuffle counter) change.
export function useApi(path, params = {}, nonce = 0) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const key = path ? `${path}?${new URLSearchParams(params)}#${nonce}` : null;
  useEffect(() => {
    if (!path) return;
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    api(path, params)
      .then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((error) => alive && setState({ data: null, error, loading: false }));
    return () => { alive = false; };
  }, [key]);
  return state;
}

export function useHashRoute() {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const on = () => { setHash(window.location.hash); window.scrollTo({ top: 0 }); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const m = hash.match(/^#\/item\/(\d+)/);
  return m ? { page: "item", id: Number(m[1]) } : { page: "home" };
}
