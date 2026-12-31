// Keeps the page current. No framework: it fetches the same page and swaps the content.
(() => {
  const main = document.querySelector("main[data-live]");
  if (!main) return;
  const keys = () => new Set([...main.querySelectorAll("[data-key]")].map((e) => e.dataset.key));
  const vars = () => new Map([...main.querySelectorAll("[data-flow]")].map((e) => [e.dataset.flow, e.getAttribute("style")]));
  // Never wipe what was typed but not saved.
  const edited = () => [...main.querySelectorAll("input:not([type=hidden])")].some((e) => e.type === "checkbox" ? e.checked !== e.defaultChecked : e.value !== e.defaultValue)
    || [...main.querySelectorAll("select")].some((e) => e.selectedIndex !== Math.max(0, [...e.options].findIndex((o) => o.defaultSelected)));
  let busy = false;
  async function refresh() {
    if (busy || document.hidden || main.contains(document.activeElement) || !getSelection().isCollapsed || edited()) return;
    busy = true;
    try {
      const r = await fetch(location.href, { redirect: "manual", cache: "no-store" });
      if (r.type === "opaqueredirect") return location.reload();
      if (!r.ok) return;
      const next = new DOMParser().parseFromString(await r.text(), "text/html").querySelector("main");
      if (!next) return;
      const known = keys(), old = vars();
      const open = new Map([...main.querySelectorAll("details[id]")].map((e) => [e.id, e.open]));
      main.replaceChildren(...next.childNodes);
      for (const e of main.querySelectorAll("details[id]")) if (open.has(e.id)) e.open = open.get(e.id);
      if (next.dataset.live) main.dataset.live = next.dataset.live; else clearInterval(timer);
      for (const e of main.querySelectorAll("[data-key]")) if (!known.has(e.dataset.key)) e.classList.add("new");
      // Start from the old level, so the change is seen flowing.
      for (const e of main.querySelectorAll("[data-flow]")) {
        const was = old.get(e.dataset.flow), now = e.getAttribute("style");
        if (was === undefined || was === now) continue;
        e.setAttribute("style", was);
        e.getBoundingClientRect();
        e.setAttribute("style", now);
      }
    } catch { /* offline: try again next time */ } finally { busy = false; }
  }
  const timer = setInterval(refresh, main.dataset.live * 1000);
  document.addEventListener("visibilitychange", refresh);
})();
