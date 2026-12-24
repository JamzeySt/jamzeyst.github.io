// Model viewer. It plays views that were rendered beforehand: no mesh and no texture map is ever sent to the browser,
// so there is no model here to extract. A .pack file is one row of pictures (see README, "Model viewer").
(() => {
  const root = document.querySelector(".viewer");
  if (!root) return;
  const models = JSON.parse(root.querySelector("script[type='application/json']").textContent);
  const YAWS = 48, ROWS = 5, HOME = 2, STEPS = 24, W = 1600, H = 900;
  const $ = s => root.querySelector(s);
  const stage = $(".v-stage"), canvas = $("canvas"), ctx = canvas.getContext("2d"), poster = $(".v-poster"), hint = $(".v-hint");
  const bar = $(".v-load"), slider = $(".v-apart input"), tabs = [...root.querySelectorAll(".v-tab")];
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, touch = matchMedia("(pointer: coarse)").matches;
  const mod = (a, n) => ((a % n) + n) % n, clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  if (touch) hint.textContent = hint.dataset.text = "Drag to turn · pinch to zoom";

  let drawn = "";                                                     // what the canvas shows, so an unchanged picture is not drawn again
  let cur = -1, yaw = 0, row = HOME, apart = 0, zoom = 1, px = .5, py = .5, vel = 0, raf = 0, last = 0, run = 0, wanted = "", shown = "", live = false, aim = null;

  // ---- files: compressed pictures stay in memory, only the last few are kept decoded (phones run out of memory otherwise)
  const packs = new Map(), jobs = new Map(), bitmaps = new Map();
  const key = (m, part) => `${m}/${part}`;
  const load = (m, part) => {
    const k = key(m, part);
    if (!jobs.has(k)) jobs.set(k, fetch(models[m].files[part]).then(r => {
      if (!r.ok) throw new Error(`${r.status} ${part}`);
      return r.arrayBuffer();
    }).then(buf => {
      const v = new DataView(buf), n = v.getUint32(4, true), out = [];
      if (v.getUint32(0) !== 0x4A535631) throw new Error("not a view pack");
      for (let i = 0, at = 8 + n * 4; i < n; i++) { const s = v.getUint32(8 + i * 4, true); out.push(new Blob([new Uint8Array(buf, at, s)], { type: "image/webp" })); at += s; }
      packs.set(k, out);
      return out;
    }).catch(e => { jobs.delete(k); throw e; }));
    return jobs.get(k);
  };
  const big = () => zoom > 1 || canvas.width > 1000;
  const bitmap = async (m, part, i) => {
    const full = big(), id = `${key(m, part)}/${i}/${full ? 1 : 0}`;
    let b = bitmaps.get(id);
    if (b) { bitmaps.delete(id); bitmaps.set(id, b); return b; }
    const blob = packs.get(key(m, part))?.[i];
    if (!blob) return null;
    b = await (full ? createImageBitmap(blob) : createImageBitmap(blob, { resizeWidth: 960, resizeHeight: 540, resizeQuality: "high" }));
    if (bitmaps.has(id)) { b.close(); return bitmaps.get(id); }
    bitmaps.set(id, b);
    const max = touch ? 12 : 28;
    for (const [k, old] of bitmaps) { if (bitmaps.size <= max) break; if (k !== shown && k !== id) { bitmaps.delete(k); old.close(); } }
    return b;
  };

  // ---- drawing
  const view = () => {
    if (apart >= .5) return ["apart", Math.round(apart)];
    let r = Math.round(row);
    if (!packs.has(key(cur, `r${r}`))) r = HOME;                    // that height is still loading
    return [`r${r}`, mod(Math.round(yaw), YAWS)];
  };
  const draw = async () => {
    const [part, i] = view(), m = cur, want = `${key(m, part)}/${i}`;
    wanted = want;
    const b = await bitmap(m, part, i).catch(() => null);
    if (!b || wanted !== want || m !== cur) return;
    shown = `${want}/${b.width === W ? 1 : 0}`;
    const cw = canvas.width, ch = canvas.height, w = b.width / zoom, h = b.height / zoom;
    const now = `${shown}/${cw}/${zoom}/${px}/${py}`;
    if (live && now === drawn) return;
    drawn = now;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(b, (b.width - w) * px, (b.height - h) * py, w, h, 0, 0, cw, ch);
    if (!live) { live = true; root.classList.add("live"); }
  };
  const size = () => {
    const w = Math.min(W, Math.round(stage.clientWidth * Math.min(devicePixelRatio || 1, 2)));
    if (w && w !== canvas.width) { canvas.width = w; canvas.height = Math.round(w * H / W); if (cur >= 0) draw(); }
  };
  new ResizeObserver(size).observe(stage);

  // ---- motion
  const frame = now => {
    const dt = Math.min((now - (last || now)) / 1000, .05);
    last = now;
    yaw += vel * dt; vel *= Math.pow(.03, dt);
    draw();
    raf = Math.abs(vel) > 1.5 ? requestAnimationFrame(frame) : 0;
  };
  const glide = () => { if (!raf && !calm) { last = 0; raf = requestAnimationFrame(frame); } };
  const stop = () => { aim = null; vel = 0; run++; cancelAnimationFrame(raf); raf = 0; };
  // eases several values to their goals; a newer animation or a drag cancels it
  const ease = (goal, ms) => {
    stop();
    const id = run, from = { yaw, row, apart }, t0 = performance.now();
    const put = k => { if ("yaw" in goal) yaw = from.yaw + (goal.yaw - from.yaw) * k; if ("row" in goal) row = from.row + (goal.row - from.row) * k; if ("apart" in goal) { apart = from.apart + (goal.apart - from.apart) * k; slider.value = apart; } };
    if (calm || ms <= 0) { put(1); draw(); return Promise.resolve(true); }
    return new Promise(done => {
      const tick = now => {
        if (id !== run) return done(false);
        const t = clamp((now - t0) / ms, 0, 1);
        put(t * t * (3 - 2 * t)); draw();
        t < 1 ? requestAnimationFrame(tick) : done(true);
      };
      requestAnimationFrame(tick);
    });
  };
  const home = () => Math.round(yaw / YAWS) * YAWS;                   // nearest full turn, so it goes the short way round
  const setZoom = (z, x = .5, y = .5) => {
    z = clamp(z, 1, 3);
    if (z === 1) { px = py = .5; } else if (zoom === 1) { px = x; py = y; }
    zoom = z;
    root.classList.toggle("zoomed", z > 1);
    $("[data-do='out']").disabled = z === 1; $("[data-do='in']").disabled = z === 3;
    hint.textContent = z > 1 ? "Drag to move around the picture" : hint.dataset.text;
    draw();
  };
  const turn = (dy, dr) => {
    if (apart >= .5) return ease({ apart: 0 }, 350);
    // quick or held key presses add up instead of cancelling each other
    const from = aim || { yaw: Math.round(yaw), row: Math.round(row) }, to = { yaw: from.yaw + dy, row: clamp(from.row + dr, 0, ROWS - 1) };
    const turned = ease(to, dr ? 160 : 120);
    aim = to;
    turned.then(ok => { if (ok) aim = null; });
  };
  const strip = async to => {
    try { await load(cur, "apart"); } catch (e) { return; }
    if (apart < .5 && (mod(Math.round(yaw), YAWS) || Math.round(row) !== HOME)) { if (!await ease({ yaw: home(), row: HOME }, 380)) return; }
    ease({ apart: to }, Math.abs(to - apart) * 42);
  };

  // ---- pointer: one finger or the mouse turns the model, two fingers zoom
  const fingers = new Map();
  let sx = 0, sy = 0, st = 0, pinch = 0, far = 0;
  const gap = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  stage.addEventListener("pointerdown", e => {
    if (e.button || cur < 0 || e.target.closest("button")) return;
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    try { stage.setPointerCapture(e.pointerId); } catch (err) {}
    stop(); yaw = Math.round(yaw); row = Math.round(row);
    sx = e.clientX; sy = e.clientY; st = e.timeStamp;
    if (fingers.size === 2) pinch = gap() / zoom;
    far = 0;
    root.classList.add("held");
  });
  stage.addEventListener("pointermove", e => {
    if (!fingers.has(e.pointerId)) return;
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (fingers.size === 2) return setZoom(gap() / pinch);
    const dx = e.clientX - sx, dy = e.clientY - sy, w = stage.clientWidth, h = stage.clientHeight, dt = Math.max(e.timeStamp - st, 1) / 1000;
    sx = e.clientX; sy = e.clientY; st = e.timeStamp;
    if (zoom > 1) { px = clamp(px - dx / w / (zoom - 1), 0, 1); py = clamp(py - dy / h / (zoom - 1), 0, 1); return draw(); }
    far += Math.abs(dx) + Math.abs(dy);
    if (apart >= .5) { if (far > 10) ease({ apart: 0 }, 350); return; }   // a drag puts it back together, a click does not
    const step = dx / w * YAWS * .8;
    yaw += step; vel = vel * .3 + step / dt * .7;
    row = clamp(row + dy / h * ROWS * 1.1, 0, ROWS - 1);
    draw();
  });
  const up = e => {
    if (!fingers.delete(e.pointerId)) return;
    if (fingers.size) { const f = [...fingers.values()][0]; sx = f.x; sy = f.y; return; }
    root.classList.remove("held");
    if (e.timeStamp - st > 80 || zoom > 1) vel = 0;
    vel = clamp(vel, -90, 90);
    if (vel && apart < .5) glide();
  };
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(t => stage.addEventListener(t, up));
  stage.addEventListener("dblclick", e => {
    if (e.target.closest("button")) return;
    const r = stage.getBoundingClientRect();
    setZoom(zoom > 1 ? 1 : 2, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
  });
  stage.addEventListener("keydown", e => {
    if (e.target !== stage || e.ctrlKey || e.metaKey || e.altKey) return;
    const act = { ArrowLeft: () => turn(-1, 0), ArrowRight: () => turn(1, 0), ArrowUp: () => turn(0, -1), ArrowDown: () => turn(0, 1),
      "+": () => setZoom(zoom + .5), "=": () => setZoom(zoom + .5), "-": () => setZoom(zoom - .5), Home: () => reset() }[e.key];
    if (act) { e.preventDefault(); act(); }
  });
  // keeps the pictures from being saved or dragged off by accident; the real protection is that the model is not here
  ["contextmenu", "dragstart", "selectstart"].forEach(t => root.addEventListener(t, e => e.preventDefault()));

  const reset = () => { setZoom(1); ease({ yaw: home(), row: HOME, apart: 0 }, 400); };
  const doing = { left: () => turn(-3, 0), right: () => turn(3, 0), up: () => turn(0, -1), down: () => turn(0, 1),
    in: () => setZoom(zoom + .5), out: () => setZoom(zoom - .5), reset };
  root.querySelectorAll("[data-do]").forEach(b => b.addEventListener("click", () => cur >= 0 && doing[b.dataset.do]()));
  slider.max = STEPS - 1;
  slider.addEventListener("input", async () => {
    const to = +slider.value;
    if (cur < 0) return;
    if (zoom > 1) setZoom(1);
    if (apart >= .5 && packs.has(key(cur, "apart"))) { stop(); apart = to; draw(); } else strip(to);
  });
  $(".v-apart button").addEventListener("click", () => { if (cur < 0) return; if (zoom > 1) setZoom(1); strip(apart < STEPS / 2 ? STEPS - 1 : 0); });

  // ---- choosing a model: the level row first. The other heights and the take-apart strip are five times as much data, so they
  // follow as soon as someone shows interest in the viewer: pointing at it, touching it, tabbing to it, or stopping to look.
  let interest = false, keen = () => {};
  const interested = new Promise(done => { keen = () => { interest = true; clearTimeout(dwell); done(); }; });
  let dwell = 0;
  root.addEventListener("pointerdown", () => keen(), { passive: true });
  root.addEventListener("focusin", () => keen());
  root.addEventListener("pointerenter", e => { if (!interest && e.pointerType === "mouse") { clearTimeout(dwell); dwell = setTimeout(keen, 150); } });
  root.addEventListener("pointerleave", e => { if (!interest && e.pointerType === "mouse") clearTimeout(dwell); });
  if (touch && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(([e]) => {                    // no pointer to go by: most of the picture on screen for a moment
      if (interest) return io.disconnect();
      clearTimeout(dwell);
      if (e.intersectionRatio >= .6) dwell = setTimeout(keen, 900);
    }, { threshold: [0, .6] });
    io.observe(stage);
  }
  const pick = async m => {
    if (m === cur && !root.classList.contains("failed")) return;
    stop(); cur = m; live = false; yaw = 0; row = HOME; apart = 0; slider.value = 0; setZoom(1);
    bitmaps.forEach(b => b.close()); bitmaps.clear(); shown = "";
    const d = models[m];
    tabs.forEach((t, i) => t.setAttribute("aria-pressed", i === m));
    root.classList.remove("live", "failed"); root.classList.add("busy");
    poster.src = d.poster; poster.alt = d.alt;
    stage.setAttribute("aria-label", `${d.name}. Drag, or use the arrow keys, to turn it.`);
    $(".v-name").textContent = d.name; $(".v-about").textContent = d.about;
    $(".v-facts").replaceChildren(...d.facts.map(([k, v]) => { const x = document.createElement("div"), a = document.createElement("dt"), b = document.createElement("dd"); a.textContent = k; b.textContent = v; x.append(a, b); return x; }));
    try {
      bar.style.setProperty("--p", .08);
      await load(m, `r${HOME}`);
      if (m !== cur) return;
      size(); draw();
      if (!interest) { root.classList.remove("busy"); await interested; if (m !== cur) return; root.classList.add("busy"); }
      const rest = ["r3", "r1", "apart", "r4", "r0"];
      for (let i = 0; i < rest.length; i++) { bar.style.setProperty("--p", (i + 1) / (rest.length + 1)); await load(m, rest[i]); if (m !== cur) return; }
    } catch (e) { if (m === cur && !live) root.classList.add("failed"); }
    if (m === cur) root.classList.remove("busy");
  };
  tabs.forEach((t, i) => t.addEventListener("click", () => pick(i)));

  // nothing is downloaded until the viewer is close to the screen
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); if (cur < 0) pick(0); } }, { rootMargin: "200px" });
    io.observe(root);
  } else pick(0);
})();
