// Mobile menu toggle.
(() => {
  const button = document.querySelector(".menu-button");
  const nav = document.getElementById("site-nav");
  if (!button || !nav) return;
  button.addEventListener("click", () => {
    const open = nav.classList.toggle("is-open");
    button.setAttribute("aria-expanded", String(open));
  });
})();

// Ask before buttons that can't be taken back (an eSwap seller taking their ad down).
document.addEventListener("click", (e) => {
  const button = e.target.closest("[data-confirm]");
  if (button && !confirm(button.dataset.confirm)) e.preventDefault();
});

// Videos: show YouTube's player only when someone presses play, so the page doesn't load it for every video.
document.addEventListener("click", (e) => {
  const link = e.target.closest("a[data-embed]");
  if (!link || e.ctrlKey || e.metaKey || e.shiftKey) return;
  e.preventDefault();
  const frame = document.createElement("iframe");
  frame.src = link.dataset.embed;
  frame.title = link.dataset.title || "Video";
  frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
  frame.allowFullscreen = true;
  frame.className = "video-frame";
  link.replaceWith(frame);
});

// eSwap: the seller's address is put together here, so bots reading the page don't pick it up.
document.querySelectorAll("a.js-mail").forEach((a) => {
  const address = `${a.dataset.u}@${a.dataset.d}`;
  a.href = `mailto:${address}?subject=${encodeURIComponent(a.dataset.s || "")}`;
  a.textContent = address;
});

// Photo galleries: open a picture in a viewer with next/previous (arrow keys or swipe). Without this
// script the thumbnails just link to the full-size pictures.
document.querySelectorAll("[data-gallery]").forEach((gallery) => {
  const links = [...gallery.querySelectorAll("a[href]")];
  if (!links.length || !window.HTMLDialogElement) return;

  const dialog = document.createElement("dialog");
  dialog.className = "viewer";
  dialog.innerHTML = `
    <figure><img alt="" /><figcaption></figcaption></figure>
    <button type="button" class="viewer-close" aria-label="Close">×</button>
    <button type="button" class="viewer-prev" aria-label="Previous">‹</button>
    <button type="button" class="viewer-next" aria-label="Next">›</button>
    <p class="viewer-count"></p>`;
  document.body.append(dialog);
  const img = dialog.querySelector("img");
  const caption = dialog.querySelector("figcaption");
  const count = dialog.querySelector(".viewer-count");
  let index = 0;

  const show = (i) => {
    index = (i + links.length) % links.length;
    const link = links[index];
    img.src = link.href;
    img.alt = link.querySelector("img")?.alt || "";
    caption.textContent = link.dataset.caption || "";
    count.textContent = links.length > 1 ? `${index + 1} of ${links.length}` : "";
  };

  links.forEach((link, i) => link.addEventListener("click", (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    show(i);
    dialog.showModal();
  }));
  dialog.querySelector(".viewer-close").addEventListener("click", () => dialog.close());
  dialog.querySelector(".viewer-prev").addEventListener("click", () => show(index - 1));
  dialog.querySelector(".viewer-next").addEventListener("click", () => show(index + 1));
  // A click on the dark area around the picture closes it.
  dialog.addEventListener("click", (e) => { if (e.target === dialog || e.target.tagName === "FIGURE") dialog.close(); });
  dialog.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") show(index - 1);
    if (e.key === "ArrowRight") show(index + 1);
  });
  let startX = null;
  dialog.addEventListener("touchstart", (e) => { startX = e.touches[0].clientX; }, { passive: true });
  dialog.addEventListener("touchend", (e) => {
    if (startX === null) return;
    const dx = e.changedTouches[0].clientX - startX;
    if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
    startX = null;
  });
});

// Drop-down lists in the menu: tap or click to open, Esc or a click elsewhere to close.
document.querySelectorAll(".nav-menu").forEach((menu) => {
  const button = menu.querySelector(".nav-menu-button");
  const set = (open) => {
    menu.classList.toggle("is-open", open);
    button.setAttribute("aria-expanded", String(open));
  };
  button.addEventListener("click", () => set(!menu.classList.contains("is-open")));
  document.addEventListener("click", (e) => { if (!menu.contains(e.target)) set(false); });
  menu.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.classList.contains("is-open")) {
      set(false);
      button.focus();
    }
  });
  // Leaving the menu with Tab closes it.
  menu.addEventListener("focusout", (e) => { if (!menu.contains(e.relatedTarget)) set(false); });
});

// ---------------------------------------------------------------------------------------------
// Pages driven by the JSON files in assets/data/ (served at /data/):
//   meetings.json  club meetings: date, topic, speaker (and optional time, location, title, link)
//   events.json    other events: date, title, kind (testing / other), time, location, link
//   repeaters.json repeater tables by band;  nets.json  weekly nets by day
// The build renders these files too (so pages work without JavaScript); here they are rendered
// again with the visitor's date, so past meetings and events drop off without a rebuild.
// Keep this in step with templates/macros/agenda.html and packages/aarc-helpers.
(() => {
  const pad = (n) => String(n).padStart(2, "0");
  const now = new Date();
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const parseDate = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d); };
  const fmt = (date, opts) => date.toLocaleDateString("en-US", opts);

  // el("li", {class: "x"}, child, "text", ...): text is always set as text, never as HTML.
  const el = (tag, attrs = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined && v !== false) node.setAttribute(k, v);
    for (const c of children.flat()) if (c !== null && c !== undefined && c !== "") node.append(c);
    return node;
  };

  const cache = {};
  const load = (url) => (cache[url] ??= fetch(url, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.json();
  }));

  // Minutes after midnight of the first time in "7:30 PM – 9 PM"; unknown times sort last.
  const timeKey = (time) => {
    const m = /(\d{1,2})(?::(\d{2}))?\s*([AP])M/i.exec(time || "");
    if (!m) return 24 * 60;
    return ((+m[1] % 12) + (m[3].toUpperCase() === "P" ? 12 : 0)) * 60 + +(m[2] || 0);
  };
  const program = (m) => {
    const topic = (m.topic || "").trim(), speaker = (m.speaker || "").trim();
    return topic && speaker ? `${topic} by ${speaker}` : topic || speaker;
  };
  const meetingItems = (data) => {
    const d = data.defaults || {};
    return (data.meetings || []).map((m) => {
      const prog = program(m), location = m.location || d.location || "";
      return { date: m.date, kind: "meeting", title: m.title || d.title || "Club meeting", time: m.time || d.time || "",
               link: m.link || "", program: prog, details: prog || location };
    });
  };
  const upcoming = (items) => items
    .filter((i) => i.date >= today)
    .sort((a, b) => a.date.localeCompare(b.date) || timeKey(a.time) - timeKey(b.time) || a.title.localeCompare(b.title));

  const fail = (where) => (err) => console.warn("Couldn't load data for", where, err);

  // Home page: the "Next meeting" card.
  document.querySelectorAll("[data-next-meeting]").forEach((card) => {
    load(card.dataset.nextMeeting).then((data) => {
      const next = upcoming(meetingItems(data))[0];
      card.hidden = !next;
      if (!next) return;
      const date = parseDate(next.date);
      const field = (name) => card.querySelector(`[data-field="${name}"]`);
      field("date").textContent = `${fmt(date, { weekday: "long" })}, ${fmt(date, { month: "long" })} ${date.getDate()}`;
      field("time").textContent = next.time ? next.time.split(" – ")[0] : "7 PM";
      field("program").textContent = next.program;
      field("program").hidden = field("program-label").hidden = !next.program;
    }).catch(fail(card));
  });

  // Agendas (home page "Coming up" and the events page): meetings and events together.
  document.querySelectorAll("[data-agenda]").forEach((box) => {
    const { meetings, events, meetingLink, limit, empty } = box.dataset;
    Promise.all([load(meetings), load(events)]).then(([m, e]) => {
      const others = e.map((x) => ({ ...x, kind: x.kind || "other", details: x.program || x.location || "" }));
      let items = upcoming([...meetingItems(m), ...others]);
      if (limit) items = items.slice(0, +limit);
      if (!items.length) {
        box.replaceChildren(empty ? el("p", { class: "callout" }, empty) : "");
        return;
      }
      box.replaceChildren(el("ol", { class: "agenda" }, items.map((i) => {
        const date = parseDate(i.date);
        const href = i.link || (i.kind === "meeting" ? meetingLink : "");
        return el("li", { class: `agenda-item kind-${i.kind}` },
          el("time", { class: "datebox", datetime: i.date },
            el("span", {}, fmt(date, { month: "short" })),
            el("strong", {}, String(date.getDate())),
            el("span", {}, fmt(date, { weekday: "short" }))),
          el("div", {},
            el("h3", {}, href ? el("a", { href }, i.title) : i.title),
            i.time || i.details ? el("p", { class: "meta" }, [i.time, i.details].filter(Boolean).join(" · ")) : null));
      })));
    }).catch(fail(box));
  });

  // Repeaters page: jump links and one table per band.
  document.querySelectorAll("[data-repeaters]").forEach((box) => {
    load(box.dataset.repeaters).then((bands) => {
      const cols = ["output", "offset", "call", "tone", "sponsor", "notes"];
      box.replaceChildren(
        el("nav", { class: "chips", "aria-label": "Jump to" },
          bands.map((b) => el("a", { href: `#band-${b.id}` }, b.name)),
          el("a", { href: "#nets" }, "Weekly nets")),
        ...bands.flatMap((b) => [
          el("h2", { id: `band-${b.id}` }, b.name),
          el("div", { class: "table-scroll" },
            el("table", { class: "data" },
              el("thead", {}, el("tr", {}, ["Output", "Offset", "Call", "Tone", "Sponsor", "Notes"].map((h) => el("th", {}, h)))),
              el("tbody", {}, (b.repeaters || []).map((r) => el("tr", { class: r.club ? "is-club" : null },
                cols.map((c, n) => el("td", { class: n < 4 ? "mono" : null }, r[c] || ""))))))),
        ]));
      // The page may have been opened at #band-…: scroll there now that the heading exists again.
      if (location.hash.startsWith("#band-")) document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }).catch(fail(box));
  });

  // Repeaters page: weekly nets by day; today's day is marked.
  document.querySelectorAll("[data-nets]").forEach((box) => {
    const weekday = fmt(now, { weekday: "long" });
    load(box.dataset.nets).then((days) => {
      box.replaceChildren(...days.map((d) => {
        const isToday = d.day === weekday;
        return el("section", { class: isToday ? "is-today" : null },
          el("h3", {}, d.day, isToday ? el("span", { class: "today" }, "Today") : null),
          el("ul", {}, (d.nets || []).map((n) => el("li", {},
            el("span", { class: "mono" }, n.time || ""),
            el("span", { class: "mono freq-sm" }, n.freq || ""),
            el("span", {}, n.name || "")))));
      }));
    }).catch(fail(box));
  });
})();

// About this site: search, jump list and "Expand all" for the Claude log table (the entries are
// rendered by the build from claude-log.md; without this script they are a plain table).
document.querySelectorAll("[data-claude-log]").forEach((box) => {
  const toolbar = box.querySelector(".log-toolbar");
  const search = box.querySelector(".log-search");
  const jump = box.querySelector(".log-jump");
  const expand = box.querySelector(".log-expand");
  const count = box.querySelector(".log-count");
  const empty = box.querySelector(".log-empty");
  const rows = [...box.querySelectorAll("tbody tr")].map((tr) => ({ tr, details: tr.querySelector("details"), text: tr.textContent.toLowerCase() }));
  toolbar.hidden = false;

  const filter = () => {
    const q = search.value.toLowerCase().trim();
    let shown = 0;
    for (const r of rows) {
      const hit = !q || r.text.includes(q);
      r.tr.hidden = !hit;
      if (hit) shown++;
      if (q) r.details.open = hit;   // a search opens the entries that match
    }
    count.textContent = q ? `${shown} of ${rows.length} match` : `${rows.length} entries`;
    empty.hidden = shown > 0;
  };
  search.addEventListener("input", filter);
  search.addEventListener("keydown", (e) => { if (e.key === "Escape") { search.value = ""; filter(); } });

  const open = (id) => {
    const row = rows.find((r) => r.tr.id === id);
    if (!row) return;
    if (row.tr.hidden) { search.value = ""; filter(); }
    row.details.open = true;
    row.tr.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  jump.addEventListener("change", () => {
    if (!jump.value) return;
    history.replaceState(null, "", `#${jump.value}`);
    open(jump.value);
    jump.value = "";
  });
  // A link to an entry (#log-2026-12-17-…) opens it.
  if (location.hash.startsWith("#log-")) open(decodeURIComponent(location.hash.slice(1)));

  expand.addEventListener("click", () => {
    const opening = expand.textContent === "Expand all";
    rows.filter((r) => !r.tr.hidden).forEach((r) => (r.details.open = opening));
    expand.textContent = opening ? "Collapse all" : "Expand all";
  });
});

// ---------------------------------------------------------------------------------------------
// Installable app (PWA) and staying up to date. sw.js saves pages for offline use (pages and data
// are always fetched fresh when online). Each build writes version.json with its git commit; this
// page knows the commit it was built from (<meta name="site-version">). When they differ, a newer
// version has been deployed: ask the visitor to reload. Checked on load, every 10 minutes, and when
// the tab or app comes back into view.
(() => {
  const meta = document.querySelector('meta[name="site-version"]');
  if (!meta) return;
  const current = meta.content;
  const status = document.querySelector(".version-status");
  const say = (text) => { if (status) status.textContent = text; };
  let registration = null;

  if ("serviceWorker" in navigator && location.protocol !== "file:") {
    navigator.serviceWorker.register(meta.dataset.sw).then((r) => { registration = r; }).catch((err) => console.warn("Service worker:", err));
  }

  const reload = async () => {
    try { await registration?.update(); } catch { /* offline: reload anyway */ }
    location.reload();
  };

  let dialog = null;
  const offer = (latest) => {
    if (!window.HTMLDialogElement) { say(`A newer version (${latest.commit}) is available. Reload the page to see it.`); return; }
    if (!dialog) {
      dialog = document.createElement("dialog");
      dialog.className = "update-dialog";
      dialog.setAttribute("aria-labelledby", "update-title");
      dialog.innerHTML = `
        <h2 id="update-title">This site has been updated</h2>
        <p class="update-text"></p>
        <p class="actions">
          <button type="button" class="button button-secondary" value="later">Later</button>
          <button type="button" class="button" value="reload">Reload now</button>
        </p>`;
      dialog.querySelector('[value="later"]').addEventListener("click", () => {
        sessionStorage.setItem("aarc-update-later", dialog.dataset.commit);   // don't ask again for this version in this tab
        dialog.close();
      });
      dialog.querySelector('[value="reload"]').addEventListener("click", reload);
      document.body.append(dialog);
    }
    dialog.dataset.commit = latest.commit;
    dialog.querySelector(".update-text").textContent =
      `A newer version was published ${latest.updated_central || ""}. Reload to see the latest pages, meetings and events.`;
    if (!dialog.open) dialog.showModal();
  };

  let checking = false;
  const check = async ({ manual = false } = {}) => {
    if (checking || (!manual && !navigator.onLine)) return;
    checking = true;
    try {
      const url = new URL(meta.dataset.check, location.href);
      url.searchParams.set("t", Date.now());   // past every cache, including GitHub's
      const r = await fetch(url, { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      const latest = await r.json();
      if (latest.commit === current) {
        say(`You have the latest version (checked ${new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}).`);
      } else {
        say(`A newer version (${latest.commit}, ${latest.updated_central}) is available.`);
        if (manual || sessionStorage.getItem("aarc-update-later") !== latest.commit) offer(latest);
      }
    } catch (err) {
      say("Couldn't check for a newer version (offline?).");
      if (manual) console.warn("Version check:", err);
    } finally {
      checking = false;
    }
  };

  check();
  setInterval(check, 10 * 60 * 1000);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") check(); });
  window.addEventListener("online", () => check());

  // About this site: "Check for updates" and "Reload the whole site" (forget the saved copy and the
  // service worker, then load everything from the server).
  const checkButton = document.querySelector(".js-check-update");
  if (checkButton) {
    checkButton.hidden = false;
    checkButton.addEventListener("click", () => { say("Checking…"); check({ manual: true }); });
  }
  const full = document.querySelector(".js-full-reload");
  if (full) {
    full.hidden = false;
    document.querySelector(".js-full-reload-note").hidden = false;
    full.addEventListener("click", async () => {
      full.disabled = true;
      full.textContent = "Reloading…";
      try {
        if ("serviceWorker" in navigator) await Promise.all((await navigator.serviceWorker.getRegistrations()).map((r) => r.unregister()));
        if ("caches" in window) await Promise.all((await caches.keys()).map((k) => caches.delete(k)));
      } finally {
        sessionStorage.removeItem("aarc-update-later");
        location.reload();
      }
    });
  }
})();
