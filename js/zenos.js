// P_Zenos page: gate reveal, hero slideshow, windows, scroll reveals
(() => {
  const body = document.body;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  try { sessionStorage.removeItem("pz-nav"); } catch (e) {}

  // ---- the gate: drain the water ----
  let started = false;
  const begin = () => { if (started) return; started = true; body.classList.add("pz-ready"); startSlides(); };
  const gate = document.getElementById("pz-gate");
  if (!gate || still) { gate?.remove(); setTimeout(begin); }
  else {
    let drained = false;
    const drain = () => {
      if (drained) return;
      drained = true;
      gate.classList.remove("full", "intro");
      gate.classList.add("drain");
      setTimeout(begin, 380);
      setTimeout(() => gate.remove(), 1400);
    };
    // arrived through the gate: hold the title for a beat; a direct visit plays the intro first
    setTimeout(drain, gate.classList.contains("intro") ? 2300 : 380);
    gate.addEventListener("click", drain);
    addEventListener("keydown", drain, { once: true });
  }

  // ---- header ----
  const top = document.querySelector(".pz-top");
  const onScroll = () => top?.classList.toggle("scrolled", scrollY > 40);
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Stacked pictures count as visible, so loading="lazy" would fetch them all at once. These wait in data attributes
  // until they are next in line.
  const wake = img => {
    if (!img || !img.dataset.src) return;
    const s = img.previousElementSibling;
    if (s && s.matches("source")) s.srcset = s.dataset.srcset;
    img.src = img.dataset.src;
    img.removeAttribute("data-src");
  };

  // ---- hero slideshow ----
  const slides = [...document.querySelectorAll(".pz-slides img")];
  const dots = [...document.querySelectorAll(".pz-dots button")];
  const DUR = 6000;
  let cur = 0, timer = 0, turn = 0;
  function show(n) {
    cur = (n + slides.length) % slides.length;
    const next = slides[cur];
    if (next) {
      const mine = ++turn;
      const swap = () => {
        if (mine !== turn) return;
        slides.forEach(s => s.classList.remove("on"));
        void next.offsetWidth; next.classList.add("on");
        wake(slides[(cur + 1) % slides.length]);
      };
      wake(next);
      // on a slow connection the old slide stays until the new one is there
      if (next.complete && next.naturalWidth) swap();
      else Promise.race([next.decode().catch(() => {}), new Promise(r => setTimeout(r, 4000))]).then(swap);
    }
    dots.forEach((d, i) => { d.classList.remove("on"); d.classList.toggle("done", i < cur); d.setAttribute("aria-current", i === cur); });
    if (dots[cur]) { void dots[cur].offsetWidth; dots[cur].classList.add("on"); }
    clearTimeout(timer);
    if (!still && slides.length > 1) timer = setTimeout(() => show(cur + 1), DUR);
  }
  function startSlides() {
    if (!slides.length) return;
    document.documentElement.style.setProperty("--slide", DUR + "ms");
    slides[0].classList.remove("on");
    show(0);
  }
  dots.forEach((d, i) => d.addEventListener("click", () => show(i)));
  // the mouse is over the dots, or they have keyboard focus: any slide may be next. A tap only loads the slide it asks for.
  const dotBox = document.querySelector(".pz-dots");
  dotBox?.addEventListener("pointerover", e => { if (e.pointerType === "mouse") slides.forEach(wake); }, { passive: true });
  dotBox?.addEventListener("focusin", e => { if (e.target.matches(":focus-visible")) slides.forEach(wake); });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) clearTimeout(timer); else if (started) show(cur);
  });

  // ---- windows: tabs + picture switcher ----
  const tabs = [...document.querySelectorAll(".pz-tabs [role=tab]")];
  const select = t => tabs.forEach(x => {
    const on = x === t;
    x.setAttribute("aria-selected", on);
    x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute("aria-controls")).hidden = !on;
  });
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => select(t));
    t.addEventListener("keydown", e => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      e.preventDefault();
      const n = tabs[(i + d + tabs.length) % tabs.length];
      select(n); n.focus();
    });
  });
  const pad = n => String(n).padStart(2, "0");
  document.querySelectorAll(".pz-window").forEach(w => {
    const view = w.querySelector(".pz-view"), count = w.querySelector(".pz-count");
    const thumbs = [...w.querySelectorAll(".pz-thumbs button")];
    thumbs.forEach((b, i) => b.addEventListener("click", () => {
      thumbs.forEach(x => x.setAttribute("aria-pressed", x === b));
      const old = view.querySelector("picture") || view.querySelector("img"), next = old.cloneNode(true);
      const img = next.querySelector("img") || next, light = next.querySelector("source");
      if (light) { if (b.dataset.avif) light.srcset = b.dataset.avif; else light.remove(); }
      img.loading = "eager";
      img.src = b.dataset.full;
      img.alt = b.querySelector("img").alt;
      old.replaceWith(next);
      if (count) count.textContent = `${pad(i + 1)} / ${pad(thumbs.length)}`;
    }));
  });

  // ---- "coming soon" video window: slow slideshow behind the message ----
  const soon = [...document.querySelectorAll(".pz-soon .pz-view img")];
  if (soon.length > 1 && !still) {
    let k = 0, turn = 0;
    const next = () => { soon[k].classList.remove("on"); k = (k + 1) % soon.length; wake(soon[k]); soon[k].classList.add("on"); wake(soon[(k + 1) % soon.length]); };
    const run = on => { clearInterval(turn); if (on) { wake(soon[(k + 1) % soon.length]); turn = setInterval(next, 3200); } };
    // it only plays, and only loads, while it is near the screen
    if ("IntersectionObserver" in window) new IntersectionObserver(([e]) => run(e.isIntersecting), { rootMargin: "300px" }).observe(soon[0].closest(".pz-view"));
    else run(true);
  }

  // ---- reveal sections as they scroll in ----
  const items = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !still) {
    const io = new IntersectionObserver(es => es.forEach(en => {
      if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
    }), { threshold: .12 });
    items.forEach(n => io.observe(n));
  } else items.forEach(n => n.classList.add("in"));
})();
