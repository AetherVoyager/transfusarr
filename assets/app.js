// Animations follow the system's setting until the button in the settings is used.
const moves = (() => {
  const root = document.documentElement, button = document.getElementById("motion"), less = matchMedia("(prefers-reduced-motion: reduce)");
  let chosen = null;
  try { chosen = localStorage.getItem("motion"); } catch { /* not remembered then */ }
  const on = () => chosen ? chosen === "on" : !less.matches;
  const show = () => {
    root.classList.toggle("moving", on());
    root.classList.toggle("still", !on());
    if (!button) return;
    button.hidden = false;
    button.textContent = on() ? "Turn animations off" : "Turn animations on";
    button.title = !chosen && less.matches ? "They are off because your system asks for less motion" : "";
  };
  button?.addEventListener("click", () => {
    chosen = on() ? "off" : "on";
    try { localStorage.setItem("motion", chosen); } catch { /* lasts until the next page */ }
    root.classList.remove("settled");
    show();
  });
  less.addEventListener("change", show);
  show();
  return on;
})();

// A way back up, once the top is more than a screen away.
(() => {
  const button = document.getElementById("top");
  if (!button) return;
  const show = () => { button.hidden = scrollY < innerHeight; };
  button.addEventListener("click", () => scrollTo({ top: 0, behavior: moves() ? "smooth" : "instant" }));
  addEventListener("scroll", show, { passive: true });
  addEventListener("resize", show);
  show();
})();

// Keeps the page current. No framework: it fetches the same page and swaps the content.
(() => {
  const main = document.querySelector("main[data-live]");
  if (!main) return;
  const keys = () => new Set([...main.querySelectorAll("[data-key]")].map((e) => e.dataset.key));
  const vars = () => new Map([...main.querySelectorAll("[data-flow]")].map((e) => [e.dataset.flow, e.getAttribute("style")]));
  // Never wipe what was typed but not saved.
  const edited = () => [...main.querySelectorAll("input:not([type=hidden])")].some((e) => e.type === "checkbox" ? e.checked !== e.defaultChecked : e.value !== e.defaultValue)
    || [...main.querySelectorAll("select")].some((e) => e.selectedIndex !== Math.max(0, [...e.options].findIndex((o) => o.defaultSelected)));
  // Runs a number from its old value to the new one; "57.7 GB" keeps its unit and decimals.
  const read = (s) => { const m = /^(\d+(?:\.(\d+))?)(.*)$/.exec(s ?? ""); return m && { n: +m[1], places: m[2]?.length ?? 0, unit: m[3] }; };
  function count(e, was) {
    const end = e.textContent, to = read(end), from = was === undefined ? { n: 0, unit: to?.unit } : read(was);
    if (!moves() || document.hidden || !to || !from || from.unit !== to.unit || from.n === to.n) return;
    let t0;
    const tick = (t) => {
      t0 ??= t;
      const x = Math.min(1, (t - t0) / 1200);
      e.textContent = x < 1 ? (from.n + (to.n - from.n) * (1 - (1 - x) ** 4)).toFixed(to.places) + to.unit : end;
      if (x < 1) requestAnimationFrame(tick);
    };
    e.textContent = from.n.toFixed(to.places) + to.unit;
    requestAnimationFrame(tick);
  }
  const counts = () => [...main.querySelectorAll("[data-count]")];
  // Waves, drips and signs keep time with the page, so that new content goes on where the old was.
  const inTime = () => { for (const a of main.getAnimations({ subtree: true })) if (["slosh", "bead", "ring", "run", "breathe", "turn"].includes(a.animationName)) a.startTime = 0; };
  let shown = counts().map((e) => e.textContent);
  for (const e of counts()) count(e);
  inTime();
  // Parts that scroll by themselves stay where they were; the focus returns to the same link or field.
  function swap(next, keep) {
    const places = [...main.querySelectorAll("[data-scroll]")].filter((e) => keep || e.dataset.scroll === "side").map((e) => [e.dataset.scroll, e.scrollTop, e.scrollLeft]);
    const had = main.contains(document.activeElement) ? document.activeElement : null;
    const typed = had?.matches("input[type=search]") ? [had.value, had.selectionStart, had.selectionEnd] : null;
    main.replaceChildren(...next.childNodes);
    for (const [name, top, left] of places) { const e = main.querySelector(`[data-scroll="${name}"]`); if (e) { e.scrollTop = top; e.scrollLeft = left; } }
    const again = had?.id ? document.getElementById(had.id) : null;
    again?.focus({ preventScroll: true });
    if (typed && again) { again.value = typed[0]; again.setSelectionRange(typed[1], typed[2]); }
  }
  // What has the focus may be swapped if it can get it back.
  const inUse = () => main.contains(document.activeElement) && !document.activeElement.matches("a[id],input[type=search]");
  let busy = false, turn = 0;
  // `how`: "tick" for an update, "pick" for other details beside the same list, "turn" for another list.
  async function load(how) {
    const mine = ++turn;
    busy = true;
    try {
      const r = await fetch(location.href, { redirect: "manual", cache: "no-store" });
      if (mine !== turn) return;
      if (r.type === "opaqueredirect") return location.reload();
      if (!r.ok) { if (how !== "tick") location.reload(); return; }
      const next = new DOMParser().parseFromString(await r.text(), "text/html").querySelector("main");
      if (!next || mine !== turn) return;
      const known = keys(), old = vars();
      const open = new Map([...main.querySelectorAll("details[id]")].map((e) => [e.id, e.open]));
      document.documentElement.classList.add("settled");
      swap(next, how !== "turn");
      const before = shown;
      shown = counts().map((e) => e.textContent);
      counts().forEach((e, i) => count(e, before[i]));
      for (const e of main.querySelectorAll("details[id]")) if (open.has(e.id)) e.open = open.get(e.id);
      if (next.dataset.live) main.dataset.live = next.dataset.live; else clearInterval(timer);
      if (how === "tick") for (const e of main.querySelectorAll("[data-key]")) if (!known.has(e.dataset.key)) e.classList.add("new");
      if (how === "pick") main.querySelector(".list tr.on")?.scrollIntoView({ block: "nearest" });
      // Start from the old level, so the change is seen flowing.
      for (const e of main.querySelectorAll("[data-flow]")) {
        const was = old.get(e.dataset.flow), now = e.getAttribute("style");
        if (was === undefined || was === now) continue;
        e.setAttribute("style", was);
        e.getBoundingClientRect();
        e.setAttribute("style", now);
      }
      inTime();
    } catch { if (how !== "tick" && mine === turn) location.reload(); /* an update tries again next time */ } finally { if (mine === turn) busy = false; }
  }
  const refresh = () => { if (!busy && !document.hidden && !inUse() && getSelection().isCollapsed && !edited()) load("tick"); };
  // On the Torrents page the filters, columns and rows are links to the same page: only its content is swapped.
  if (main.querySelector(".deck")) {
    main.addEventListener("click", (e) => {
      const a = e.target.closest("a[data-set]");
      if (!a || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      const pick = a.dataset.set === "pick";
      clearTimeout(wait);
      // Only its own part of the address changes: an earlier click may still be on its way, and then the rest of this link is old.
      const to = new URL(location.href), its = new URL(a.href).searchParams;
      for (const k of a.dataset.set.split(" ")) if (its.has(k)) to.searchParams.set(k, its.get(k)); else to.searchParams.delete(k);
      if (pick) history.replaceState(null, "", to); else history.pushState(null, "", to);
      // Shown at once, before the answer is here.
      const mark = a.closest("tbody tr") ?? (a.matches(".sift a") ? a : null);
      if (mark) { for (const x of mark.closest("tbody, ul").querySelectorAll(".on")) x.classList.remove("on"); mark.classList.toggle("on", !pick || its.has("pick")); }
      load(pick ? "pick" : "turn");
    });
    // Up and down go through the list, as in a torrent client.
    main.addEventListener("keydown", (e) => {
      const row = e.target.closest?.(".list tbody tr"), step = { ArrowDown: "nextElementSibling", ArrowUp: "previousElementSibling" }[e.key];
      if (!row || !step || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      const a = row[step]?.querySelector("td a");
      a?.focus();
      a?.click();
    });
    let wait;
    const find = (form) => {
      clearTimeout(wait);
      const to = new URLSearchParams([...new FormData(form)].filter((p) => p[1]));
      history.replaceState(null, "", `/torrents${to.size ? `?${to}` : ""}`);
      load("turn");
    };
    main.addEventListener("input", (e) => { if (e.target.id === "q") { clearTimeout(wait); const form = e.target.form; wait = setTimeout(() => find(form), 250); } });
    main.addEventListener("submit", (e) => { if (e.target.matches(".find")) { e.preventDefault(); find(e.target); } });
    addEventListener("popstate", () => load("turn"));
  }
  const timer = setInterval(refresh, main.dataset.live * 1000);
  document.addEventListener("visibilitychange", refresh);
})();
