"""Makes the AVIF versions the pages serve first (the WebP files stay as the fallback for older browsers).
Run after to_webp.py or prepare_zenos.py, then run build.py:
python tools/to_avif.py [slug ...] [--force]      (slug: an asset, or pzenos)

Each picture gets several widths, so a browser downloads the size it shows. They are encoded from the original store
image, and the quality goes up until the result is at least as close to that original as the WebP is.
Where the original is gone, only the smaller widths are made, from the full-size WebP.
"""
import glob, io, os, re, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image
import prepare_media as pm

SITE = pm.SITE
SMALL = (320, 480, 640)
ENOUGH = (.972, .91, .972, .972)      # no visible difference from the original: never ask for more than this
FORCE = "--force" in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith("--")]
cv2.setNumThreads(1)

def ycc(im):
    return np.asarray(im.convert("YCbCr"), np.float32)

def score(a, b):
    """How close b is to a: brightness (average, and its worst 5 %) and the two colour channels. 1 is identical."""
    blur = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5)
    out = []
    for c in range(3):
        x, y = a[..., c], b[..., c]
        mx, my = blur(x), blur(y)
        m = (2 * mx * my + 6.5) * (2 * (blur(x * y) - mx * my) + 58.5) / ((mx * mx + my * my + 6.5) * (blur(x * x) - mx * mx + blur(y * y) - my * my + 58.5))
        out += [m.mean(), np.percentile(m, 5)] if c == 0 else [m.mean()]
    return np.array(out)

def at(im, w):
    return im if im.width == w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)

def best(ref, goal, start):
    """(AVIF, quality): close to the smallest file that reaches the goal, found by stepping from a quality that worked before."""
    # the middle of a large picture stands for all of it, which makes the search several times faster
    x, y = max(0, (ref.width - 960) // 2), max(0, (ref.height - 540) // 2)
    part = ref.crop((x, y, x + min(960, ref.width), y + min(540, ref.height)))
    R, good, bad, q = ycc(part), None, 39, start
    for _ in range(5):
        buf = io.BytesIO()
        part.save(buf, "AVIF", quality=q, speed=6, max_threads=1)
        if (score(R, ycc(Image.open(buf).convert("RGB"))) >= goal - .0005).all():
            good = q
        else:
            bad = max(bad, q)
        if good and good - bad <= 4:
            break
        q = (good + bad) // 2 if good else min(q + 10, 92)
    whole = ycc(ref)
    while good and good <= 92:                               # then the whole picture has to pass as well
        buf = io.BytesIO()
        ref.save(buf, "AVIF", quality=good, speed=5, max_threads=1)
        if (score(whole, ycc(Image.open(buf).convert("RGB"))) >= goal - .0005).all():
            return buf.getvalue(), good
        good += 4
    return None, start

def jobs():
    """(existing WebP without extension, original or None, widths)"""
    out = {}
    for slug, (folder, ext, picks) in pm.GALLERY.items():
        for pick in picks:
            rel, name = pm.source(folder, ext, pick)
            out[f"{slug}/{name}"] = rel
        out[f"{slug}/card"] = pm.CARD.get(slug, pm.source(folder, ext, picks[0])[0])
        if slug in pm.HERO:
            out[f"{slug}/thumbnail"] = pm.HERO[slug]
    shots = sorted(glob.glob("F:/P_ZeonVer1/Screenshots/*.png") + glob.glob("F:/P_ZeonVer1/Screenshots/*.jpg"))
    known = {k: pm.original(v) for k, v in out.items()} | {f"pzenos/{i:02d}": p for i, p in enumerate(shots)}
    # only the 2x2 tiles, the picture at the top of a page and the P_Zenos shots are ever shown larger than 640
    html = "".join(open(f, encoding="utf-8").read() for f in glob.glob(f"{SITE}/*.html"))
    for f in sorted(glob.glob(f"{SITE}/img/*/*.webp")):
        key = os.path.relpath(f, f"{SITE}/img").replace("\\", "/")[:-5]
        slug, name = key.split("/")
        if name.endswith("_thumb") or (ONLY and slug not in ONLY) or f"img/{key}" not in html:
            continue
        src = known.get(key)
        large = re.search(rf'(class="big[^"]*" data-full|class="shot tilt">.{{0,400}}?)[^>]*img/{re.escape(key)}\.webp', html)
        if name == "thumbnail":
            large, top = True, ()                             # only ever shown at the top of a page
        else:
            top = SMALL
        widths = ((640, 960) if name == "card" else SMALL + (960, 1280, 1920) if slug == "pzenos"
                  else (top or (640,)) + (960, 1280, 1600) if large else SMALL + (1600,))
        yield key, src if src and os.path.exists(src) else None, widths

def make(key, src, widths):
    base = f"{SITE}/img/{key}"
    if not FORCE:
        widths = [w for w in widths if not os.path.exists(f"{base}-{w}.avif")]
    webp = Image.open(base + ".webp").convert("RGB")
    widths = [w for w in widths if w <= webp.width]
    if not widths:
        return f"{key}: there already"
    note = ""
    if src:
        im = Image.open(src)
        im.draft("RGB", (webp.width, webp.height))          # JPEG: decode near the size that is needed
        im = im.convert("RGB")
        full = at(im, webp.width)
        if full.size != webp.size or score(ycc(full), ycc(webp))[0] < .8:
            src, note = None, " (original no longer matches, used the WebP)"
    if not src:
        im = full = webp
        widths = [w for w in widths if w < webp.width]
        note = note or " (no original, used the WebP)"
    small = Image.open(base + "_thumb.webp").convert("RGB") if os.path.exists(base + "_thumb.webp") else None
    new, q, goals = 0, 58, {}
    for old in filter(None, (small, webp if src else None)):
        goals[old.width] = score(ycc(at(im, old.width) if at(im, old.width).size == old.size else im.resize(old.size, Image.LANCZOS)), ycc(old))
    if not goals:
        goals[webp.width] = np.array([.955, .87, .95, .95])
    for w in widths:
        if w > webp.width:
            continue
        ref = at(im, w)
        goal = np.minimum(goals[min(goals, key=lambda g: abs(g - w))], ENOUGH)
        data, q = best(ref, goal, q)
        if data is None or len(data) >= os.path.getsize(base + ("_thumb.webp" if small and w <= 640 else ".webp")):
            note += f" {w}: the WebP is the better file"
            continue
        open(f"{base}-{w}.tmp", "wb").write(data)
        os.replace(f"{base}-{w}.tmp", f"{base}-{w}.avif")
        new += len(data)
    return f"{key}: {new // 1024} KB{note}"

if __name__ == "__main__":
    todo = list(jobs())
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
        for n, line in enumerate(pool.map(lambda j: make(*j), todo), 1):
            print(f"{n}/{len(todo)} {line}", flush=True)
