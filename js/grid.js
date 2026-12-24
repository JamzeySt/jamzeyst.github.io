// The isometric grid behind the page heads. It bends and lights up around the mouse. Only the patch around the mouse is
// redrawn; the rest comes from a copy of the resting grid.
(() => {
  const STEP = 32, SLOPE = Math.tan(Math.PI / 6);
  const SIGMA = 80, PUSH = 28, GLOW = 150;
  const HALF = STEP / 2 / SLOPE;
  const REACH = SIGMA * 3, PATCH = REACH + PUSH + 4;      // how far the bend reaches, and the patch that holds it
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.querySelectorAll(".hero, .p-hero").forEach(host => {
    const canvas = document.createElement("canvas");
    canvas.className = "grid-canvas";
    canvas.setAttribute("aria-hidden", "true");
    host.prepend(canvas);
    host.classList.add("live-grid");
    const ctx = canvas.getContext("2d");
    const fade = host.classList.contains("hero");
    let W = 0, H = 0, dpr = 1;
    const target = { x: 0, y: 0, s: 0 }, cur = { x: 0, y: 0, s: 0 };
    let raf = 0, rest = null, dirty = null;               // the resting grid, and the patch drawn last (in canvas pixels)
    let lineColor = "";
    const readColor = () => {
      lineColor = getComputedStyle(document.documentElement).getPropertyValue("--grid-line").trim() || "rgba(22, 21, 20, .08)";
    };
    readColor();
    new MutationObserver(() => { readColor(); reset(); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

    const warp = (x, y) => {
      const dx = x - cur.x, dy = y - cur.y, r = Math.hypot(dx, dy);
      if (r < .01 || r > REACH) return [x, y];
      const k = PUSH * cur.s * Math.exp(-(r * r) / (SIGMA * SIGMA)) / r;
      return [x + dx * k, y + dy * k];
    };

    // the whole grid at rest
    const straight = c => {
      c.beginPath();
      for (const dir of [1, -1]) {
        const lo = dir > 0 ? -SLOPE * W : 0, hi = dir > 0 ? H : H + SLOPE * W;
        for (let b = Math.floor(lo / STEP) * STEP; b <= hi; b += STEP) { c.moveTo(0, b); c.lineTo(W, dir * SLOPE * W + b); }
      }
    };
    // the lines that come within reach of the mouse, bent; `reach` limits which ones
    const bent = reach => {
      const x0 = Math.max(0, Math.floor((cur.x - PATCH) / 5 - 1) * 5), x1 = Math.min(W, cur.x + PATCH + 5);
      ctx.beginPath();
      for (const dir of [1, -1]) {
        const mid = cur.y - dir * SLOPE * cur.x, span = reach * Math.hypot(1, SLOPE);
        const lo = Math.max(dir > 0 ? -SLOPE * W : 0, mid - span), hi = Math.min(dir > 0 ? H : H + SLOPE * W, mid + span);
        for (let c = Math.floor(lo / STEP) * STEP; c <= hi; c += STEP) {
          for (let x = x0; ; x += 5) {
            const xx = Math.min(x, W), [px, py] = warp(xx, dir * SLOPE * xx + c);
            x === x0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
            if (x >= x1) break;
          }
        }
      }
    };
    // clears the middle of the grid behind the homepage title
    const soften = c => {
      c.save();
      c.globalCompositeOperation = "destination-out";
      c.translate(W / 2, H / 2);
      c.scale(W * .5, H * .6);
      const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
      g.addColorStop(0, "rgba(0,0,0,1)");
      g.addColorStop(.6, "rgba(0,0,0,.85)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g;
      c.fillRect(-1, -1, 2, 2);
      c.restore();
    };
    const drawRest = c => {
      c.setTransform(dpr, 0, 0, dpr, 0, 0);
      c.clearRect(0, 0, W, H);
      c.lineWidth = 1;
      c.strokeStyle = lineColor;
      straight(c);
      c.stroke();
      if (fade) soften(c);
    };
    const restore = () => {
      if (!dirty) return;
      const [x, y, w, h] = dirty;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(x, y, w, h);
      if (w && h) ctx.drawImage(rest, x, y, w, h, x, y, w, h);
      dirty = null;
    };

    const draw = () => {
      if (W < 1 || H < 1) return;
      if (!rest) {                                        // made when the mouse first comes near, so touch screens never pay for it
        rest = document.createElement("canvas");
        rest.width = canvas.width; rest.height = canvas.height;
        drawRest(rest.getContext("2d"));
      }
      restore();
      if (cur.s <= .001) return;
      const x0 = Math.max(0, Math.floor((cur.x - PATCH) * dpr)), y0 = Math.max(0, Math.floor((cur.y - PATCH) * dpr));
      const x1 = Math.min(canvas.width, Math.ceil((cur.x + PATCH) * dpr)), y1 = Math.min(canvas.height, Math.ceil((cur.y + PATCH) * dpr));
      if (x1 <= x0 || y1 <= y0) return;
      dirty = [x0, y0, x1 - x0, y1 - y0];
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.beginPath();
      ctx.rect(...dirty);
      ctx.clip();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      ctx.lineWidth = 1;
      ctx.strokeStyle = lineColor;
      bent(PATCH * 1.5);                                  // far enough to fill the corners of the patch
      ctx.stroke();
      if (fade) soften(ctx);
      const g = ctx.createRadialGradient(cur.x, cur.y, 0, cur.x, cur.y, GLOW);
      g.addColorStop(0, `rgba(226, 94, 34, ${.9 * cur.s})`);
      g.addColorStop(1, "rgba(226, 94, 34, 0)");
      ctx.strokeStyle = g;
      ctx.lineWidth = 1.6;
      bent(GLOW + PUSH);
      ctx.stroke();
      ctx.fillStyle = "#E25E22";
      const k0 = Math.floor((cur.x - GLOW) / HALF), k1 = Math.ceil((cur.x + GLOW) / HALF);
      const m0 = Math.floor((cur.y - GLOW) / (STEP / 2)), m1 = Math.ceil((cur.y + GLOW) / (STEP / 2));
      for (let k = k0; k <= k1; k++) {
        for (let m = m0; m <= m1; m++) {
          if ((k + m) & 1) continue;
          const x = k * HALF, y = m * STEP / 2;
          const t = 1 - Math.hypot(x - cur.x, y - cur.y) / GLOW;
          if (t <= 0) continue;
          const [px, py] = warp(x, y);
          ctx.globalAlpha = t * cur.s;
          ctx.beginPath();
          ctx.arc(px, py, 1 + 2.2 * t, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    };
    // size or colours changed: everything has to be drawn again
    const reset = () => {
      rest = dirty = null;
      if (W < 1 || H < 1) return;
      ctx.globalAlpha = 1;
      drawRest(ctx);
      if (cur.s > .001) draw();
    };

    const tick = () => {
      cur.x += (target.x - cur.x) * .18;
      cur.y += (target.y - cur.y) * .18;
      cur.s += (target.s - cur.s) * .1;
      const settled = Math.abs(target.x - cur.x) < .3 && Math.abs(target.y - cur.y) < .3 &&
        Math.abs(target.s - cur.s) < .002;
      raf = settled ? 0 : requestAnimationFrame(tick);
      if (settled) cur.s = target.s;
      draw();
    };
    const kick = () => { if (!raf) raf = requestAnimationFrame(tick); };

    const resize = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      W = host.clientWidth; H = host.clientHeight;
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      reset();
    };
    resize();
    let rt = 0, lastW = W;
    new ResizeObserver(() => {
      if (host.clientWidth === lastW && host.clientHeight === H) return;   // ignore no-op changes (mobile URL bar)
      lastW = host.clientWidth; clearTimeout(rt); rt = setTimeout(resize, 120);
    }).observe(host);

    if (still) return;
    host.addEventListener("pointermove", e => {
      if (e.pointerType === "touch") return;   // no hover on touch screens: skip the animation entirely
      const r = host.getBoundingClientRect();
      target.x = e.clientX - r.left; target.y = e.clientY - r.top;
      if (cur.s < .01) { cur.x = target.x; cur.y = target.y; }
      target.s = 1;
      kick();
    });
    host.addEventListener("pointerleave", () => { target.s = 0; kick(); });
  });
})();
