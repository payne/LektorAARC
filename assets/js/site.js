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
