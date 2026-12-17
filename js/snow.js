// Seasonal snowfall over the Jamzey St. pages (build.py: SNOW). The snowflake button turns it off and the
// choice is remembered. Nothing runs at all for people who ask for reduced motion.
(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const root = document.documentElement;
  const btn = document.querySelector(".snow-toggle");
  const KEY = "snow";
  let on = true;
  try { on = localStorage.getItem(KEY) !== "off"; } catch (e) {}

  const canvas = document.createElement("canvas");
  canvas.className = "snow" + (on ? "" : " off");
  canvas.setAttribute("aria-hidden", "true");
  document.body.append(canvas);
  const ctx = canvas.getContext("2d");

  let W = 0, H = 0, dpr = 1, raf = 0, last = 0, time = 0;
  let wind = 0, gust = 0, lastY = scrollY;
  const flakes = [];
  let dot = null, star = null;

  // Flakes are drawn from two pre-rendered sprites: a soft round flake and a six-armed crystal.
  // The halo colour comes from CSS (--snow-halo), so flakes stay visible on the light cream background too.
  const sprites = () => {
    const css = getComputedStyle(root);
    const snow = css.getPropertyValue("--snow").trim() || "#fff";
    const halo = css.getPropertyValue("--snow-halo").trim() || "rgba(70, 105, 150, .34)";
    const S = 64;
    dot = document.createElement("canvas"); dot.width = dot.height = S;
    let c = dot.getContext("2d");
    const g = c.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
    g.addColorStop(0, snow); g.addColorStop(.42, snow); g.addColorStop(.6, halo); g.addColorStop(1, "rgba(0,0,0,0)");
    c.fillStyle = g; c.fillRect(0, 0, S, S);

    star = document.createElement("canvas"); star.width = star.height = S;
    c = star.getContext("2d");
    c.translate(S / 2, S / 2);
    c.strokeStyle = snow; c.lineCap = "round"; c.lineWidth = 3.2;
    c.shadowColor = halo; c.shadowBlur = 6;
    for (let k = 0; k < 6; k++) {
      c.save(); c.rotate(k * Math.PI / 3);
      c.beginPath();
      c.moveTo(0, 0); c.lineTo(0, -24);
      c.moveTo(0, -11); c.lineTo(-7, -18); c.moveTo(0, -11); c.lineTo(7, -18);
      c.moveTo(0, -18); c.lineTo(-4, -22); c.moveTo(0, -18); c.lineTo(4, -22);
      c.stroke(); c.restore();
    }
  };

  const make = (anyY) => {
    const z = Math.random() ** 1.6;                       // depth: most flakes small and far, a few big and near
    const crystal = z > .72 && Math.random() < .45;
    return {
      x: Math.random() * W,
      y: anyY ? Math.random() * H : -20 - Math.random() * 60,
      z, crystal,
      r: crystal ? 9 + z * 9 : 2.2 + z * 6,
      vy: 22 + z * 58,
      amp: 8 + z * 22, freq: .4 + Math.random() * .8, phase: Math.random() * 6.28,
      rot: Math.random() * 6.28, spin: (Math.random() - .5) * 1.2,
      a: .45 + z * .55,
    };
  };

  const fit = () => {
    dpr = Math.min(devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const want = Math.round(Math.min(W < 720 ? 70 : 170, W * H / 8500));
    while (flakes.length < want) flakes.push(make(true));
    flakes.length = want;
  };

  const frame = now => {
    const dt = Math.min((now - (last || now)) / 1000, .05);
    last = now; time += dt;
    // a slow breeze that changes direction, plus gusts from moving the mouse
    gust *= Math.pow(.25, dt);
    wind += ((Math.sin(time * .13) * 14 + gust) - wind) * Math.min(dt * 2, 1);
    // scrolling moves near flakes more than far ones, for a sense of depth
    const dy = scrollY - lastY; lastY = scrollY;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    for (const f of flakes) {
      f.y += f.vy * dt - dy * (.1 + f.z * .35);
      f.x += wind * (.35 + f.z * .9) * dt;
      f.rot += f.spin * dt;
      if (f.y > H + 30) Object.assign(f, make(false));
      else if (f.y < -90) f.y = H + 20;
      if (f.x < -30) f.x += W + 60; else if (f.x > W + 30) f.x -= W + 60;
      const x = f.x + Math.sin(time * f.freq + f.phase) * f.amp, s = f.r * 2;
      ctx.globalAlpha = f.a;
      if (f.crystal) {
        ctx.save(); ctx.translate(x, f.y); ctx.rotate(f.rot);
        ctx.drawImage(star, -f.r, -f.r, s, s);
        ctx.restore();
      } else ctx.drawImage(dot, x - f.r, f.y - f.r, s, s);
    }
    ctx.globalAlpha = 1;
    raf = requestAnimationFrame(frame);
  };

  const start = () => { if (!raf && on && !document.hidden) { last = 0; lastY = scrollY; raf = requestAnimationFrame(frame); } };
  const stop = () => { cancelAnimationFrame(raf); raf = 0; };

  sprites(); fit(); start();

  let rt = 0;
  addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(fit, 150); });
  document.addEventListener("visibilitychange", () => document.hidden ? stop() : start());
  new MutationObserver(sprites).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  addEventListener("pointermove", e => {
    if (e.pointerType !== "mouse") return;
    gust = Math.max(-140, Math.min(140, gust + e.movementX * .6));
  }, { passive: true });

  const sync = () => {
    if (!btn) return;
    btn.setAttribute("aria-pressed", on);
    btn.title = on ? "Turn the snow off" : "Let it snow";
  };
  sync();
  let off = 0;
  btn?.addEventListener("click", () => {
    on = !on;
    try { localStorage.setItem(KEY, on ? "on" : "off"); } catch (e) {}
    canvas.classList.toggle("off", !on);
    clearTimeout(off);
    if (on) start(); else off = setTimeout(stop, 800);    // let it fade out before stopping
    sync();
  });
})();
