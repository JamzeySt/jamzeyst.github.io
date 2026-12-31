"""Generates index.html and one page per asset. Edit the data below, then: python tools/build.py"""
import hashlib, json, math, os, re, sys
from html import escape

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SITE, "tools"))
import minify

# Seasonal: falling snow over the Jamzey St. pages, plus snow on the band and footer edges.
# Visitors can switch it off with the snowflake button. Set False after the holidays and rebuild.
SNOW = True

# The pages load these small versions; edit the files they are made from. One script per kind of page saves requests.
BUNDLES = {"css/style.min.css": ["css/style.css"], "css/gate.min.css": ["css/gate.css"], "css/zenos.min.css": ["css/zenos.css"],
           "css/viewer.min.css": ["css/viewer.css"],
           "js/app.min.js": ["js/site.js", "js/grid.js"] + (["js/snow.js"] if SNOW else []) + ["js/gate.js"],
           "js/pz.min.js": ["js/site.js", "js/gate.js", "js/zenos.js"], "js/viewer.min.js": ["js/viewer.js"]}
_all = b""
for _out, _in in BUNDLES.items():
    _text = "".join((minify.js if _out.endswith(".js") else minify.css)(open(os.path.join(SITE, f), encoding="utf-8").read()) for f in _in)
    open(os.path.join(SITE, _out), "w", encoding="utf-8", newline="\n").write(_text)
    _all += _text.encode()
VER = hashlib.sha1(_all).hexdigest()[:8]


# This repository is public and Git keeps every version for good: a model or texture source must never get in, not even once.
# .gitignore blocks these too. The viewer (spin/) holds rendered pictures only.
NEVER = (".fbx", ".glb", ".gltf", ".obj", ".blend", ".blend1", ".stl", ".ply", ".usd", ".usda", ".usdc", ".usdz", ".dae", ".abc", ".3ds", ".max", ".ma", ".mb",
         ".unitypackage", ".prefab", ".mat", ".asset", ".tga", ".exr", ".psd", ".tif", ".tiff", ".spp", ".sbsar", ".zip", ".rar", ".7z")
_bad = [os.path.join(r, f) for r, d, fs in os.walk(SITE) if ".git" not in r.split(os.sep) for f in fs if f.lower().endswith(NEVER)]
assert not _bad, f"model or source files must not be in the public site folder: {_bad}"


def img(path):
    """Image URL with a content hash, so a replaced picture never shows stale from the browser cache."""
    full = os.path.join(SITE, path)
    if not os.path.exists(full):
        return path
    return f"{path}?v={hashlib.sha1(open(full, 'rb').read()).hexdigest()[:8]}"


WIDTHS = (320, 480, 640, 960, 1280, 1600, 1920)

def avif(path, lo=0, hi=9999):
    """[(width, url)] of the AVIF versions of a WebP picture (made by to_avif.py) between two widths."""
    base = path[:-5]
    found = [(w, f"{base}-{w}.avif") for w in WIDTHS if lo <= w <= hi and os.path.exists(os.path.join(SITE, f"{base}-{w}.avif"))]
    # One address per file wherever it is used, or it would download twice. P_Zenos shots have plain addresses: gate.js has to
    # know the first one without reading the page.
    return [(w, u if "/pzenos/" in path else img(u)) for w, u in found]

def srcset(path, lo=0, hi=9999):
    return ", ".join(f"{u} {w}w" for w, u in avif(path, lo, hi))

def picture(path, sizes, tag, need, lo=0, hi=9999, later=False):
    """Offers the browser an AVIF in the size it shows; `tag` (the plain WebP image) is what older browsers use, and everyone
    when there is no AVIF at least `need` pixels wide."""
    ss = srcset(path, lo, hi) if avif(path, max(lo, need), hi) else ""
    return f'<picture><source type="image/avif" {"data-" if later else ""}srcset="{ss}" sizes="{sizes}">{tag}</picture>' if ss else tag

def largest(path):
    """data-avif for a button that opens the full-size picture"""
    a = avif(path, 1600)
    return f' data-avif="{a[-1][1]}"' if a else ""

# How wide pictures are shown, with room for the zoom on hover. The strip on the homepage asks for the same file as the
# cards below it, so both use one download.
CARD_SIZES = "(max-width: 720px) 100vw, (max-width: 1200px) 50vw, 600px"
HERO_SIZES = "(max-width: 960px) 100vw, (max-width: 1200px) 54vw, 620px"
TILE_SIZES = "(max-width: 720px) 50vw, (max-width: 960px) 33vw, (max-width: 1200px) 25vw, 306px"
BIG_SIZES = "(max-width: 720px) 100vw, (max-width: 960px) 34vw, (max-width: 1200px) 50vw, 625px"

URL = "https://jamzeyst.github.io/"
STORE = "https://assetstore.unity.com/publishers/100637"
YOUTUBE = "https://www.youtube.com/@Jamzey-Dev"
PATREON = "https://www.patreon.com/cw/JamzeyDev"
EMAIL = "jamzeyst@gmail.com"
FAB = "https://www.fab.com/sellers/Jamzey"
LINKEDIN = "https://www.linkedin.com/company/jamzeyst"
ARTSTATION = "https://www.artstation.com/jamzey"
# Fill these in when they exist. Empty ones are left out of the site.
ITCH = "https://jamzey.itch.io/"
DISCORD = ""       # permanent invite, e.g. "https://discord.gg/xxxx"
NEWSLETTER = ""    # signup page, e.g. "https://buttondown.com/jamzey"
GOATCOUNTER = ""   # GoatCounter site code, e.g. "jamzey" for jamzey.goatcounter.com

# The pill above the homepage headline: (label, text, link). Set to None to hide it.
NEWS = ("Coming soon", "Handguns Pack Vol.2: five rigged pistols for Unreal Engine", "handguns-vol2.html")
# Each asset's accent colour, used for card glows, feature markers and its page's hero light.
ACCENT = {"frostfall": "#7DB9E8", "downpour": "#3FA7B5", "carve": "#B8925A", "scorch": "#E25E22",
          "editor-customizer": "#8B6CF0", "daybreak": "#E36F86", "crimson": "#B3202C", "assault-rifles": "#E8962E",
          "handguns": "#8FA05A", "handguns-vol2": "#6C8FCB"}

# Every asset here has its manual at docs/<slug>.pdf (manual version, pages). Store pages link to these addresses: keep them.
DOCS = {"frostfall": ("2.0.0", 21), "downpour": ("2.0.0", 41), "carve": ("1.1.0", 36), "scorch": ("2.0.0", 22),
        "editor-customizer": ("2.0.0", 30), "daybreak": ("1.5b", 23), "crimson": ("1.5.0", 24),
        "assault-rifles": ("1.0.0", 16), "handguns": ("1.0.0", 13), "handguns-vol2": ("1.0.0", 15)}

def ext(href, text, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{href}" target="_blank" rel="noopener">{text}</a>'

FIND_ME = [(STORE, "Unity Asset Store"), (FAB, "Fab"), (ITCH, "itch.io"), (ARTSTATION, "ArtStation"), (YOUTUBE, "YouTube"),
           (LINKEDIN, "LinkedIn"), (PATREON, "Patreon"), (DISCORD, "Discord"), (NEWSLETTER, "Newsletter")]

ASSETS = [
    dict(
        slug="frostfall", name="FrostFall", sub="Snow and Weather System for HDRP & URP",
        store="https://assetstore.unity.com/packages/package/412814", version="2.0.0a", demo="https://jamzey.itch.io/frostfall", hero="thumbnail",
        demo_label="Free demo (old build, HDRP only, not 2.0)",
        pipelines=["HDRP", "URP"],
        tag="Deep snow that takes footprints and tyre tracks, and eight winter weathers from blizzard to ice storm.",
        lead="Deep snow that takes footprints and tyre tracks, snow on your objects with no material edits, roofs that "
             "keep it out, and eight winter weathers from blizzard to ice storm, in HDRP and URP. FrostFall 2.0 grows "
             "deformable snow into a full winter weather system.",
        videos=[("CoT4LV2j8Bk", "FrostFall 2.0 trailer", "Deep snow, tyre tracks & eight winter weathers"),
                ("962PG-I17fs", "FrostFall 1.1 update", "Blizzards, lens frost & snow audio")],
        new=("New in 2.0", ["Eight winter weathers with a Forecast: Clear Cold, Light Snow, Heavy Snow, Blizzard, Sleet, "
                            "Ice Storm, Hoar Frost and Thaw",
                            "Freezing rain and ice glaze, icicles that grow and melt, hoar frost and thaw puddles",
                            "Snow on fir needles and leaf cards, snowfall that stops at roofs, and wind-blown shelter edges",
                            "Tyre tread marks, vehicle tracks and tracks from anything that moves",
                            "Snow paint (clear, restore, pile, flatten) and snow on Unity terrains",
                            "Snow and frost that ride along on moving objects, and a frosted lens",
                            "New original snow and ground textures, sun-aimed glints and a faster GPU frame",
                            "Make Scene Snowy in 3 steps, one panel with search, one Quality switch, one Weather Speed, "
                            "Snow Color and Trail Color",
                            "Cabin in the Firs, a new demo with first-person walking, day, dusk and night, and a drivable winter map",
                            "Scenes from FrostFall 1.0: step 1 of Make Scene Snowy moves their setup into the Snow System"]),
        features=[
            ("Deep snow that takes tracks", ["Tessellated snow ground with real depth: footprints, trenches with pushed-up rims and trampled paths",
                                              "Footprints show compacted crumbs and broken crust in their floors, not smears",
                                              "Characters, Character Controllers, crates, balls and ragdolls leave tracks on their own, with no setup",
                                              "Tyres cut real ruts and print their tread; crawler tracks press their grousers"]),
            ("Snow on everything", ["Snow settles on the opaque Lit objects in your scene, with no material edits",
                                    "Roofs, bridges and tree canopies keep the ground under them bare, with no colliders needed",
                                    "Fir needles and leaf cards carry snow on top and stay green underneath",
                                    "Snow and frost stay on moving objects; vehicles and characters shake their snow off"]),
            ("Eight winter weathers", ["Clear Cold, Light Snow, Heavy Snow, Blizzard, Sleet, Ice Storm, Hoar Frost and Thaw blend into each other",
                                       "Blizzards with wind-driven snowfall, ground drift, whiteout and drifts on the windward side",
                                       "Freezing rain glazes the snow into glossy ice; icicles grow and melt; hoar frost grows on every object",
                                       "Thaw meltwater pools on flat ground, and the camera lens frosts over in the cold"]),
            ("Paint it, shape it", ["Paint paths, cleared yards and shovelled banks straight in the Scene view",
                                    "Snow on Unity terrains: your layers, painting and holes stay",
                                    "Long snowfalls pile fresh snow up, so tracks sink deeper, and it settles again after the storm",
                                    "One Snow Color and one Trail Color tint the whole scene"]),
            ("Easy to set up", ["Make Scene Snowy: three steps, each one click and each undoable",
                                "One panel with a tile and switch per feature, a search box and one Quality switch",
                                "Turn your own HDRP Lit materials into snow materials in one step, textures kept",
                                "Own Downpour too? FrostFall's freezing rain and sleet drive its rain, with nothing to set up"]),
            ("Ships with", ["Cabin in the Firs: a first-person winter clearing with all eight weathers, day, dusk and a moonlit night",
                            "Drive the demo SUV over 1.76 km of ploughed forest roads to see the ruts and tyre marks it leaves (the SUV is part of the demo)",
                            "A minimal demo with snowy Unity terrain hills",
                            "Full C# source with assembly definitions, a weather API and a PDF manual"]),
        ],
        gallery=[("cover", "FrostFall 2.0 cover: a log cabin among snowy firs, with tracks in the snow", "whole"),
                 ("15_winter_drive_demo", "Drive the winter demo: a red SUV leaving ruts in deep snow"),
                 ("02_eight_weathers", "Eight winter weathers: Clear Cold, Blizzard, Ice Storm and Hoar Frost on one cabin"),
                 ("08_snow_on_firs", "Snow on fir needles, green underneath"),
                 ("09_ice_storms", "Ice storms and icicles hanging from the eaves"),
                 ("10_tyre_marks", "Real tyre marks printed into packed snow"),
                 ("07_day_dusk_night", "The Cabin demo by day, at dusk and at night"),
                 ("11_tracks_from_anything", "Everything that moves leaves tracks"),
                 ("13_snow_paint", "Paint snow away or pile it up in the Scene view"),
                 ("14_unity_terrains", "Snow on a Unity terrain"),
                 ("06_blizzards", "Blizzards: wind-driven snowfall, streaming ground snow and whiteout"),
                 ("03_deep_snow", "Deep, deformable snow: footprints, trenches and trampled paths")],
        specs=[("Unity", "6.0 or newer"), ("Render pipelines", "HDRP & URP"),
               ("Graphics APIs", "DirectX 11 / 12, Windows"), ("Version", "2.0.0a"),
               ("Demo scenes", "Cabin in the Firs + Minimal"),
               ("Content", "Original; Cabin demo uses CC0 props (Poly Haven) & SUV (Jermesa Studio)")],
    ),
    dict(
        slug="downpour", name="Downpour", sub="Rain & Wet Surfaces for HDRP & URP",
        store="https://assetstore.unity.com/packages/package/415192", version="2.0", demo="https://jamzey.itch.io/downpour", hero="thumbnail",
        demo_label="Free demo (version 1.1, not 2.0)", social="social",
        pipelines=["HDRP", "URP"],
        tag="Rain-soaked scenes without touching a single material.",
        lead="Streets darken and gloss, puddles fill the low spots and mirror your lights, water runs down walls and "
             "slopes, drops run down glass and cars, and everything under a roof stays dry. It works on every object "
             "whatever shader it uses, in HDRP and URP. Downpour 2.0 adds a roadside diner to walk through, a "
             "different weather for each place, and lens flares.",
        videos=[("Aodo_yMEnO4", "Downpour 1.1 update", "URP, rain lit by local lights & water on slopes"),
                ("Shq2jn_EiPQ", "Downpour trailer", "Shown in version 1.0: rain & wet surfaces for HDRP")],
        new=("New in 2.0 (free update)", [
            "Roadside Diner demo: walk a neon-lit diner and gas station in a rainstorm, with nine marked spots that show "
            "what each feature does",
            "Weather Zones: a storm down the road, a dry tunnel, a street where the rain has passed, blended as you walk in",
            "Lens flares: soft star-shaped rays around lamps, neon and headlights",
            "Rain haze, rebuilt: it builds up while it rains, lingers after it and leaves a low mist over wet streets",
            "Quality presets from Low to Ultra, which can follow Unity's quality levels",
            "Water that creeps in under roofs, Stay Dry layers, and rain sound that changes with how open the shelter is",
            "Lower GPU cost with the same picture",
            "Setup Wizard and Scene check now cover every quality level, with one-click fixes"]),
        features=[
            ("Wet surfaces, any shader", ["Porous materials darken, everything turns glossy",
                                          "Water film on level ground, streams that come and go down walls",
                                          "Water flows down ramps and streets and gathers along gutters and curbs"]),
            ("Puddles & ripples", ["Puddles fill dips and gutters, or paint your own in any shape",
                                   "Soaked rims and deeper, darker water in the middle",
                                   "Raindrop ripples plus rings from drips and footsteps"]),
            ("Drops on every object", ["Drops cling, slide in stick-slip bursts and leave trails",
                                       "Hanging drops under free edges, no distant sparkle",
                                       "Glass and transparent materials included"]),
            ("Moving objects", ["Drops ride along with characters, vehicles and props",
                                "Each object soaks up in the rain and dries under cover",
                                "Footsteps push through puddles and leave prints, with sound"]),
            ("Shelter & runoff", ["Roofs, awnings, glass canopies and car interiors stay dry, no colliders needed",
                                  "Drops fall from free edges and splash where they leave",
                                  "Eaves drip from a few points, like real gutters"]),
            ("Rain & weather", ["Refracting rain streaks with wind and gusts, lit by your lamps",
                                "Lightning with bolts and thunder, and raindrops on the camera lens",
                                "5 presets blended at runtime, scripting API and events"]),
        ],
        gallery=[("01_hero", "Downpour 2.0: the Roadside Diner at night in heavy rain"),
                 ("02_diner_demo", "The Roadside Diner demo: outside, inside and at the gas station"),
                 ("03_dry_to_wet", "The same scene dry and with Downpour"), ("04_weather_zones", "Weather Zones: three places, three weathers"),
                 ("05_puddles", "Puddles that mirror the neon"), ("06_creep", "Water creeping in under the canopy"),
                 ("07_drops", "Drops running down a car window"), ("08_rain_haze", "Rain haze off and on"),
                 ("09_lens_flares", "Lens flares on lamps and neon"), ("10_lit_rain", "Rain lit by streetlamps and neon"),
                 ("11_shelter", "Dry under the gas station roof"), ("12_slopes", "Sheets of water draining a ramp"),
                 ("13_puddle_modes", "Automatic and painted puddles"), ("14_footsteps", "Footsteps ripple through a puddle"),
                 ("15_lens_drops", "Raindrops on the camera lens"), ("16_presets", "The five weather presets")],
        specs=[("Unity", "6.0 LTS or newer"), ("Render pipelines", "HDRP 17.0+ & URP 17.0+"),
               ("Platforms", "Desktop and console class; no WebGL or XR"),
               ("Version", "2.0"),
               ("Demo scenes", "Roadside Diner, Showcase street & minimal"), ("Content", "100% original")],
    ),
    dict(
        slug="carve", name="Carve", sub="Silhouette Parallax Occlusion Mapping for HDRP & URP",
        store="https://assetstore.unity.com/packages/package/418204", version="1.1",
        pipelines=["HDRP", "URP"],
        tag="Real depth on flat surfaces, with carved outlines and true intersections.",
        lead="Parallax occlusion mapping built to hold up where classic POM falls apart: mesh edges are carved into "
             "the shape of the relief, props meet it at its true depth, and light, shadows and reflections follow "
             "every crack. One package for HDRP and URP.",
        videos=[("LmxFYLq_1uU", "Carve trailer", "Silhouette POM for HDRP & URP"),
                ("seBE1ZuqZ9U", "Carve 1.1 update", "Terrain, interiors, Height Fixer & faster anti-tiling")],
        new=("New in 1.1", ["Carve Terrain: real relief, self-shadows and height-blended borders on Unity Terrain",
                            "Carve Interior: a furnished room behind every window, with real depth and no extra geometry",
                            "Height Fixer finds inverted, squashed, seamed or noisy height maps and saves a fixed copy",
                            "Up to twice as fast with an identical image; Fast anti-tiling saves up to 58% GPU time",
                            "1.0 materials upgrade themselves when the update imports"]),
        features=[
            ("Real depth, real outlines", ["Carved silhouettes on box and modular edges",
                                           "Bumpy outlines on curved meshes like rocks and columns",
                                           "Pixel depth offset: props, decals, SSAO and fog meet the true depth"]),
            ("Light that reads the relief", ["Soft self-shadows that widen with distance",
                                             "Relief occlusion, no glowing cracks in wet or shiny relief",
                                             "Cast shadows carry the carved shape"]),
            ("Fast by design", ["Auto LOD and pyramid tracing",
                                "Quality Manager with Low to Ultra presets and a live readout",
                                "Adaptive quality holds a target frame rate, resolution untouched"]),
            ("Works on anything", ["Triplanar mapping for meshes without good UVs",
                                   "One-click silhouette bake for modular kits",
                                   "Carve POM node for your own Shader Graphs"]),
            ("Layers & decals", ["Up to 4 height-blended layers painted in the Scene view",
                                 "Carve Decals: cracks, bullet holes and grates cut into any surface",
                                 "Turn the relief into a collider or a detailed mesh"]),
            ("No setup headaches", ["13 ready-to-use materials for both pipelines",
                                    "Height map generator and one-click converter from Lit",
                                    "Carve Hub, three demo scenes per pipeline and a 28-page manual"]),
        ],
        gallery=[("01_hero", "Carve walled town"), ("02_before_after", "Classic POM versus Carve"),
                 ("03_curved_outlines", "Curved outlines"), ("05_self_shadows", "Relief self-shadows"),
                 ("12_decals", "Carve Decals"), ("14_triplanar", "Triplanar mapping"),
                 ("18_town", "Town built with Carve"), ("24_materials", "Included materials")],
        specs=[("Unity", "6.0 LTS or newer"), ("Render pipelines", "HDRP & URP"),
               ("Materials", "13 included"), ("Version", "1.1"),
               ("Demo scenes", "3 per pipeline"), ("Content", "100% original")],
    ),
    dict(
        slug="scorch", name="Scorch", sub="Dynamic Fire & Burn System for HDRP",
        store="https://assetstore.unity.com/packages/package/421656", version="2.0", demo="https://jamzey.itch.io/scorch",
        pipelines=["HDRP"],
        tag="Fire that spreads, chars and burns through any object, without changing its materials.",
        lead="Mark objects as flammable and they catch, burn, char, smoulder and go out. A glowing front crawls "
             "across each surface, neighbours heat up and catch in turn, and water puts it all out again. The char "
             "is drawn as a decal, so it works on your existing HDRP materials without changing a single one. "
             "Scorch 2.0 adds a night demo you walk through in first person, a new char and 24 fixes.",
        videos=[("wIvYNtdIUYg", "Scorch trailer", "Dynamic fire & burn system for HDRP"),
                ("udAjyNgGtLE", "Scorch 1.1 update", "Particles Enhanced: sharp, realistic flames")],
        new=("New in 2.0", ["House in the Woods, a night demo: walk up to a log house in first person and watch a "
                            "woodpile fire take it room by room, with nothing scripted",
                            "Each room's lights go out as the fire reaches it",
                            "A new char: soot ahead of the burn front, cracks along the grain and an ash crust, "
                            "in a Flat or Bevelled style",
                            "Faster: cheaper char and scorch marks, and glow passes that switch off when nothing glows",
                            "The Lumber Yard demo: about 100 objects on fire at once, in place of the old market scene",
                            "24 fixes, including heat haze in built games"]),
        features=[
            ("Burns what you have", ["Char, soot, ash and glowing ember cracks on your existing HDRP materials",
                                     "A glowing burn front that climbs faster than it spreads down",
                                     "Burns move with the object, and burnt stays burnt"]),
            ("Fire that behaves", ["Spreads object to object, faster downwind and upward",
                                   "7 material presets, from paper and hay to hardwood beams",
                                   "Dies down into smouldering embers before going out"]),
            ("Three flame modes", ["Particles: soft, layered and cheap enough for a burning street",
                                   "Particles Enhanced: sharp, torn flames baked from a 3D combustion simulation",
                                   "Volumetric: a live 3D simulation for hero fires; switch any time"]),
            ("Water & explosions", ["Hoses, buckets and rain put fires out in a burst of steam",
                                    "Soaked walls make firebreaks that dry out again",
                                    "Explosive objects with chain reactions, or explosions in one call"]),
            ("Smoke, light & sound", ["Smoke by fuel, sparks, embers, ash and heat haze",
                                      "Firelight with soft shadows; soot and blast marks on any surface",
                                      "Original fire, crackle, steam and explosion sounds"]),
            ("Workflow", ["Fire Manager with a live monitor and one-click setup check",
                          "Quality tiers Low to Ultra with a live cost readout",
                          "C# API with events, heat queries and save/restore"]),
        ],
        gallery=[("01_hero", "The house in the woods fully on fire at night"),
                 ("02_before_after", "The house before the fire and three minutes later"),
                 ("11_firelight", "Firelight on the burning house"), ("13_flame_modes", "Three flame modes on one bonfire"),
                 ("18_enhanced_bonfire_tree", "A bonfire and a burning tree"), ("19_enhanced_market", "A market street on fire"),
                 ("04_burn_front", "A burn front crossing a plank fence"), ("03_new_char", "The new char: soot, cracks and ash"),
                 ("21_enhanced_day_night", "The same fire by day and by night"),
                 ("17_lumber_yard", "A lumber yard burning at sunset"),
                 ("07_water", "A burning shack, then hosed down"), ("04_spread", "Fire spreading between objects"),
                 ("06_materials", "Seven material presets"), ("09_barrels", "Explosive barrels in a chain"),
                 ("08_marks", "Soot and blast marks"), ("10_fire_manager", "The Fire Manager"),
                 ("11_flammable", "The Flammable component"), ("12_brush_and_list", "The mark brush and object list"),
                 ("13_features", "Everything in Scorch"), ("14_scripting", "Built for gameplay: the C# API"),
                 ("25_enhanced_settings", "Particles Enhanced settings"), ("26_whats_new_1.1", "What's new in 1.1")],
        specs=[("Unity", "6.0 LTS or newer"), ("Render pipeline", "HDRP 17.0+"),
               ("Flame modes", "Particles, Enhanced, Volumetric"), ("Version", "2.0"),
               ("Demo scenes", "4, incl. House in the Woods and the Lumber Yard"),
               ("Content", "Original; House demo art CC BY 4.0 & CC0")],
    ),
    dict(
        slug="editor-customizer", name="Editor Customizer", sub="Themes, Hierarchy, Toolbar & Editor Health",
        store="https://assetstore.unity.com/packages/package/424868", version="1.1.1",
        pipelines=["Built-in", "URP", "HDRP"], chipset=("Built-in", "URP", "HDRP"),
        tag="Make the Unity editor yours: your colours, a Hierarchy you read at a glance, your tools one click away.",
        lead="Nine modules in one window, each with its own switch: themes for every Unity panel, a Hierarchy and "
             "Project you can read at a glance, shortcuts in the Inspector, Scene view tools, Play Mode changes you can "
             "keep, your tools one click away, and a health check that tells you in plain words why Unity is slow. "
             "Works in Unity 2022.3 LTS and Unity 6. Nothing changes until you say so.",
        videos=[("video/editor-customizer-trailer.mp4", "Editor Customizer 1.1 trailer",
                 "Themes, Inspector shortcuts, Scene Tools & Play Mode Recovery")],
        new=("New in 1.1", ["Unity 2022.3 LTS support, as well as Unity 6, on any render pipeline",
                            "Inspector Shortcuts: copy, paste, duplicate and keep after Play from every component header",
                            "Play Mode Recovery: keep what you tweaked while the game ran, in one Undo step",
                            "Scene Tools: distance gizmos, a see-through reference ghost and drop to ground",
                            "Favourites & Tools: favourites, nine Scene cameras per scene, bulk rename",
                            "Five more theme presets (11 in total): Nord, Dracula, Solarized, Synthwave, High contrast"]),
        features=[
            ("Make it yours", ["Recolour the whole editor from four colours",
                               "11 presets, your own themes, and theme files to share with your team",
                               "A Play Mode colour wash so you never edit while playing by accident",
                               "Any font, bold or italic, and text size from 80 to 130%"]),
            ("Find things at a glance", ["Header rows that never reach your builds",
                                         "Row colours and icons, plus rules by component, tag, layer or name",
                                         "Coloured folders with badges; common folders colour themselves",
                                         "270+ hand-picked icons plus Unity's 1,300+ built-in icons"]),
            ("Shortcuts in the Inspector", ["Icons on every component header and a bar under the object's name",
                                            "Copy and paste values, duplicate a component, open its script",
                                            "Keep after Play: marked values come back when you stop",
                                            "Favourite, isolate, reset transform and frame in one click"]),
            ("Keep your Play Mode changes", ["Select objects while the game runs and tweak them",
                                             "When you stop, tick what to keep and apply it in one Undo step",
                                             "Works on prefab instances too",
                                             "Nothing is written until you press Apply"]),
            ("Scene view tools", ["Distance gizmos between objects or clicked points, with a size readout",
                                  "A see-through reference ghost: person, door, car or your own object",
                                  "Scale to the ghost and Drop to ground, one Undo step each",
                                  "Drawn in the Scene view only; nothing is added to your scene"]),
            ("Favourites & Tools", ["Favourites for assets and scene objects, plus recent assets",
                                    "Nine numbered Scene view cameras per scene",
                                    "Bulk rename with a live preview",
                                    "Copy components from one object and paste them onto others"]),
            ("Your tools in reach", ["One-click actions for any menu item, with your own keys",
                                     "Scene switcher, Play From First Scene and Fast Play",
                                     "Play Mode time scale, frame-rate cap and one-click screenshots"]),
            ("Editor Health", ["One plain sentence a day on how long Unity made you wait, and why",
                               "Every compile, domain reload and Play Mode change timed, with a 7-day chart",
                               "Slow [InitializeOnLoad] callbacks named and grouped by package",
                               "Memory warnings and a console grouped by package"]),
            ("Safe by default", ["Every module starts switched off",
                                 "One click puts back Unity's own look, exactly",
                                 "Nothing is written into your scenes, prefabs or the Unity install",
                                 "Styles live in a ProjectSettings file your team shares"]),
            ("Built to extend", ["One window with search, a switch and a card for each module",
                                 "A hands-on guided tour in the demo scene",
                                 "Write your own modules by deriving one class",
                                 "An AI skill file to hand to your coding assistant",
                                 "Theme switch in about 50 ms; under 0.02% of editor time when on"]),
        ],
        gallery=[("01_whole_editor_upgraded", "Editor Customizer versus Unity's default look"),
                 ("13_inspector_shortcuts", "Inspector shortcuts on every component header"),
                 ("14_scene_tools", "Scene Tools: distance, reference ghost and drop to ground"),
                 ("15_play_mode_recovery", "Play Mode Recovery"),
                 ("03_themes", "Eleven editor themes"),
                 ("16_favourites_and_tools", "Favourites, recent assets and Scene views"),
                 ("17_unity_2022_and_unity_6", "The same look in Unity 2022.3 LTS and Unity 6"),
                 ("02_hierarchy", "Hierarchy styling"), ("04_play_mode", "The Play Mode look"),
                 ("06_project_folders", "Project folder colours"),
                 ("07_toolbar_quick_actions", "Toolbar and quick actions"), ("08_editor_health", "Editor Health"),
                 ("09_one_window", "One window for every module"), ("10_guided_tour", "Guided tour in the demo scene"),
                 ("11_build_your_own_modules", "Write your own modules"), ("12_safe_by_design", "Safe by design")],
        specs=[("Unity", "2022.3 LTS and Unity 6"), ("Render pipelines", "Any: Built-in, URP, HDRP"),
               ("Runs in", "Editor only, nothing added to builds"), ("Version", "1.1.1"),
               ("Demo", "Guided tour scene"), ("Manual", "27-page PDF")],
    ),
    dict(
        # social = the link-preview image (img/daybreak/social.jpg). The trailer was made for 1.0, so its caption says so.
        slug="daybreak", name="Daybreak", sub="Procedural Stylized Sky & Day/Night Cycle for URP & Built-in",
        store="https://assetstore.unity.com/packages/slug/426776", version="1.5b", hero="card", social="social",
        pipelines=["Built-in", "URP"], chipset=("Built-in", "URP", "HDRP"),
        tag="A stylised procedural sky with a full day/night cycle: four art styles, 11 blending presets, weather "
            "states, volumetric clouds, aurora, sun and moon lighting and gameplay events.",
        lead="A stylised sky and a full day/night cycle in one click. One component moves the sun and moon, colours "
             "the sky from a preset and re-lights your scene: sun and moon light, ambient light and fog all follow "
             "the clock. The sky is fully procedural, with no texture assets, and the same material works in URP "
             "and the Built-in pipeline.",
        videos=[("4W8pQzxueOw", "Daybreak trailer", "Shown in version 1.0: art styles, day/night cycle and presets")],
        new=("New in 1.5b", ["Weather states: Clear, Cloudy, Fog, Drizzle, Rain and Storm, or your own, with timed "
                             "transitions and random weather",
                             "Volumetric clouds with depth and self-shadowing, using the same cloud settings as the 2D layer",
                             "Night sky: an animated aurora, shooting stars, and star amount and on/off",
                             "Look overrides: tint and scale any preset's sky, clouds, lights and fog at runtime",
                             "3 new presets: Warm Dusk, Autumn and Rainy Afternoon (11 in total)",
                             "Sun and moon size, and Full, Half or Quarter resolution for a pixel-art look",
                             "21–34% less GPU time for the sky than version 1.0.0 (High quality, 2D clouds, sky "
                             "filling a 1080p screen, RTX 2060)"]),
        features=[
            ("Four looks, one sky", ["Soft, Cel, Retro and Low-Poly from one dropdown, switchable at runtime",
                                     "A fully procedural sky: no texture assets",
                                     "Sun disk and halo, a moon with eight phases and craters, twinkling stars and "
                                     "drifting clouds lit by the sun or moon"]),
            ("A real day/night cycle", ["The sun and moon drive your lights: colour, intensity and direction",
                                        "Ambient light and fog follow the sky, so distant objects melt into the horizon",
                                        "An optional reflection probe that renders only the sky, so water reflects the current sky",
                                        "Scrub the day on a 24-hour time bar in the live inspector"]),
            ("Weather states", ["Six ready states: Clear, Cloudy, Fog, Drizzle, Rain and Storm; edit them or add your own",
                                "Weather changes the sky, clouds, light and fog",
                                "A 0–1 precipitation value to drive your own rain or snow effects (no particles included)"]),
            ("Presets, looks & clouds", ["11 presets that blend smoothly into each other at runtime; make your own",
                                         "Look overrides tint and scale any preset, without making a new one",
                                         "2D or volumetric clouds; every preset and weather state works with either",
                                         "Override the clouds per scene, or blend them from code"]),
            ("Night sky", ["An animated aurora with your own colours, height, direction and speed",
                           "Shooting stars: rate, brightness, length and colour",
                           "Moon phases, star amount, and sun and moon size"]),
            ("Built for gameplay", ["Day length in minutes, time scale, or the device's real clock",
                                    "Sunrise, sunset and hourly events to switch lamps, NPC routines or music",
                                    "Save and restore the time in one call; jump to any time of day"]),
            ("Easy to set up", ["Setup Wizard: pick a style and a preset, click once",
                                "A mobile shader tier, picked automatically on phones and tablets",
                                "Aurora, shooting stars and volumetric clouds cost nothing until you turn them on",
                                "Showcase (desktop and mobile) and Minimal demo scenes, a PDF manual and a C# API"]),
        ],
        gallery=[("cover", "Daybreak cover: a low-poly island under a dusk sky", "whole"),
                 ("01_hero", "A stylised sky with a full day/night cycle"),
                 ("03_art_styles", "Four art styles from one dropdown: Soft, Cel, Retro and Low-Poly"),
                 ("13_weather_states", "Weather states with timed transitions"),
                 ("14_volumetric_clouds", "Volumetric clouds with depth and shading"),
                 ("15_aurora", "An animated aurora at night"),
                 ("02_day_cycle", "Sun, moon, light, ambient and fog follow the clock"),
                 ("05_presets", "11 sky presets that blend at runtime"),
                 ("17_look_overrides", "Look overrides: one preset, any mood"),
                 ("18_new_presets", "Three new presets: Warm Dusk, Rainy Afternoon and Autumn"),
                 ("16_shooting_stars", "Shooting stars"),
                 ("06_night", "Moon phases, stars and moonlight"),
                 ("19_sun_moon_size", "Sun and moon size, with a pixel-art look"),
                 ("07_events", "Sunrise, sunset and hourly events for gameplay"),
                 ("08_clouds", "Clouds you can override or blend from code"),
                 ("09_lowpoly", "Low-Poly: flat facets and a hexagon sun"),
                 ("04_inspector", "Tune it live: the scene updates as you edit"),
                 ("11_setup_wizard", "Set up in one click with the Setup Wizard"),
                 ("10_mobile", "Mobile-ready: a lighter shader, picked automatically"),
                 ("12_builtin", "Works in the Built-in pipeline too, same material")],
        specs=[("Unity", "6.0 LTS or newer"), ("Render pipelines", "URP 17.0+ & Built-in"),
               ("Version", "1.5b"), ("Demo scenes", "Showcase (desktop + mobile) & Minimal"),
               ("Manual", "23-page PDF"), ("Content", "Original and procedural, no third-party content")],
    ),
    dict(
        # social = the link-preview image (img/crimson/social.jpg).
        # soon = an update in store review, shown as "coming soon". Once approved: version="1.5", drop soon=, fix the texts that say so.
        slug="crimson", name="Crimson", sub="Volumetric Blood for HDRP & URP",
        store="https://assetstore.unity.com/packages/slug/435048", demo="https://jamzey.itch.io/crimson", version="1.0", soon="1.5", hero="card", social="social",
        pipelines=["HDRP", "URP"],
        tag="Blood that behaves like a liquid: live splashes hit your scene, stay on moving characters, run, pool, "
            "dry and wash off.",
        lead="One line of code throws a splash that is simulated on the GPU and collides with your scene and your "
             "characters. What lands marks the surface, runs down the body it hit, gathers into pools, dries from "
             "glossy red to matte brown and washes off in water. It works over the materials you already use.",
        videos=[("BT5x9QMmTsU", "Crimson trailer", "Shown in version 1.0: live splashes, blood on characters, pools, drying & washing")],
        new=("New in 1.5", ["Footprints: feet that step in blood leave boot, shoe or bare foot prints that fade with every step",
                            "Drag trails: bodies, ragdolls and props that slide through blood smear it until they run dry",
                            "Pools run over edges and down steps, kerbs, ramps and table sides",
                            "Orthographic cameras in HDRP and URP, for top-down, isometric and tactical games",
                            "Optional: blood also lands where the camera isn't looking, and stays readable from far away",
                            "Crimson.Pool: one call for a pool of blood where you want it",
                            "Shooting Range: drag bodies through their own blood and leave footprints",
                            "Starting a pool takes about half the time it did in 1.0"]),
        features=[
            ("Live splashes", ["Every hit is a fresh GPU simulation, not a baked clip: impacts, slashes, splashes, "
                               "arterial jets, streams and drips",
                               "Droplets merge into one thick, glossy, refractive liquid, lit by your lights and shadows",
                               "They collide with the scene the camera sees and with your characters, then leave marks "
                               "that match how they flew"]),
            ("Blood on characters", ["Any skinned character keeps blood where it landed, through any animation, IK or ragdoll",
                                     "Wet blood runs down the skin and crosses UV seams, then dries",
                                     "Drawn over the materials you already use; alpha-clipped hair and cloth keep their holes",
                                     "A built-in check tells you if a character's UVs can carry blood, and fixes it"]),
            ("Marks & pools", ["160 original marks in eight kinds, picked by size and speed",
                               "Lit decals on any material that receives them",
                               "Heavy bleeding becomes pools that spread in uneven lobes, stop at walls, settle and dry in place"]),
            ("Dries & washes off", ["Four stages from fresh to dry on marks, pools and bodies, in the time you set",
                                    "Rain, showers, rain zones or a single call wash blood away"]),
            ("Looks & age ratings", ["Realistic, Stylized, Alien and Ink presets, plus your own; one switch recolours every layer",
                                     "Four gore levels, down to none, from one setting in your options menu"]),
            ("Easy to set up", ["A Start Screen that finds what stops blood from showing, and fixes it",
                                "Live inspectors and a test bench that works without Play Mode",
                                "Hit, Slash, Pour and Rain prefabs, and a small C# API: one line per hit",
                                "Five demo scenes, including a guided crime scene and a playable shooting range"]),
        ],
        gallery=[("cover", "Crimson cover: a live splash hitting the wall of the crime scene", "whole"),
                 ("01_hero", "Blood that behaves like a liquid and stays where it lands"),
                 ("02_live_splash", "Every hit is a live splash, simulated on the GPU"),
                 ("03_characters", "Stays on moving characters and runs down across UV seams"),
                 ("04_marks", "160 original marks, picked by size and by how the blood flew"),
                 ("05_pools", "Pools spread in lobes around obstacles, settle and dry in place"),
                 ("06_arteries", "Arteries, streams and drips"),
                 ("07_drying", "Dries on every layer, in the time you set"),
                 ("08_washing", "Washes off: rain, showers, hoses or one call"),
                 ("09_presets", "Four presets, plus your own: one switch recolours every layer"),
                 ("10_gore_levels", "Gore levels for age ratings, down to none"),
                 ("11_any_material", "Any material: no shader conversion, cut-outs keep their holes"),
                 ("12_footprints", "Coming in 1.5: footprints that fade with every step"),
                 ("13_drag_trails", "Coming in 1.5: drag trails, bodies and props smear blood until they run dry"),
                 ("14_orthographic", "Coming in 1.5: orthographic cameras"),
                 ("15_hdrp_and_urp", "The same blood in HDRP and URP, in one package"),
                 ("16_shooting_range", "Playable shooting range with entry and exit wounds, ragdolls and pools"),
                 ("17_tools", "The Start Screen finds what is missing and fixes it"),
                 ("18_features", "Feature list"), ("19_scripting", "A small C# API")],
        specs=[("Unity", "6.0 LTS or newer"), ("Render pipelines", "HDRP 17.0+ & URP 17.0+"),
               ("Graphics", "Compute shaders and async GPU readback (no OpenGL, no WebGL)"),
               ("Version", "1.0 (1.5 coming soon)"), ("Demo scenes", "Crime scene, Shooting Range, Showcase, Review & Minimal"),
               ("Manual", "24-page PDF (for 1.5)")],
    ),
    dict(
        # Not on the store yet: store="" shows "Coming soon". When it is live, fill in the address and drop status=.
        # Texts follow Publishing/WeaponShowcase/SellingPoints.md ("Do not claim"). No price here until it is confirmed.
        slug="assault-rifles", name="Assault Rifles Pack", sub="FPS Weapons for HDRP & URP",
        store="", version="1.0", status="Coming soon", hero="thumbnail", social="social",
        pipelines=["HDRP", "URP"],
        tag="Five assault rifles you can take apart, piece by piece, and a workshop scene to show them in.",
        lead="Bolts slide, triggers pull, magazines drop, sights fold and covers open. Every moving piece is its own "
             "object, so you can pose it, script it or animate it your way. Five rifles, 165 separate parts, 15 "
             "finishes and 4K textures, for HDRP and URP.",
        videos=[],
        spin=[
            dict(id="zr15", name="ZR-15", finish="Tan", about="A compact 5.56 carbine with a slotted handguard, folding sights and an adjustable stock.",
                 facts=[("Separate parts", "28"), ("Moving controls", "10"), ("Length", "817 mm"), ("Finishes", "Tan, Black, Olive")]),
            dict(id="zk12", name="ZK-12", finish="Plum", about="A 5.45 rifle with a folding stock and a railed top cover that hinges open.",
                 facts=[("Separate parts", "31"), ("Moving controls", "12"), ("Length", "910 mm"), ("Finishes", "Black, Tan, Olive, Plum")]),
            dict(id="zn2", name="ZN-2", finish="Olive", about="A 5.56 carbine with a folding stock and an adjustable gas regulator.",
                 facts=[("Separate parts", "35"), ("Moving controls", "15"), ("Length", "816 mm"), ("Finishes", "Black, Tan, Olive")]),
            dict(id="zk47", name="ZK-47", finish="Walnut", about="A classic 7.62 rifle with wooden furniture and a curved steel magazine.",
                 facts=[("Separate parts", "35"), ("Moving controls", "14"), ("Length", "880 mm"), ("Finishes", "Walnut, Birch")]),
            dict(id="zr7", name="ZR-7", finish="Black", about="A 5.56 rifle with a removable lower handguard and a sliding stock.",
                 facts=[("Separate parts", "36"), ("Moving controls", "17"), ("Length", "886 mm"), ("Finishes", "Black, Tan, Olive")]),
        ],
        features=[
            ("Every rifle comes apart", ["165 separate, named parts across the five rifles",
                                         "Pull a whole rifle apart with one slider",
                                         "Hide or show any part by name"]),
            ("Every control moves", ["68 moving controls: bolts, triggers, hammers, magazines, sights, selectors and more",
                                     "Fire one, fire a burst, rack and reload on every rifle",
                                     "Folding stocks on the ZK-12 and ZN-2; covers that open on the ZK-12 and ZK-47"]),
            ("Holds up close", ["4K Base Color, Normal and Mask Map textures",
                                "15 finishes: tan, black, olive and plum, plus walnut and birch on the ZK-47",
                                "Fictional names and markings throughout"]),
            ("Ready to place", ["15 prefabs, one for each finish",
                                "Four levels of detail on every rifle",
                                "One script per rifle with a slider for every moving part, and calls such as Fire, Charge and Reload"]),
            ("A workshop to show them in", ["Look, Take apart, Action and Light: four pages in one interactive scene",
                                            "Turn the rifle, pull parts and aim the bench lamp with the mouse",
                                            "A menu command adds your own weapon to the workshop"]),
            ("Good to know", ["The actions are scripted: no animation clips, arms, sounds, muzzle effects or attachments",
                              "Parts are made for their own rifle and do not swap between rifles",
                              "Prefabs have no colliders, so you add the shape your game needs"]),
        ],
        gallery=[("cover", "Assault Rifles Pack cover: five rifles standing on a workbench", "whole"),
                 ("01_five_rifles", "Five assault rifles in one pack"), ("02_take_apart", "Every rifle comes apart into its separate parts"),
                 ("03_workshop", "The interactive workshop"), ("04_controls", "Every control responds"),
                 ("05_moving_parts", "Moving parts up close"), ("06_zr15", "ZR-15"), ("07_zk12", "ZK-12"), ("08_zn2", "ZN-2"),
                 ("09_zk47", "ZK-47"), ("10_zr7", "ZR-7"), ("11_finishes", "All 15 finishes"),
                 ("15_part_names", "Take apart: every part with its name"), ("16_part_focus", "A closer look at one part"),
                 ("17_lamp_page", "Aim the bench lamp"), ("22_hdrp_urp", "The same workshop in HDRP and URP"),
                 ("23_workshop_line_up", "The five rifles in the workshop")],
        specs=[("Unity", "Unity 6"), ("Render pipelines", "HDRP & URP (no Built-in)"), ("Dependency", "Input System"),
               ("Contents", "5 rifles, 15 prefabs, 165 parts"), ("Textures", "4096 x 4096, PBR metallic"), ("Demo scene", "Weapon Showcase workshop")],
        note="Original designs with fictional names and markings. Not affiliated with, endorsed by or licensed by any firearm "
             "manufacturer. Studio images and the 3D viewer show renders of the included models and textures; workshop "
             "images are captured in Unity.",
    ),
    dict(
        # Not on the store yet, like the rifles: when it is live, fill in store= and drop status=.
        # Texts follow Publishing/HandgunPack/AssetStore_Listing.md. No price here until it is on the store.
        slug="handguns", name="Handguns Pack", sub="FPS Pistols for HDRP & URP", noun="handgun",
        store="", version="1.0", status="Coming soon", hero="thumbnail", social="social",
        pipelines=["HDRP", "URP"],
        tag="Five realistic pistols you can fire, reload and take apart, and a workshop scene to show them in.",
        lead="Slides run back, triggers pull, safeties click over and magazines drop. Every moving piece is its own "
             "object, so you can pose it, script it or animate it your way. Five handguns, 88 separate parts, 15 "
             "finishes and 4K textures, for HDRP and URP.",
        videos=[],
        spin=[
            dict(id="zg45", name="ZG-45", finish="Blued", about="A steel .45 pistol with a swinging hammer, a grip safety and checkered grip panels.",
                 facts=[("Separate parts", "20"), ("Moving controls", "8"), ("Length", "219 mm"), ("Finishes", "Blued, Stainless, Two-tone")]),
            dict(id="zs9", name="ZS-9", finish="Black", about="A 9 mm pistol with a low slide, a railed frame and a safety blade in the trigger.",
                 facts=[("Separate parts", "17"), ("Moving controls", "5"), ("Length", "213 mm"), ("Finishes", "Black, Tan, Olive")]),
            dict(id="zv18", name="ZV-18", finish="Olive", about="A slab-sided 9 mm pistol with a fixed barrel, a light frame and a button safety.",
                 facts=[("Separate parts", "15"), ("Moving controls", "6"), ("Length", "208 mm"), ("Finishes", "Black, Nickel, Olive")]),
            dict(id="zp15", name="ZP-15", finish="Silver", about="A 9 mm target pistol with an outside hammer, a red front sight and a pull-down trigger guard.",
                 facts=[("Separate parts", "18"), ("Moving controls", "7"), ("Length", "205 mm"), ("Finishes", "Black, Silver, Sand")]),
            dict(id="zm20", name="ZM-20", finish="Tan", about="A full-size 9 mm service pistol with a removable sight plate and an accessory rail.",
                 facts=[("Separate parts", "18"), ("Moving controls", "7"), ("Length", "204 mm"), ("Finishes", "Tan, Black, Two-tone")]),
        ],
        features=[
            ("Every handgun comes apart", ["88 separate, named parts across the five handguns",
                                           "Pull a whole handgun apart with one slider",
                                           "Reach any part by its name in code"]),
            ("Every control moves", ["33 moving controls: slides, triggers, hammers, safeties, magazines and more",
                                     "Fire, rack and reload on every handgun",
                                     "The slide stays open after the last round"]),
            ("Holds up close", ["4K Base Color, Normal and Mask Map textures",
                                "15 finishes, from blued steel and nickel to tan, sand and olive",
                                "Fictional names and markings throughout"]),
            ("Ready to place", ["15 prefabs, one for each finish, at real-world scale",
                                "Four levels of detail on every handgun",
                                "One script for all five, with a slider for each movement and calls such as Fire, Rack and Reload",
                                "Marker points for the muzzle, ejection port, magazine, both hands and the aiming line"]),
            ("A workshop to show them in", ["Look, Take apart, Action and Light: four pages in one interactive scene",
                                            "Turn the handgun, pull parts and aim the bench lamp with the mouse",
                                            "Shared by our weapon packs: import another one and its weapons join the rack"]),
            ("Good to know", ["The actions are scripted: no animation clips, arms, sounds, muzzle effects or attachments",
                              "Parts are made for their own handgun and do not swap between handguns",
                              "Prefabs have no colliders, so you add the shape your game needs"]),
        ],
        gallery=[("cover", "Handguns Pack cover: five pistols hanging on a workshop pegboard", "whole"),
                 ("01_five_handguns", "Five handguns in one pack"), ("02_take_apart", "Every handgun comes apart into its separate parts"),
                 ("03_workshop", "The interactive workshop"), ("04_controls", "Every control responds"),
                 ("05_moving_parts", "Moving parts up close"), ("06_zs9", "ZS-9"), ("07_zg45", "ZG-45"), ("08_zv18", "ZV-18"),
                 ("09_zp15", "ZP-15"), ("10_zm20", "ZM-20"), ("11_finishes", "All 15 finishes"),
                 ("12_close_zg45", "Engraving, scratches and checkered wood"), ("14_part_names", "Take apart: every part with its name"),
                 ("15_part_focus", "A closer look at one part"), ("19_hdrp_urp", "The same workshop in HDRP and URP"),
                 ("23_workshop_scene", "The five handguns in the workshop")],
        specs=[("Unity", "Unity 6"), ("Render pipelines", "HDRP & URP (no Built-in)"), ("Contents", "5 handguns, 15 prefabs, 88 parts"),
               ("Textures", "4096 x 4096, PBR metallic"), ("Demo scene", "Weapon Showcase workshop"), ("Manual", "13-page PDF")],
        note="Original models inspired by modern and classic pistols, with fictional names and markings. Not affiliated with, "
             "endorsed by or licensed by any firearm manufacturer. Studio images and the 3D viewer show renders of the included "
             "models and textures; workshop images are captured in Unity.",
    ),
    dict(
        # The first asset for Unreal Engine: engine="Unreal Engine" makes its buttons say Fab instead of the Asset Store.
        # Submitted on Fab 2026-12-31: when it is live, fill in store= and drop status=. No price here until then.
        # Texts follow Publishing/HandgunPackVol2/Fab_Listing.md.
        slug="handguns-vol2", name="Handguns Pack Vol.2", sub="Rigged FPS Pistols for Unreal Engine", noun="handgun",
        engine="Unreal Engine", store="", version="1.0", status="Coming soon", hero="thumbnail", social="social",
        pipelines=["Unreal Engine 5"], chipset=("Unreal Engine 5",),
        tag="Five realistic, fully rigged pistols with 71 weapon animations, and a workshop map to try them in.",
        lead="Slides run back, triggers pull, hammers fall, safeties click over and magazines drop. Every moving piece has its "
             "own bone, so you can play the included animations or drive the parts yourself. Five handguns, 14 finishes and "
             "4K textures, for Unreal Engine 5.7 and 5.9.",
        videos=[],
        spin=[
            dict(id="zt9", name="ZT-9", finish="Two-tone", about="An all-metal 9 mm match pistol with a low slide, an outside hammer and a safety lever on both sides.",
                 facts=[("Separate parts", "16"), ("Animations", "16"), ("Length", "214 mm"), ("Finishes", "Two-tone, Silver, Black, Black and blue")]),
            dict(id="zd17", name="ZD-17", finish="Tan", about="A polymer-framed 9 mm service pistol with a safety blade in the trigger.",
                 facts=[("Separate parts", "13"), ("Animations", "11"), ("Length", "207 mm"), ("Finishes", "Black, Tan, Green")]),
            dict(id="zx9", name="ZX-9", finish="Grey", about="A 9 mm pistol with a turning barrel, a hammer and a safety on the slide.",
                 facts=[("Separate parts", "14"), ("Animations", "17"), ("Length", "196 mm"), ("Finishes", "Black, Tan, Grey")]),
            dict(id="zl9", name="ZL-9", finish="Green", about="A slim 9 mm pistol with a very low slide.",
                 facts=[("Separate parts", "12"), ("Animations", "11"), ("Length", "195 mm"), ("Finishes", "Black, Tan, Green")]),
            dict(id="zenonpistol", name="Zenon Pistol", finish="Two-tone", about="A 9 mm pistol with a compensator, a hammer and a thumb safety.",
                 facts=[("Separate parts", "11"), ("Animations", "16"), ("Length", "194 mm"), ("Finishes", "Two-tone")]),
        ],
        features=[
            ("Rigged and animated", ["71 weapon animations: fire, last shot, rack, reload, magazine out and in, take apart and more",
                                     "One bone for each of the 66 parts",
                                     "60 frames a second, in place, no root motion"]),
            ("Works out of the box", ["A working Blueprint for every handgun: Fire, Pull Slide, Reload, Take Apart",
                                      "It counts rounds and locks the slide open on an empty magazine",
                                      "The magazine can come out while the slide is locked back"]),
            ("Holds up close", ["4K Base Color, Normal and packed Occlusion, Roughness and Metallic textures",
                                "14 finishes, from two-tone and silver to tan, green and blue",
                                "Fictional names and markings throughout"]),
            ("Ready for your project", ["Real-world scale, all facing the same way",
                                        "Sockets for the muzzle, ejection port, magazine well, both hands, the aiming line and the accessory rail",
                                        "Five loose magazines with collision, to drop or pick up",
                                        "Four levels of detail on every handgun"]),
            ("A workshop to try them in", ["Press Play and click any of the 14 pistols on the pegboard",
                                           "Pull the trigger, hold the slide back, take the magazine out",
                                           "Take the whole pistol apart, then hang it back on the board"]),
            ("Good to know", ["The animations move the weapon only: no arms, sounds, muzzle effects or attachments",
                              "Damage, projectiles and character code are not included",
                              "Parts are made for their own handgun and do not swap between handguns"]),
        ],
        gallery=[("cover", "Handguns Pack Vol.2 cover: five pistols in a dark studio"), ("01_all_finishes", "All 14 finishes"),
                 ("02_hands_on", "Pick them up and try them in the workshop map"), ("03_animations", "71 weapon animations"),
                 ("04_take_apart", "Every handgun comes apart"), ("05_zt9", "ZT-9"), ("06_zd17", "ZD-17"), ("07_zx9", "ZX-9"),
                 ("08_zl9", "ZL-9"), ("09_zenon_pistol", "Zenon Pistol"), ("10_close", "Engraving, scratches and textured grips up close"),
                 ("11_sockets", "Sockets in place on every handgun"), ("12_detail_levels", "Four levels of detail"),
                 ("14_workshop_map", "The workshop map is included"), ("15_contents", "What is in the pack")],
        specs=[("Unreal Engine", "5.7 and 5.9"), ("Platform", "Windows"), ("Contents", "5 handguns, 71 animations, 8 Blueprints"),
               ("Textures", "4096 x 4096, PBR metallic"), ("Demo map", "Interactive workshop"), ("Manual", "15-page PDF")],
        note="Original models inspired by modern pistols, with fictional names and markings. Not affiliated with, endorsed by or "
             "licensed by any firearm manufacturer. Gallery images are captured in Unreal Engine; the 3D viewer shows renders of "
             "the included models and textures.",
    ),
]

UPCOMING = [
    dict(slug="dustfall", name="Dustfall", sub="Sand, Dust & Sandstorms for HDRP", pipelines=["HDRP"],
         status="In development",
         tag="Sand that takes footprints and tire tracks, dust on every surface, and towering sandstorms."),
    dict(slug="amberfall", name="Amberfall", sub="Autumn Leaves & Seasonal Foliage for HDRP & URP",
         pipelines=["HDRP", "URP"], status="In development",
         tag="Autumn leaves that fall, gather and drift through your scenes as the season turns."),
]

# ---------------------------------------------------------------- P_Zenos
# Its own site inside the site (pzenos.html). Shots are img/pzenos/NN.webp, numbered in filename order by
# tools/prepare_zenos.py from F:/P_ZeonVer1/Screenshots. Edit any text below, then rebuild.
PZ_SLOGAN = "The One that Started it All"
PZ_SHOTS = {
    0: "Close-up", 1: "Close-up", 2: "Face to face", 3: "Ready to go", 4: "Over the shoulder", 5: "Into the sun",
    6: "Going prone", 7: "Rifle up", 8: "Swimming", 9: "Cutting through the surface", 10: "Under the surface",
    11: "Diving deep", 12: "Underwater", 13: "At the water's edge", 14: "Ladder climb",
    15: "Climbing out of the water", 16: "Swimming the pool", 17: "Balance beam", 18: "Holding a breath",
    19: "Boat on open water", 20: "Full throttle", 21: "At the wheel", 22: "The wake from above", 23: "On the move",
    24: "Explosion", 25: "The horse", 26: "Up against the wall", 27: "Into the light", 28: "Laser sight",
}
PZ_HERO = [5, 14, 21, 11, 24, 25, 7]          # hero slideshow, in order
PZ_STORY_SHOT = 2
PZ_BIG = {5, 11, 21, 24, 14}                  # larger tiles in the photo grid
PZ_WINDOWS = [                                # (id, tab, title, text, shots)
    ("water", "Water", "Into the water", "Swim the surface, then dive below it and hold your breath.", [9, 8, 11, 12, 18, 16]),
    ("climb", "Climb", "Up and over", "Ladders, walls, ledges and narrow beams.", [14, 15, 26, 17, 13]),
    ("boats", "Boats", "Open water", "Take the wheel and cut across the waves.", [21, 19, 20, 22]),
    ("ride", "Ride", "Saddle up", "A horse for the long road.", [25]),
    ("action", "Action", "Under fire", "Aim, fire and get clear of the blast.", [24, 7, 28, 6]),
    ("hero", "Hero", "The hero", "Up close with the one who started it all.", [2, 0, 3, 4, 5, 27, 23]),
]
PZ_VIDEOS = []                                # add (youtube_id, title, note) when the first devlog is up
PZ_STATS = [("Unity 6", "Engine"), ("HDRP", "Pipeline"), ("Ray tracing", "Lighting"), ("In development", "Status")]

def pz_img(n, thumb=False):
    return f"img/pzenos/{n:02d}{'_thumb' if thumb else ''}.webp"

def _window_avif(n):
    return f'data-avif="{srcset(pz_img(n), 640)}"' if avif(pz_img(n), 1920) else ""

def letters(word, cls="pz-word"):
    """A word split into letters for staggered animation; screen readers get the whole word."""
    return (f'<span class="{cls}"><span class="pz-sr">{escape(word)}</span>' +
            "".join(f'<span aria-hidden="true" style="--i:{i}">{escape(c)}</span>' for i, c in enumerate(word)) +
            "</span>")

def _at(r, deg):
    return f"{50 + r * math.sin(math.radians(deg)):.2f} {50 - r * math.cos(math.radians(deg)):.2f}"

_TICKS = '<path d="' + "".join(f"M{_at(44.5, i * 10)}L{_at(40.5 if i % 3 == 0 else 42.5, i * 10)}" for i in range(36)) + '"/>'
EMBLEM = (
    '<svg class="pz-emblem" viewBox="0 0 100 100" aria-hidden="true" focusable="false">'
    '<circle class="pz-ring" cx="50" cy="50" r="46" transform="rotate(-90 50 50)"/>'
    '<circle class="pz-ring2" cx="50" cy="50" r="38"/>'
    f'<g class="pz-ticks">{_TICKS}</g>'
    '<g class="pz-star"><path d="M50 13 L55.5 44.5 L87 50 L55.5 55.5 L50 87 L44.5 55.5 L13 50 L44.5 44.5Z"/>'
    '<path class="pz-star2" d="M50 28 L52.5 47.5 L72 50 L52.5 52.5 L50 72 L47.5 52.5 L28 50 L47.5 47.5Z" transform="rotate(45 50 50)"/></g>'
    '<circle class="pz-hub" cx="50" cy="50" r="4.5"/></svg>'
)
_WAVE = "M0 30 Q150 0 300 30 T600 30 T900 30 T1200 30 V60 H0Z"
_BUBBLES = "".join(f'<i style="--x:{x}%;--s:{s}px;--d:{d}s;--w:{w}s"></i>' for x, s, d, w in [
    (6, 10, 3.4, 0), (14, 6, 2.8, .6), (22, 14, 4.2, .2), (31, 8, 3.1, 1.1), (39, 5, 2.6, .4), (47, 12, 3.8, .9),
    (55, 7, 2.9, .1), (63, 16, 4.6, .7), (71, 6, 2.7, 1.3), (78, 10, 3.5, .3), (86, 8, 3.0, .8), (93, 13, 4.0, .5)])

def gate(state=""):
    cls = f"pz-gate {state}".strip()
    return (f'<div class="{cls}" id="pz-gate" aria-hidden="true">'
            f'<div class="pz-water"><svg class="pz-wave back" viewBox="0 0 1200 60" preserveAspectRatio="none"><path d="{_WAVE}"/></svg>'
            f'<svg class="pz-wave" viewBox="0 0 1200 60" preserveAspectRatio="none"><path d="{_WAVE}"/></svg></div>'
            f'<div class="pz-bubbles">{_BUBBLES}</div>'
            f'<div class="pz-gate-core">{EMBLEM}{letters("P_ZENOS")}<p class="pz-slogan">{escape(PZ_SLOGAN)}</p></div></div>')

def chips(a):
    return '<div class="chips">' + "".join(
        f'<span class="chip{" on" if p in a["pipelines"] else ""}">{p}</span>'
        for p in a.get("chipset", ("HDRP", "URP"))) + "</div>"

def shop(a):
    """Where the asset is sold, as it reads in a sentence."""
    return "Fab" if a.get("engine") else "the Asset Store"

def store_button(a, label):
    if a["store"]:
        return f'<a class="btn btn-primary" href="{a["store"]}" target="_blank" rel="noopener">{label}</a>'
    return '<span class="btn btn-soon" aria-disabled="true">Coming soon to ' + shop(a) + "</span>"

SNOW_BTN = (
    '<button class="snow-toggle" type="button" aria-label="Falling snow" aria-pressed="true" title="Turn the snow off">'
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    + "".join(f'<path transform="rotate({r} 12 12)" d="M12 2.5v19M12 5.5 9.6 3.4M12 5.5l2.4-2.1M12 18.5l-2.4 2.1M12 18.5l2.4 2.1"/>'
              for r in (0, 60, 120)) + "</svg></button>")

def accent(a):
    return f' style="--accent:{ACCENT[a["slug"]]}"' if a["slug"] in ACCENT else ""

def clip(text, n=158):
    """Shorten text for a meta description at a word boundary, so search results never end mid-word."""
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0].rstrip(",.;:—-") + "…"

def jsonld(*items):
    """Structured data for search engines (schema.org). Only facts that are already on the page."""
    data = items[0] if len(items) == 1 else {"@context": "https://schema.org", "@graph": list(items)}
    if len(items) == 1:
        data = {"@context": "https://schema.org", **data}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"

ORG = {"@type": "Organization", "@id": URL + "#org", "name": "Jamzey St.", "url": URL, "logo": URL + "favicon.png",
       "email": EMAIL, "sameAs": [h for h, _ in FIND_ME if h]}

def crumbs(name, path):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Jamzey St.", "item": URL},
        {"@type": "ListItem", "position": 2, "name": name, "item": URL + path}]}

def head(title, desc, path="", image="", ld="", videos=False, robots="", css=()):
    return f"""<!doctype html>
<html lang="en"{' class="festive"' if SNOW else ""}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">{f'''
<meta name="robots" content="{robots}">''' if robots else f'''
<link rel="canonical" href="{URL}{path}">'''}
<meta property="og:site_name" content="Jamzey St.">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}{path}">
<meta property="og:image" content="{URL}img/{image or ('social' if not path else path.replace('.html', '') + '/card')}.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#E9E7DA">{'''
<link rel="dns-prefetch" href="https://i.ytimg.com">''' if videos else ""}
<script>document.documentElement.classList.add("js");try{{if(localStorage.getItem("theme")==="dark"){{document.documentElement.dataset.theme="dark";document.querySelector('meta[name="theme-color"]').content="#141312"}}}}catch(e){{}}</script>
<script>try{{if(sessionStorage.getItem("pz-nav")==="jamzey"&&!matchMedia("(prefers-reduced-motion: reduce)").matches)document.documentElement.classList.add("jz-arrive")}}catch(e){{}}</script>
<link rel="icon" href="favicon-48.png" sizes="48x48" type="image/png">
<link rel="preload" href="fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/style.min.css?v={VER}">
<link rel="stylesheet" href="css/gate.min.css?v={VER}">{"".join(f'{chr(10)}<link rel="stylesheet" href="css/{c}.min.css?v={VER}">' for c in css)}{chr(10) + ld if ld else ""}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="progress" aria-hidden="true"></div>
<header class="top">
  <div class="wrap">
    <a class="brand" href="index.html"><img src="img/mark.webp" alt="" width="28" height="34" decoding="async">Jamzey St.</a>
    <button class="menu-btn" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
    <nav class="nav">
      <a href="index.html#assets">Assets</a>
      <a href="index.html#videos">Videos</a>
      <a href="index.html#about">About</a>
      <a href="documentation.html">Docs</a>
      <a href="work.html">Work with me</a>
      <a class="nav-pz" href="pzenos.html" data-zenos>P_Zenos</a>
      {ext(PATREON, "Patreon")}{(chr(10) + "      " + ext(DISCORD, "Discord")) if DISCORD else ""}
      {ext(STORE, "Asset Store", "btn btn-primary btn-small")}
    </nav>
    {SNOW_BTN if SNOW else ""}
    <button class="theme-toggle" type="button" aria-label="Night mode" aria-pressed="false" title="Switch to night mode">
      <span class="tt-sky" aria-hidden="true"><i class="tt-cloud c1"></i><i class="tt-cloud c2"></i><i class="tt-star s1"></i><i class="tt-star s2"></i><i class="tt-star s3"></i><i class="tt-star s4"></i></span>
      <span class="tt-knob" aria-hidden="true"><svg class="tt-icon" viewBox="0 0 24 24">
        <mask id="tt-moon"><rect width="24" height="24" fill="#fff"/><circle class="tt-bite" cx="17.5" cy="7" r="6.5" fill="#000"/></mask>
        <g mask="url(#tt-moon)"><circle class="tt-core" cx="12" cy="12" r="5"/></g>
        <path class="tt-rays" d="M12 1.8v2.4M12 19.8v2.4M1.8 12h2.4M19.8 12h2.4M4.8 4.8l1.7 1.7M17.5 17.5l1.7 1.7M4.8 19.2l1.7-1.7M17.5 6.5l1.7-1.7"/>
      </svg></span>
    </button>
  </div>
</header>
"""

FOOT = f"""<footer>
  <div class="wrap">
    <div>
      <a class="brand" href="index.html"><img src="img/mark.webp" alt="" width="28" height="34" decoding="async">Jamzey St.</a>
      <p class="blurb">Weather, surface and VFX tools for Unity. Built and tested in Unity 6.</p>
    </div>
    <div>
      <h4>Assets</h4>
      <ul>{"".join(f'<li><a href="{a["slug"]}.html">{a["name"]}</a></li>' for a in ASSETS)}<li><a href="pzenos.html" data-zenos>P_Zenos</a></li><li><a href="documentation.html">Documentation</a></li></ul>
    </div>
    <div>
      <h4>Find me</h4>
      <ul>
        {"".join(f"<li>{ext(h, t)}</li>" for h, t in FIND_ME if h)}
        <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
      </ul>
    </div>
    <p class="fine">© 2026 Jamzey St. Unity is a trademark of Unity Technologies and Unreal is a trademark of Epic Games; this site is not affiliated with either.</p>
  </div>
</footer>
<button class="to-top" type="button" aria-label="Back to top"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button>
<template id="pz-gate-tpl">{gate()}</template>
<script src="js/app.min.js?v={VER}"></script>{f'''
<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>''' if GOATCOUNTER else ""}
</body>
</html>
"""

def video(vid, title, note):
    cap = f'<figcaption>{escape(title)}<small>{escape(note)}</small></figcaption>'
    if vid.endswith(".mp4"):
        card_pic = "img/" + vid.split("/")[1].replace("-trailer.mp4", "") + "/card.webp"
        poster = f'data-poster="{img(card_pic)}"' + (f' data-avif="{avif(card_pic)[-1][1]}"' if avif(card_pic) else "")
        return (f'<figure class="video"><div class="yt-frame"><video controls preload="none" playsinline '
                f'{poster} aria-label="{escape(title)}"><source src="{vid}" type="video/mp4"></video></div>{cap}</figure>')
    return (f'<figure class="video"><button class="yt" data-id="{vid}" aria-label="Play {escape(title)}">'
            f'<span class="play"></span></button>{cap}</figure>')

def card(a, wide=False):
    ribbon = f'<span class="ribbon">Version {escape(a["version"])}</span>' if wide and a.get("version") else ""
    return f"""<a class="card{' wide' if wide else ''}" href="{a['slug']}.html"{accent(a)}>
  <div class="shot">{f'<span class="status">{a["status"]}</span>' if a.get("status") else f'<span class="status">{a["soon"]} coming soon</span>' if a.get("soon") else ""}{picture(f"img/{a['slug']}/card.webp", CARD_SIZES if not wide else "(max-width: 960px) 100vw, 720px", f'''<img src="{img(f"img/{a['slug']}/card.webp")}" alt="{a['name']}" loading="lazy" decoding="async" width="960" height="540">''', 960)}</div>
  <div class="body">
    {ribbon}{chips(a)}
    <h3>{a['name']}</h3>
    <span class="tag">{escape(a['sub'])}</span>
    <p>{escape(a['tag'])}</p>
    <span class="more">View asset <i>→</i></span>
  </div>
  <span class="glare" aria-hidden="true"></span>
</a>"""

def doc_url(a):
    path = f"docs/{a['slug']}.pdf"
    assert a["slug"] in DOCS and os.path.exists(os.path.join(SITE, path)), f"{a['name']} has no manual: add {path} and its DOCS entry"
    return path

def doc_card(a):
    ver, pages = DOCS[a["slug"]]
    return f"""<a class="card" href="{doc_url(a)}" target="_blank" rel="noopener"{accent(a)}>
  <div class="shot">{picture(f"img/{a['slug']}/card.webp", CARD_SIZES, f'''<img src="{img(f"img/{a['slug']}/card.webp")}" alt="" loading="lazy" decoding="async" width="960" height="540">''', 960)}</div>
  <div class="body">
    <h3>{a['name']}</h3>
    <span class="tag">{escape(a['sub'])}</span>
    <p>Manual {ver}{' (coming soon)' if a.get('soon') else ''} · {pages} pages · PDF</p>
    <span class="more">Read the manual <i>→</i></span>
  </div>
  <span class="glare" aria-hidden="true"></span>
</a>"""

def documentation():
    return head("Documentation · Jamzey St.", "Read the manual of every Jamzey St. asset for Unity and Unreal Engine online: setup, settings, "
                "scripting and troubleshooting.", "documentation.html", image="social",
                ld=jsonld(ORG, crumbs("Documentation", "documentation.html"))) + f"""
<main id="main">
<section id="manuals">
  <div class="wrap">
    <div class="sec-head">
      <div><div class="kicker">Documentation</div><h1>The <em>manuals</em></h1></div>
      <p>Every asset's full manual, free to read before you buy.</p>
    </div>
    <div class="cards{' two' if len(ASSETS) % 3 else ''}">
{"".join(doc_card(a) for a in ASSETS)}
    </div>
    <div class="channel"><a class="btn btn-ghost" href="mailto:{EMAIL}">Question the manual doesn't answer? Email me</a></div>
  </div>
</section>
</main>
""" + FOOT

def teaser(a):
    return f"""<a class="card soon {a['slug']}" href="{PATREON}" target="_blank" rel="noopener">
  <div class="shot teaser"><span class="status">{a['status']}</span><strong>{a['name']}</strong></div>
  <div class="body">
    {chips(a)}
    <span class="tag">{escape(a['sub'])}</span>
    <p>{escape(a['tag'])}</p>
    <span class="more">Follow progress on Patreon <i>→</i></span>
  </div>
  <span class="glare" aria-hidden="true"></span>
</a>"""

def reel():
    """The hero showreel: every asset's card image on a slow loop. The copy is hidden from screen readers."""
    def item(a, hidden):
        attrs = ' tabindex="-1" aria-hidden="true"' if hidden else ""
        shot = (f'<img src="{img(f"img/{a["slug"]}/card.webp")}" alt="" width="960" height="540" decoding="async" draggable="false"'
                f'{" loading=\"lazy\"" if hidden else ""}>')
        return (f'<a class="reel-item" href="{a["slug"]}.html" draggable="false"{accent(a)}{attrs}>'
                + picture(f"img/{a['slug']}/card.webp", CARD_SIZES, shot, 960) +
                f'<span>{escape(a["name"])}<small>{escape(a["sub"])}</small></span></a>')
    return ('<div class="reel" role="region" aria-label="All assets. Drag or swipe to scroll."><div class="reel-track">' + "".join(item(a, False) for a in ASSETS) +
            "".join(item(a, True) for a in ASSETS) + "</div></div>")

def index():
    # One video per asset on the homepage (its main trailer); updates stay on the product pages.
    vids = [a["videos"][0] for a in sorted(ASSETS, key=lambda a: bool(a["store"])) if a["videos"]]
    live = sum(1 for a in ASSETS if a["store"] and not a.get("engine"))
    return head("Jamzey St. · Weather, surfaces & VFX for Unity",
                "Drop-in environment tools for Unity: deformable snow, rain and wet surfaces, spreading fire, and "
                "silhouette parallax occlusion mapping for HDRP and URP.",
                ld=jsonld(ORG, {"@type": "WebSite", "@id": URL + "#site", "name": "Jamzey St.", "url": URL,
                                "publisher": {"@id": URL + "#org"}},
                          {"@type": "ItemList", "name": "Jamzey St. assets for Unity and Unreal Engine", "itemListElement": [
                              {"@type": "ListItem", "position": i + 1, "url": f"{URL}{a['slug']}.html", "name": a["name"]}
                              for i, a in enumerate(ASSETS)]}),
                videos=True) + f"""
<main id="main">
<section class="hero">
  <img class="blocks blocks-left" src="img/blocks-left.svg" alt="" width="345" height="274" decoding="async">
  <img class="blocks blocks-right" src="img/blocks-right.svg" alt="" width="566" height="562" decoding="async">
  <div class="wrap">
    {f'<a class="news" href="{NEWS[2]}"><b>{escape(NEWS[0])}</b>{escape(NEWS[1])} <i>→</i></a>' if NEWS else ""}
    <span class="eyebrow">Jamzey St.</span>
    <h1>Weather, surfaces <em>&amp;</em> VFX</h1>
    <p class="lead">Drop-in environment tools for Unity. Snow that takes footprints, rain that soaks every surface,
      fire that spreads and chars, and relief with real depth, all dropping into your existing scenes.</p>
    <div class="cta">
      <a class="btn btn-primary" href="#assets">Browse assets <span class="arr">→</span></a>
      <a class="btn btn-ghost" href="#videos">Watch the trailers</a>
    </div>
  </div>
  {reel()}
</section>
<div class="facts">
  <span>{live} assets on the Unity Asset Store</span>
  <span>Built for Unity 6</span>
  <span>HDRP &amp; URP</span>
  <span>Demo scenes + full documentation</span>
</div>

<section id="assets">
  <div class="wrap">
    <div class="sec-head" data-anim="up">
      <div><div class="kicker">Asset Store</div><h2>The <em>assets</em></h2></div>
      <p>Each package drops into an existing scene, ships with playable demos, and is documented for people who'd
        rather build their game than read a manual.</p>
    </div>
    <div class="cards{' bento' if len(ASSETS) % 2 else ' two'}" data-anim="stagger">
{"".join(card(a, wide=(i == 0 and len(ASSETS) % 2 == 1)) for i, a in enumerate(ASSETS))}
    </div>
  </div>
</section>

<section id="pzenos" class="pz-portal">
  <div class="wrap" data-anim="up">
    <a class="pz-portal-link" href="pzenos.html" data-zenos>
      <span class="pz-portal-bg">{picture(pz_img(19), "(max-width: 720px) 690px, (max-width: 1200px) 102vw, 1240px", need=1920, tag=f'''<img src="{pz_img(19)}" alt="" loading="lazy" decoding="async" width="1920" height="1080">''')}</span>
      <span class="pz-portal-in">
        {EMBLEM}
        <span class="pz-portal-kicker">Where it all began</span>
        {letters("P_ZENOS")}
        <span class="pz-slogan">{escape(PZ_SLOGAN)}</span>
        <span class="pz-portal-cta">Enter P_Zenos →</span>
      </span>
    </a>
  </div>
</section>

<section id="upcoming">
  <div class="wrap">
    <div class="sec-head" data-anim="up">
      <div><div class="kicker">In the workshop</div><h2>Coming <em>next</em></h2></div>
      <p>Sand and autumn leaves are on the bench. Patreon members see them first.</p>
    </div>
    <div class="cards{' two' if len(UPCOMING) % 3 else ''}" data-anim="stagger">
{"".join(teaser(a) for a in UPCOMING)}
    </div>
  </div>
</section>

<section id="videos" class="dark">
  <div class="wrap">
    <div class="sec-head" data-anim="up">
      <div><div class="kicker">Videos</div><h2>See them <em>in motion</em></h2></div>
      <p>Trailers and update videos, captured in real time in Unity.</p>
    </div>
    <div class="videos{' lead-wide' if len(vids) % 2 else ''}" data-anim="stagger">
{"".join(video(*v) for v in vids)}
    </div>
    <div class="channel"><a class="btn btn-ghost" href="{YOUTUBE}" target="_blank" rel="noopener">Visit the YouTube channel</a></div>
  </div>
</section>

<section id="about">
  <div class="wrap about">
    <div class="text" data-anim="up">
      <div class="kicker">About</div>
      <h2>Making worlds feel <em>alive</em></h2>
      <p>Jamzey St. is an independent studio making environment tools for Unity: snow that piles up and takes
        footprints, rain that soaks surfaces, fire that spreads and chars, and surfaces with real depth.</p>
      <p>Every package is built and tested in Unity 6, runs on its own original textures, meshes and shaders, and is
        designed to work with the scenes and shaders you already have. Where a demo scene uses third-party art,
        it is openly licensed and credited.</p>
    </div>
    <div class="promises" data-anim="stagger">
      <div class="promise"><i>01</i><div><b>Drop into your scene</b><span>Effects layer onto your existing scene through render passes.</span></div></div>
      <div class="promise"><i>02</i><div><b>Playable demo scenes</b><span>Every feature has a spot in a demo you can walk around in.</span></div></div>
      <div class="promise"><i>03</i><div><b>One-click setup</b><span>Setup Wizards check your project and fix what's missing.</span></div></div>
      <div class="promise"><i>04</i><div><b>Documented & supported</b><span><a href="documentation.html">PDF manuals</a>, a clean C# API, and every message gets read.</span></div></div>
    </div>
  </div>
</section>

<div class="band">
  <div class="wrap" data-anim="up">
    <div>
      <h2>Follow what's next</h2>
      <p>P_Zenos devlogs, work-in-progress builds, behind-the-scenes breakdowns and early looks at upcoming assets.</p>
    </div>
    <div class="cta">
      {ext(PATREON, "Join on Patreon", "btn")}{(chr(10) + "      " + ext(NEWSLETTER, "Get launch emails", "btn btn-ghost")) if NEWSLETTER else ""}{(chr(10) + "      " + ext(DISCORD, "Join the Discord", "btn btn-ghost")) if DISCORD else ""}
      <a class="btn btn-ghost" href="mailto:{EMAIL}">Get in touch</a>
    </div>
  </div>
</div>
</main>
""" + FOOT

def work():
    """The services page. Custom jobs sold through channels we own - never to Asset Store
    customer data, which the Unity Provider Agreement (5.4.2) forbids."""
    enquiry = f"mailto:{EMAIL}?subject=Custom%20work%20enquiry"
    tiers = [
        ("Integration &mdash; from $250", [
            "I drop an existing asset into your project",
            "Tuned to your scene, lighting and target platform",
            "A performance pass on the hardware you actually ship to",
            "Usually half a day to a day"]),
        ("Custom effect &mdash; from $1,200", [
            "A new effect built on top of my systems",
            "Matched to your materials, behaviour and art direction",
            "Written scope and a fixed delivery date before I start",
            "Usually three to seven days"]),
        ("Something bigger", [
            "Weather, surface or VFX systems built from scratch",
            "Source access or team-wide licences",
            "Priced per project once I understand the scope",
            "Tell me what you are building"]),
    ]
    steps = [
        ("You brief me", [
            "Your Unity version and render pipeline",
            "What the effect needs to do, and where it has to run",
            "Your deadline and a rough budget"]),
        ("I quote", [
            "A fixed price and a delivery date, in writing",
            "Or an honest no, if it is not something I should take",
            "No charge for the quote"]),
        ("I build it", [
            "Half up front, the rest on delivery",
            "One round of revisions inside the agreed scope",
            "Delivered as a Unity package with a short written handover"]),
    ]

    def grid(items):
        return "".join(
            f'<div class="feature"><h3>{h}</h3><ul>'
            + "".join(f"<li>{escape(li)}</li>" for li in lis) + "</ul></div>"
            for h, lis in items)

    facts = ["Fixed price, quoted up front", "Unity 6 &middot; HDRP &amp; URP",
             "Two projects a month", "Reply within two working days"]
    specs = [("Minimum job", "$250"), ("Unity", "6.0 LTS or newer preferred"),
             ("Render pipelines", "HDRP &amp; URP"), ("Shortest lead time", "Two weeks"),
             ("Payment", "Half up front, half on delivery"), ("Capacity", "Two projects a month")]

    return head(
        "Work with me · Custom Unity VFX & integrations · Jamzey St.",
        "Custom weather, surface and VFX work for Unity, built on the systems behind FrostFall, "
        "Downpour, Scorch and Carve. Fixed price, quoted up front.",
        "work.html", image="social",
        ld=jsonld(ORG, crumbs("Work with me", "work.html"),
                  {"@type": "Service", "name": "Custom Unity VFX, weather and surface work",
                   "serviceType": "Unity VFX development", "provider": {"@id": URL + "#org"},
                   "url": URL + "work.html", "areaServed": "Worldwide"})) + f"""<main id="main">
<section class="hero">
  <img class="blocks blocks-left" src="img/blocks-left.svg" alt="" width="345" height="274" decoding="async">
  <img class="blocks blocks-right" src="img/blocks-right.svg" alt="" width="566" height="562" decoding="async">
  <div class="wrap">
    <span class="eyebrow">Custom work</span>
    <h1>Work <em>with me</em></h1>
    <p class="lead">I build weather, surface and VFX systems for Unity &mdash; the same tech behind FrostFall,
      Downpour, Scorch and Carve. If you need one of them bent to your project, or something new entirely,
      I take on a small number of custom jobs.</p>
    <div class="cta">
      <a class="btn btn-primary" href="{enquiry}">Start a project <span class="arr">→</span></a>
      <a class="btn btn-ghost" href="index.html#assets">See the assets</a>
    </div>
  </div>
</section>

<div class="facts">{"".join(f"<span>{f}</span>" for f in facts)}</div>

<section>
  <div class="wrap">
    <div class="sec-head" data-anim="up">
      <div><div class="kicker">What I take on</div><h2>Three ways <em>to work</em></h2></div>
      <p>Every job is quoted as a fixed price against a written scope, so you know the cost and the date before
        anything starts.</p>
    </div>
    <div class="features" data-anim="stagger">{grid(tiers)}</div>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">How it works</div><h2>Three <em>steps</em></h2></div></div>
    <div class="features" data-anim="stagger">{grid(steps)}</div>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head" data-anim="up">
      <div><div class="kicker">Before you write</div><h2>The short <em>version</em></h2></div>
      <p>The more of this your first email answers, the faster I can give you a real number.</p>
    </div>
    <dl class="specs" data-anim="stagger">{"".join(f"<div><dt>{t}</dt><dd>{d}</dd></div>" for t, d in specs)}</dl>
    <p style="margin-top:28px;color:var(--muted);max-width:660px;font-size:16px">
      Your project files, your art and anything specific to your game stay yours. Unless you are paying for
      exclusivity, I keep the right to generalise techniques I develop into future assets &mdash; it is written
      into the agreement, so there are no surprises later.
    </p>
    <div style="margin-top:36px"><a class="btn btn-primary" href="{enquiry}">Tell me what you are building</a></div>
  </div>
</section>
</main>
""" + FOOT


_ICON = {"left": "M15 5l-7 7 7 7", "right": "M9 5l7 7-7 7", "up": "M5 15l7-7 7 7", "down": "M5 9l7 7 7-7", "out": "M5 12h14", "in": "M12 5v14M5 12h14",
         "reset": "M4 12a8 8 0 1 0 2.6-5.9M4 4v4.5h4.5"}
_LABEL = {"left": "Turn left", "right": "Turn right", "up": "See more from below", "down": "See more from above", "out": "Zoom out", "in": "Zoom in", "reset": "Reset the view"}

def spin_viewer(a):
    """The model viewer. It gets flat pictures only (tools outside this repository render and pack them), never a mesh or a texture."""
    parts = ["r0", "r1", "r2", "r3", "r4", "apart"]
    data = [{"name": m["name"], "about": m["about"], "facts": m["facts"], "alt": f"{m['name']} in the {m['finish']} finish",
             "poster": img(f"spin/{m['id']}/poster.webp"), "files": {p: img(f"spin/{m['id']}/{p}.pack") for p in parts}} for m in a["spin"]]
    tabs = "".join(f'<button class="v-tab" type="button" aria-pressed="{"true" if i == 0 else "false"}"><img src="{img(f"spin/{m["id"]}/thumb.webp")}" alt="" '
                   f'width="320" height="180" loading="lazy" decoding="async" draggable="false"><span>{escape(m["name"])}</span></button>' for i, m in enumerate(a["spin"]))
    btns = "".join(f'<button type="button" data-do="{k}" aria-label="{_LABEL[k]}" title="{_LABEL[k]}"{" disabled" if k == "out" else ""}>'
                   f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{d}"/></svg></button>' for k, d in _ICON.items())
    first = data[0]
    return f"""<section id="viewer" class="dark">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">3D viewer</div><h2>Turn them <em>around</em></h2></div><p>Pick a {a.get("noun", "rifle")}, drag to turn it, and pull the slider to take it apart.</p></div>
    <div class="viewer">
      <div class="v-tabs">{tabs}</div>
      <div class="v-stage" tabindex="0" role="application" aria-label="{escape(first["name"])}. Drag, or use the arrow keys, to turn it.">
        <img class="v-poster" src="{first["poster"]}" alt="{escape(first["alt"])}" width="1600" height="900" loading="lazy" decoding="async" draggable="false">
        <canvas width="1600" height="900" aria-hidden="true"></canvas>
        <div class="v-load" aria-hidden="true"></div>
        <p class="v-fail" role="status">The views could not be loaded. Check your connection and pick the {a.get("noun", "rifle")} again.</p>
        <p class="v-hint" data-text="Drag to turn · double-click to zoom">Drag to turn · double-click to zoom</p>
      </div>
      <div class="v-bar">
        <div class="v-btns">{btns}</div>
        <div class="v-apart"><button type="button">Take apart</button><input type="range" min="0" max="23" step="1" value="0" aria-label="Take apart"></div>
      </div>
      <div class="v-info">
        <div><h3 class="v-name">{escape(first["name"])}</h3><p class="v-about">{escape(first["about"])}</p></div>
        <dl class="v-facts">{"".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in first["facts"])}</dl>
      </div>
      <p class="v-note">These are rendered views of the models in the pack. © 2026 Jamzey St. All rights reserved: no copying, reuse, 3D reconstruction or AI training.</p>
      <script type="application/json">{json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>
    </div>
  </div>
</section>
"""

def product(a):
    others = [o for o in ASSETS if o is not a]
    gal = a["gallery"]
    bigs = {round(i * len(gal) / max(len(gal) % 4, 1)) for i in range(len(gal) % 4)}   # 2x2 tiles that make the grid come out even
    tiles = "".join(
        f'<button class="{"big" if n in bigs else ""}{" whole" if opt else ""}" data-full="{img(f"img/{a["slug"]}/{f}.webp")}"{largest(f"img/{a["slug"]}/{f}.webp")}>'
        + picture(f"img/{a['slug']}/{f}.webp", BIG_SIZES if n in bigs else TILE_SIZES,
        f'<img src="{img(f"img/{a["slug"]}/{f}_thumb.webp")}"'
        + (f' srcset="{img(f"img/{a["slug"]}/{f}_thumb.webp")} 640w, {img(f"img/{a["slug"]}/{f}.webp")} 1600w"'
           ' sizes="(max-width: 720px) 100vw, (max-width: 960px) 33vw, 580px"' if n in bigs else "")
        + f' alt="{escape(alt)}" loading="lazy" decoding="async" width="640" height="360">', need=1280 if n in bigs else 640, hi=1600 if n in bigs else 640)
        + f'<span class="cap" aria-hidden="true">{escape(alt)}</span></button>'
        for n, (f, alt, *opt) in enumerate(gal))
    store_small = (f'<a class="btn btn-primary btn-small" href="{a["store"]}" target="_blank" rel="noopener">Get {escape(a["name"])}</a>'
                   if a["store"] else "")
    app = {"@type": "SoftwareApplication", "name": a["name"], "alternativeName": f"{a['name']}: {a['sub']}",
           "description": a["tag"], "applicationCategory": "DeveloperApplication",
           "applicationSubCategory": "Unity Asset Store package", "url": f"{URL}{a['slug']}.html",
           "image": f"{URL}img/{a['slug']}/card.jpg", "softwareVersion": a["version"],
           "softwareRequirements": "Unity " + dict(a["specs"]).get("Unity", "6"),
           "publisher": {"@id": URL + "#org"}, "author": {"@id": URL + "#org"}}
    if "spin" in a:
        app["softwareRequirements"] = "Unity 6"
    if "engine" in a:
        app["applicationSubCategory"] = f"{a['engine']} asset pack"
        app["softwareRequirements"] = f"{a['engine']} " + dict(a["specs"])[a["engine"]]
    if a["store"]:
        app["installUrl"] = a["store"]
    if a.get("social"):
        app["image"] = f"{URL}img/{a['slug']}/{a['social']}.jpg"
    vids = a["videos"]
    return head(f"{a['name']} · {a['sub']} · Jamzey St.", clip(a["tag"] + " " + a["lead"]),
                f"{a['slug']}.html", image=f"{a['slug']}/{a['social']}" if a.get("social") else "", ld=jsonld(ORG, app, crumbs(a["name"], f"{a['slug']}.html")),
                videos=any(not v[0].endswith(".mp4") for v in a["videos"]), css=("viewer",) if "spin" in a else ()) + f"""
<main id="main"{accent(a)}>
<section class="p-hero">
  <div class="wrap">
    <div>
      <a class="crumb" href="index.html#assets">← All assets</a>
      <div class="chips">{chips(a)[len('<div class="chips">'):-len("</div>")]}<span class="chip ver">v{escape(a["version"])}</span>{f'<span class="chip ver">v{escape(a["soon"])} coming soon</span>' if a.get("soon") else ""}</div>
      <h1 style="margin-top:16px">{a['name']}</h1>
      <p class="sub">{escape(a['sub'])}</p>
      <p class="lead">{escape(a['lead'])}</p>
      <div class="cta">
        {store_button(a, f"Get it on {shop(a)}")}
        {ext(a["demo"], a.get("demo_label", "Try the free demo"), "btn btn-ghost") if a.get("demo") else ""}
        {'<a class="btn btn-ghost" href="#viewer">Open the 3D viewer</a>' if "spin" in a else ""}{'<a class="btn btn-ghost" href="#video">Watch the trailer</a>' if vids else ""}
        {ext(doc_url(a), "Documentation", "btn btn-ghost")}
      </div>
    </div>
    <div class="shot tilt">{picture(f"img/{a['slug']}/{a.get('hero', a['gallery'][0][0])}.webp", HERO_SIZES, need=960 if a.get('hero') == 'card' else 1280, tag=f'''<img src="{img(f"img/{a['slug']}/{a.get('hero', a['gallery'][0][0])}.webp")}" alt="{escape(a['name'] + ' – ' + a['sub'])}" width="1600" height="900" fetchpriority="high" decoding="async">''', lo=640)}</div>
  </div>
</section>

<nav class="p-nav" aria-label="On this page">
  <div class="wrap">
    <b>{escape(a['name'])}</b>
    {'<a href="#viewer">3D viewer</a>' if "spin" in a else ""}{'<a href="#video">Video</a>' if vids else ""}<a href="#features">Features</a><a href="#gallery">Gallery</a><a href="#specs">Requirements</a>{ext(doc_url(a), "Documentation")}
    {store_small}
  </div>
</nav>

{spin_viewer(a) if "spin" in a else ""}{f"""<section id="video" class="dark">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">Video</div><h2>{a['name']} <em>in motion</em></h2></div></div>
    <div class="videos{' one' if len(vids) == 1 else ''}" data-anim="stagger">
{"".join(video(*v) for v in vids)}
    </div>
  </div>
</section>
""" if vids else ""}
<section id="features">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">Features</div><h2>What's <em>inside</em></h2></div></div>
    <div class="features" data-anim="stagger">
{"".join(f'<div class="feature{" wide" if i == 0 and "new" in a else ""}"><h3>{escape(t)}</h3><ul>{"".join(f"<li>{escape(x)}</li>" for x in items)}</ul></div>' for i, (t, items) in enumerate(([(a["new"][0] + (" · Coming soon" if a.get("soon") else ""), a["new"][1])] if "new" in a else []) + a['features']))}
    </div>
  </div>
</section>

<section id="gallery" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">Gallery</div><h2>Screenshots</h2></div><p>Click any shot to view it full size. Use the arrow keys, or swipe, to move between them.</p></div>
    <div class="gallery" data-anim="stagger">
{tiles}
    </div>
  </div>
</section>

<section id="specs" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">Technical details</div><h2>Requirements</h2></div></div>
    <dl class="specs" data-anim="stagger">
{"".join(f'<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>' for k, v in a['specs'])}
    </dl>{f"""
    <p class="p-note">{escape(a['note'])}</p>""" if a.get("note") else ""}
    <div class="p-cta" data-anim="up">
      <div><h3>{escape(a['name'])}</h3><p>{escape(a['tag'])}</p></div>
      <div class="row">{store_button(a, f"View {a['name']} on {shop(a)}")}{ext(a["demo"], a.get("demo_label", "Try the free demo"), "btn btn-ghost") if a.get("demo") else ""}{ext(doc_url(a), "Read the manual", "btn btn-ghost")}</div>
    </div>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head" data-anim="up"><div><div class="kicker">More from Jamzey St.</div><h2>Other assets</h2></div></div>
    <div class="cards{' two' if len(others) % 3 else ''}" data-anim="stagger">
{"".join(card(o) for o in others)}
    </div>
  </div>
</section>
</main>
<dialog class="lightbox">
  <img alt="">
  <p></p>
  <span class="lb-count" aria-live="polite"></span>
  <button class="lb-btn lb-prev" aria-label="Previous">‹</button>
  <button class="lb-btn lb-next" aria-label="Next">›</button>
  <button class="lb-btn lb-close" aria-label="Close">✕</button>
</dialog>
""" + (FOOT.replace("</body>", f'<script src="js/viewer.min.js?v={VER}"></script>\n</body>') if "spin" in a else FOOT)

def zenos():
    title = f"P_Zenos · {PZ_SLOGAN} · Jamzey St."
    desc = ("P_Zenos is a cinematic third-person action-adventure in development in Unity 6 with HDRP and ray "
            "tracing, and the project Jamzey St. began with. Devlogs and updates on Patreon.")
    pad = lambda n: f"{n:02d}"
    # Only the first slide loads with the page; zenos.js fetches each of the others just before its turn.
    slides = "".join(
        picture(pz_img(n), "100vw", f'<img {"src" if i == 0 else "data-src"}="{pz_img(n)}" alt="{escape(PZ_SHOTS[n])}" width="1920" height="1080" decoding="async"'
                f'{" class=\"on\" fetchpriority=\"high\"" if i == 0 else ""}>', need=1920, lo=1920, later=i > 0)
        for i, n in enumerate(PZ_HERO))
    dots = "".join(f'<button type="button" aria-label="Show shot {i + 1}"></button>' for i in range(len(PZ_HERO)))
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{w}" aria-controls="win-{w}" aria-selected="{"true" if i == 0 else "false"}"'
        f' tabindex="{0 if i == 0 else -1}">{escape(t)}</button>'
        for i, (w, t, *_rest) in enumerate(PZ_WINDOWS))
    windows = "".join(f"""
<div class="pz-window" id="win-{w}" role="tabpanel" aria-labelledby="tab-{w}"{"" if i == 0 else " hidden"}>
  <div class="pz-bar"><i></i><i></i><i></i><b>P_Zenos</b> / {escape(t)}<span class="rec">Live in Unity</span></div>
  <div class="pz-win-body">
    <figure class="pz-view">{picture(pz_img(shots[0]), "(max-width: 960px) 100vw, 920px", need=1920, tag=f'''<img src="{pz_img(shots[0])}" alt="{escape(PZ_SHOTS[shots[0]])}" width="1920" height="1080" loading="lazy" decoding="async">''', lo=640)}</figure>
    <div class="pz-side">
      <span class="pz-count">01 / {pad(len(shots))}</span>
      <h3>{escape(h)}</h3>
      <p>{escape(text)}</p>
      <div class="pz-thumbs">{"".join(f'<button type="button" data-full="{pz_img(n)}" {_window_avif(n)} aria-pressed="{"true" if j == 0 else "false"}" aria-label="{escape(PZ_SHOTS[n])}">{picture(pz_img(n), "102px", need=320, tag=f'''<img src="{pz_img(n, True)}" alt="{escape(PZ_SHOTS[n])}" width="640" height="360" loading="lazy" decoding="async">''', hi=640)}</button>' for j, n in enumerate(shots))}</div>
    </div>
  </div>
</div>""" for i, (w, t, h, text, shots) in enumerate(PZ_WINDOWS))
    if PZ_VIDEOS:
        videos = f'<div class="pz-videos">{"".join(video(*v) for v in PZ_VIDEOS)}</div>'
    else:
        soon = "".join(picture(pz_img(n), "(max-width: 760px) 200vw, 1190px",
                               f'<img {"src" if i == 0 else "data-src"}="{pz_img(n)}" alt="" width="1920" height="1080" decoding="async"{" loading=\"lazy\" class=\"on\"" if i == 0 else ""}>', need=1920, lo=960, later=i > 0)
                       for i, n in enumerate([27, 19, 11, 24, 14]))
        videos = f"""<div class="pz-window pz-soon">
  <div class="pz-bar"><i></i><i></i><i></i><b>P_Zenos</b> / Devlog 01<span class="rec">In the edit</span></div>
  <figure class="pz-view">{soon}
    <figcaption class="pz-soon-in">
      <strong>Devlog 01 is coming</strong>
      <p>The first P_Zenos devlog is being cut right now. Subscribe on YouTube, or join on Patreon to see it first.</p>
      <span class="cta">{ext(PATREON, "Join on Patreon", "pz-btn")}{ext(YOUTUBE, "Subscribe on YouTube", "pz-ghost")}</span>
    </figcaption>
  </figure>
</div>"""
    gallery = "".join(
        f'<button type="button" class="{"big" if n in PZ_BIG else ""}" data-full="{pz_img(n)}"{largest(pz_img(n))} data-n="{pad(n)}">'
        + picture(pz_img(n), BIG_SIZES if n in PZ_BIG else TILE_SIZES,
                  f'<img src="{pz_img(n, n not in PZ_BIG)}" alt="{escape(PZ_SHOTS[n])}" loading="lazy" decoding="async" width="{1920 if n in PZ_BIG else 640}" height="{1080 if n in PZ_BIG else 360}">', need=1920 if n in PZ_BIG else 640, hi=1920 if n in PZ_BIG else 640)
        + "</button>"
        for n in sorted(PZ_SHOTS))
    stats = "".join(f"<div><b>{escape(v)}</b><span>{escape(k)}</span></div>" for v, k in PZ_STATS)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}pzenos.html">
<meta property="og:site_name" content="Jamzey St.">
<link rel="canonical" href="{URL}pzenos.html">
<meta property="og:image" content="{URL}img/pzenos/card.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#03141A">
<link rel="icon" href="favicon-48.png" sizes="48x48" type="image/png">
<link rel="preload" href="fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{avif(pz_img(PZ_HERO[0]), 1920)[0][1]}" as="image" type="image/avif" fetchpriority="high">
<link rel="stylesheet" href="css/gate.min.css?v={VER}">
<link rel="stylesheet" href="css/zenos.min.css?v={VER}">
</head>
<body class="pz">
{gate("full")}
<script>try{{if(sessionStorage.getItem("pz-nav")!=="zenos")document.getElementById("pz-gate").className="pz-gate intro"}}catch(e){{}}</script>
<a class="skip" href="#main">Skip to content</a>
<div class="pz-sea" aria-hidden="true"></div>
<div class="pz-watermark" aria-hidden="true">{EMBLEM}</div>
<header class="pz-top">
  <div class="wrap">
    <a class="pz-brand" href="#top">{EMBLEM}{letters("P_ZENOS")}</a>
    <button class="menu-btn" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
    <nav class="nav">
      <a href="#story">Story</a>
      <a href="#windows">Windows</a>
      <a href="#videos">Videos</a>
      <a href="#photos">Photos</a>
      {ext(PATREON, "Patreon", "pz-btn")}
      <a class="pz-back" href="index.html" data-jamzey><img src="img/mark.webp" alt="" width="18" height="22">Jamzey St.</a>
    </nav>
  </div>
</header>

<main id="main">
<section class="pz-hero" id="top">
  <div class="pz-slides">{slides}</div>
  <div class="pz-hero-in">
    <span class="pz-kicker" style="--d:0">A Jamzey St. original · In development</span>
    <h1 style="--d:.1">{letters("P_ZENOS")}</h1>
    <p class="pz-slogan" style="--d:.55">{escape(PZ_SLOGAN)}</p>
    <div class="cta" style="--d:.75">{ext(PATREON, "Follow on Patreon", "pz-btn")}<a class="pz-ghost" href="#windows">Explore the windows</a></div>
  </div>
  <div class="pz-dots">{dots}</div>
  <span class="pz-scroll" aria-hidden="true"></span>
</section>

<section class="pz-story" id="story">
  <div class="wrap">
    <div class="pz-head" data-reveal>
      <span class="pz-kicker">Chapter one</span>
      <h2>The one that <em>started it all</em></h2>
      <p>Before the snow, the rain and the fire, there was P_Zenos: my own cinematic third-person action-adventure,
        built in Unity 6 with HDRP and ray tracing. It's the project Jamzey St. began with.</p>
      <p>Every swim, climb, boat ride and explosion on this page is a real-time shot from the game. It's still in
        development, and you can follow every step of it on Patreon.</p>
      <div class="pz-stats">{stats}</div>
    </div>
    <figure class="pz-frame" data-reveal>{picture(pz_img(PZ_STORY_SHOT), "(max-width: 960px) 116vw, 1070px", need=1920, tag=f'''<img src="{pz_img(PZ_STORY_SHOT)}" alt="{escape(PZ_SHOTS[PZ_STORY_SHOT])}" width="1920" height="1080" loading="lazy" decoding="async">''', lo=640)}<figcaption>P_Zenos · {escape(PZ_SHOTS[PZ_STORY_SHOT])}</figcaption></figure>
  </div>
</section>

<section id="windows">
  <div class="wrap">
    <div class="pz-head" data-reveal>
      <span class="pz-kicker">Windows</span>
      <h2>Windows into <em>the world</em></h2>
      <p>Pick a window. Each one opens on a part of P_Zenos, captured in the editor.</p>
    </div>
    <div data-reveal>
      <div class="pz-tabs" role="tablist" aria-label="P_Zenos windows">{tabs}</div>{windows}
    </div>
  </div>
</section>

<section id="videos">
  <div class="wrap">
    <div class="pz-head" data-reveal>
      <span class="pz-kicker">Videos</span>
      <h2>See it <em>move</em></h2>
      <p>Devlogs and gameplay captures from P_Zenos.</p>
    </div>
    <div data-reveal>{videos}</div>
  </div>
</section>

<section id="photos">
  <div class="wrap">
    <div class="pz-head" data-reveal>
      <span class="pz-kicker">Photo mode</span>
      <h2>Every <em>shot</em></h2>
      <p>{len(PZ_SHOTS)} shots straight from the game. Click any of them to see it full size.</p>
    </div>
    <div class="gallery" data-reveal>{gallery}</div>
  </div>
</section>

<section class="pz-join">
  <div class="wrap" data-reveal>
    {EMBLEM}
    <h2>Be there <em>from the start</em></h2>
    <p>Devlogs, work-in-progress builds and behind-the-scenes breakdowns of P_Zenos land on Patreon first.</p>
    <div class="cta">{ext(PATREON, "Join on Patreon", "pz-btn")}{ext(YOUTUBE, "YouTube", "pz-ghost")}<a class="pz-ghost" href="index.html" data-jamzey>Jamzey St. tools</a></div>
  </div>
</section>
</main>
<dialog class="lightbox">
  <img alt="">
  <p></p>
  <button class="lb-btn lb-prev" aria-label="Previous">‹</button>
  <button class="lb-btn lb-next" aria-label="Next">›</button>
  <button class="lb-btn lb-close" aria-label="Close">✕</button>
</dialog>
<footer class="pz-foot">
  <div class="wrap">
    <a class="pz-brand" href="#top">{EMBLEM}{letters("P_ZENOS")}</a>
    <span>A Jamzey St. project</span>
    <nav>{ext(PATREON, "Patreon")}{ext(YOUTUBE, "YouTube")}<a href="index.html" data-jamzey>Jamzey St.</a><a href="mailto:{EMAIL}">{EMAIL}</a></nav>
    <p class="fine">© 2026 Jamzey St. All screenshots are real-time captures from P_Zenos in development. Unity is a trademark of Unity Technologies; this site is not affiliated with Unity.</p>
  </div>
</footer>
<script src="js/pz.min.js?v={VER}"></script>{f'''
<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>''' if GOATCOUNTER else ""}
</body>
</html>
"""

assert PZ_HERO[0] == 5, "js/gate.js fetches P_Zenos shot 05 ahead of time: change it there too"

def write(name, html):
    if name.endswith(".html"):
        html = re.sub(r"\n[ \t]+", "\n", re.sub(r"\n\s*\n", "\n", html))    # indentation is for this file, not for the visitor
    open(os.path.join(SITE, name), "w", encoding="utf-8", newline="\n").write(html)

def not_found():
    """GitHub Pages serves 404.html for any missing address, at any depth, so every link starts from the root."""
    page = head("Page not found · Jamzey St.", "This page doesn't exist. Find Jamzey St.'s Unity assets here.",
                "404.html", robots="noindex") + f"""<main id="main">
<section class="hero">
  <div class="wrap">
    <span class="eyebrow">404</span>
    <h1>Lost in the <em>snow</em></h1>
    <p class="lead">This page doesn't exist, or it has moved. Everything else is one click away.</p>
    <div class="cta">
      <a class="btn btn-primary" href="index.html">Back to the homepage <span class="arr">→</span></a>
      <a class="btn btn-ghost" href="index.html#assets">See the assets</a>
    </div>
  </div>
</section>
</main>
""" + FOOT
    return page.replace("<head>\n", '<head>\n<base href="/">\n', 1)

def sitemap():
    pages = [""] + [f"{a['slug']}.html" for a in ASSETS] + ["documentation.html", "work.html", "pzenos.html"]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            "".join(f"  <url><loc>{URL}{p}</loc></url>\n" for p in pages) + "</urlset>\n")

write("index.html", index())
for a in ASSETS:
    write(f"{a['slug']}.html", product(a))
write("pzenos.html", zenos())
write("work.html", work())
write("documentation.html", documentation())
write("404.html", not_found())
write("sitemap.xml", sitemap())
write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /spin/\n\nSitemap: {URL}sitemap.xml\n")
print("built", 5 + len(ASSETS), "pages, sitemap.xml and robots.txt")
