const nav = document.querySelector(".nav"), menuBtn = document.querySelector(".menu-btn");
menuBtn?.addEventListener("click", () => {
  menuBtn.setAttribute("aria-expanded", nav.classList.toggle("open"));
});
nav?.addEventListener("click", e => {
  if (e.target.closest("a")) { nav.classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); }
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && nav?.classList.contains("open")) { nav.classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); menuBtn.focus(); }
});

// True once the browser has picked an AVIF for any picture on the page, so scripts can ask for the lighter file too
const avif = () => [...document.querySelectorAll("picture img")].some(i => /\.avif/.test(i.currentSrc));

// Video pictures load only when they get near the viewport
const thumbs = document.querySelectorAll(".yt"), films = document.querySelectorAll("video[data-poster]");
const loadThumb = el => {
  if (el.dataset.poster) el.poster = el.dataset.avif && avif() ? el.dataset.avif : el.dataset.poster;
  else el.style.backgroundImage = `url(https://i.ytimg.com/vi/${el.dataset.id}/hqdefault.jpg)`;
};
if ("IntersectionObserver" in window) {
  const io = new IntersectionObserver(es => es.forEach(en => {
    if (en.isIntersecting) { loadThumb(en.target); io.unobserve(en.target); }
  }), { rootMargin: "300px" });
  [...thumbs, ...films].forEach(b => io.observe(b));
} else [...thumbs, ...films].forEach(loadThumb);
thumbs.forEach(btn => {
  btn.addEventListener("click", () => {
    const frame = document.createElement("div");
    frame.className = "yt-frame";
    const f = document.createElement("iframe");
    f.src = `https://www.youtube-nocookie.com/embed/${btn.dataset.id}?autoplay=1&rel=0`;
    f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    f.allowFullscreen = true;
    f.title = btn.getAttribute("aria-label");
    frame.append(f);
    btn.replaceWith(frame);
  }, { once: true });
});

const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Looping decorations hold still while they are off screen (.rest in style.css): some of them repaint on every frame
if (!still && "IntersectionObserver" in window) {
  const io = new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle("rest", !e.isIntersecting)), { rootMargin: "120px" });
  document.querySelectorAll(".hero, .p-hero, .hero h1 em, h2 em, .yt .play").forEach(el => io.observe(el));
}

const lb = document.querySelector("dialog.lightbox");
if (lb) {
  const shots = [...document.querySelectorAll(".gallery button")];
  const img = lb.querySelector("img"), cap = lb.querySelector("p"), count = lb.querySelector(".lb-count");
  const pad = n => String(n).padStart(2, "0");
  let i = 0, swap = 0, light = false;
  const url = b => light && b.dataset.avif || b.dataset.full;
  const set = () => {
    light = light || avif();
    img.src = url(shots[i]);
    img.alt = cap.textContent = shots[i].querySelector("img").alt;
    if (count) count.textContent = `${pad(i + 1)} / ${pad(shots.length)}`;
    new Image().src = url(shots[(i + 1) % shots.length]);   // the next shot is ready before it's asked for
  };
  const show = (n, fade) => {
    i = (n + shots.length) % shots.length;
    clearTimeout(swap);
    if (!fade || still) { img.classList.remove("swap"); return set(); }
    img.classList.add("swap");
    swap = setTimeout(() => {
      set();
      const done = () => img.classList.remove("swap");
      img.complete ? done() : (img.onload = img.onerror = done);
    }, 160);
  };
  shots.forEach((b, n) => b.addEventListener("click", () => { show(n); lb.showModal(); }));
  lb.querySelector(".lb-prev").onclick = () => show(i - 1, true);
  lb.querySelector(".lb-next").onclick = () => show(i + 1, true);
  lb.querySelector(".lb-close").onclick = () => lb.close();
  lb.addEventListener("click", e => { if (e.target === lb) lb.close(); });
  document.addEventListener("keydown", e => {
    if (!lb.open) return;
    if (e.key === "ArrowLeft") show(i - 1, true);
    if (e.key === "ArrowRight") show(i + 1, true);
  });
  // swipe between shots on touch screens
  let x0 = null;
  lb.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
  lb.addEventListener("touchend", e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    x0 = null;
    if (Math.abs(dx) > 50) show(i + (dx < 0 ? 1 : -1), true);
  });
}

// Header shadow, the reading-progress bar and the back-to-top button
(() => {
  const top = document.querySelector(".top"), bar = document.querySelector(".progress"), up = document.querySelector(".to-top");
  if (!top && !bar && !up) return;
  let queued = false, max = 0;
  const measure = () => { max = document.documentElement.scrollHeight - innerHeight; };   // once per layout change, not on every scroll
  const update = () => {
    queued = false;
    const y = scrollY;
    top?.classList.toggle("scrolled", y > 8);
    bar?.style.setProperty("--p", max > 0 ? Math.min(y / max, 1).toFixed(4) : 0);
    up?.classList.toggle("show", y > innerHeight * 1.2);
  };
  addEventListener("scroll", () => { if (!queued) { queued = true; requestAnimationFrame(update); } }, { passive: true });
  addEventListener("resize", () => { measure(); update(); });
  new ResizeObserver(measure).observe(document.body);
  measure(); update();
  up?.addEventListener("click", () => {
    scrollTo({ top: 0, behavior: still ? "auto" : "smooth" });
    document.querySelector(".top .brand")?.focus({ preventScroll: true });
  });
})();

// Sections rise into view as they scroll in. Content is only hidden once this script runs (html.js).
(() => {
  const items = document.querySelectorAll("[data-anim]");
  items.forEach(el => {
    if (el.dataset.anim === "stagger") [...el.children].forEach((c, n) => c.style.setProperty("--i", Math.min(n, 8)));
  });
  if (!("IntersectionObserver" in window)) return items.forEach(el => el.classList.add("in"));
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }), { rootMargin: "0px 0px -6% 0px" });
  items.forEach(el => io.observe(el));
})();

// The hero strip of assets drifts on its own, and follows your hand when you drag it, swipe it, or scroll it
// sideways on a trackpad. A quick flick keeps it gliding, then the drift picks up again.
(() => {
  const reel = document.querySelector(".reel"), track = reel?.querySelector(".reel-track");
  if (!track) return;
  reel.classList.add("live");
  const SPEED = still ? 0 : 38;                     // idle drift, pixels per second
  let x = 0, v = 0, loop = 0, raf = 0, last = 0, held = false, hover = false, seen = true;
  let id = null, px = 0, pt = 0, moved = 0;

  // the track holds the assets twice; one copy's width is the distance after which it repeats seamlessly
  const measure = () => { loop = (track.scrollWidth + (parseFloat(getComputedStyle(track).columnGap) || 0)) / 2; };
  const place = () => {
    if (loop > 0) { x %= loop; if (x > 0) x -= loop; }
    track.style.transform = `translate3d(${x.toFixed(2)}px, 0, 0)`;
  };
  const frame = now => {
    const dt = Math.min((now - (last || now)) / 1000, .05);
    last = now;
    if (!held) {
      if (Math.abs(v) > 8) { x += v * dt; v *= Math.pow(.04, dt); }
      else { v = 0; if (!hover) x -= SPEED * dt; }
    }
    place();
    raf = seen && !document.hidden && (SPEED || held || v) ? requestAnimationFrame(frame) : 0;
  };
  const run = () => { if (!raf && seen && !document.hidden) { last = 0; raf = requestAnimationFrame(frame); } };

  reel.addEventListener("pointerdown", e => {
    if (e.button !== 0) return;
    held = true; id = e.pointerId; px = e.clientX; pt = e.timeStamp; moved = 0; v = 0;
    run();
  });
  reel.addEventListener("pointermove", e => {
    if (!held || e.pointerId !== id) return;
    const dx = e.clientX - px, dt = Math.max(e.timeStamp - pt, 1) / 1000;
    px = e.clientX; pt = e.timeStamp;
    x += dx; moved += Math.abs(dx);
    v = v * .25 + (dx / dt) * .75;
    if (moved > 6 && !reel.classList.contains("dragging")) {
      reel.classList.add("dragging");
      try { reel.setPointerCapture(id); } catch (err) {}
    }
    place();
  });
  const release = e => {
    if (!held || e.pointerId !== id) return;
    held = false;
    if (e.timeStamp - pt > 90) v = 0;              // stopped before letting go: no glide
    v = Math.max(-2600, Math.min(2600, v));
    reel.classList.remove("dragging");
    run();
  };
  reel.addEventListener("pointerup", release);
  reel.addEventListener("pointercancel", release);
  // a drag is not a click: don't open the asset you happened to let go over
  reel.addEventListener("click", e => { if (moved > 6) { e.preventDefault(); e.stopPropagation(); } }, true);

  reel.addEventListener("wheel", e => {
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.shiftKey ? e.deltaY : 0;
    if (!d) return;                                 // plain vertical scrolling still scrolls the page
    e.preventDefault();
    x -= d; v = 0; place(); run();
  }, { passive: false });

  reel.addEventListener("pointerenter", e => { if (e.pointerType === "mouse") hover = true; });
  reel.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") hover = false; });
  // keyboard: bring the focused asset to the middle and hold still while it has focus.
  // A mouse press or tap also focuses the link; moving it then would pull the card out from
  // under the pointer and the browser would drop the click, so only Tab focus re-centres.
  const keyFocus = el => { try { return el.matches(":focus-visible"); } catch (err) { return true; } };
  reel.addEventListener("focusin", e => {
    hover = true;
    const it = e.target.closest(".reel-item");
    if (it && !held && keyFocus(e.target)) { x = reel.clientWidth / 2 - (it.offsetLeft + it.offsetWidth / 2); v = 0; place(); }
  });
  reel.addEventListener("focusout", () => { hover = false; });
  reel.addEventListener("scroll", () => { reel.scrollLeft = 0; });   // focus must not scroll the clipped box

  measure(); place();
  new ResizeObserver(() => { measure(); place(); }).observe(track);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([en]) => { seen = en.isIntersecting; seen ? run() : (cancelAnimationFrame(raf), raf = 0); }).observe(reel);
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) run(); });
  run();
})();

// Cards and the product shot tilt toward the mouse; feature cards follow it with a soft light
(() => {
  if (still || !matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  document.querySelectorAll(".card, .tilt").forEach(el => {
    let raf = 0, ev = null;
    el.addEventListener("pointermove", e => {
      ev = e;
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const r = el.getBoundingClientRect(), max = r.width > 700 ? 2.5 : 6;
        const px = (ev.clientX - r.left) / r.width, py = (ev.clientY - r.top) / r.height;
        el.classList.add("tilting");
        el.style.setProperty("--ry", `${((px - .5) * max * 2).toFixed(2)}deg`);
        el.style.setProperty("--rx", `${((.5 - py) * max * 2).toFixed(2)}deg`);
        el.style.setProperty("--mx", `${(px * 100).toFixed(1)}%`);
        el.style.setProperty("--my", `${(py * 100).toFixed(1)}%`);
      });
    });
    el.addEventListener("pointerleave", () => {
      cancelAnimationFrame(raf); raf = 0;
      el.classList.remove("tilting");
      el.style.setProperty("--rx", "0deg"); el.style.setProperty("--ry", "0deg");
    });
  });
  document.querySelectorAll(".feature").forEach(el => el.addEventListener("pointermove", e => {
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - r.left}px`);
    el.style.setProperty("--my", `${e.clientY - r.top}px`);
  }));
})();

// Highlight where you are: the header links on the homepage, the in-page bar on asset pages
(() => {
  if (!("IntersectionObserver" in window)) return;
  const here = p => p.replace(/index\.html$/, "");
  const links = [...document.querySelectorAll(".top .nav a[href*='#'], .p-nav a[href^='#']")]
    .filter(a => here(new URL(a.href).pathname) === here(location.pathname));
  const map = new Map();
  links.forEach(a => {
    const sec = document.getElementById(new URL(a.href).hash.slice(1));
    if (sec) map.set(sec, a);
  });
  if (!map.size) return;
  const seen = new Set();
  const io = new IntersectionObserver(es => {
    es.forEach(e => e.isIntersecting ? seen.add(e.target) : seen.delete(e.target));
    const cur = [...map.keys()].find(s => seen.has(s));
    map.forEach((a, s) => s === cur ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
  }, { rootMargin: "-40% 0px -55% 0px" });
  map.forEach((_, s) => io.observe(s));
})();

(() => {
  const btn = document.querySelector(".theme-toggle");
  if (!btn) return;
  const root = document.documentElement;
  const meta = document.querySelector('meta[name="theme-color"]');
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  const sync = () => {
    const dark = root.dataset.theme === "dark";
    btn.setAttribute("aria-pressed", dark);
    btn.title = dark ? "Switch to light mode" : "Switch to night mode";
    if (meta) meta.content = dark ? "#141312" : "#E9E7DA";
  };
  const apply = dark => {
    if (dark) root.dataset.theme = "dark"; else delete root.dataset.theme;
    try { localStorage.setItem("theme", dark ? "dark" : "light"); } catch (e) {}
    sync();
  };
  sync();

  btn.addEventListener("click", () => {
    const dark = root.dataset.theme !== "dark";
    if (still.matches) return apply(dark);
    if (!document.startViewTransition) {
      root.classList.add("theme-fade");
      apply(dark);
      setTimeout(() => root.classList.remove("theme-fade"), 500);
      return;
    }
    const r = btn.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const end = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    document.startViewTransition(() => apply(dark)).ready.then(() => {
      root.animate({ clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${end}px at ${x}px ${y}px)`] },
        { duration: 700, easing: "cubic-bezier(.65, 0, .35, 1)", pseudoElement: "::view-transition-new(root)" });
    });
  });
})();
