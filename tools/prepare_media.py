"""Copies and resizes store media into the site. Run when gallery picks change:
python tools/prepare_media.py [slug ...] [--force] [--logo <path to logo png>]
With slugs, only those assets are processed. Existing images are skipped unless --force.
The social image, J mark and favicon are only rebuilt when --logo is given.
A pick containing "/" is a path under MEDIA with its extension (to mix folders, e.g. 1.1 store images);
a (path, name) pair does the same with its own file name on the site.
"""
import math, os, sys
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = "D:/StoreAssetProjects_Media/Publishing"
DOWNPOUR = "D:/StoreAssetRepos/Downpour/Media"
F2 = "Frostfall/marketing_2.0/upload_2.0/"

GALLERY = {
    # Same images, same order as the Asset Store listing (2.0, slides 2 to 13); the 3:2 cover comes first.
    "frostfall": ("Frostfall/marketing_2.0/upload_2.0", ".png", [
        (F2 + "A_replaces_old/key_images/Cover_1950x1300_HDRP-URP.png", "cover"),
        F2 + "B_new_features/screenshots/15_winter_drive_demo.png", F2 + "B_new_features/screenshots/02_eight_weathers.png",
        F2 + "B_new_features/screenshots/08_snow_on_firs.png", F2 + "B_new_features/screenshots/09_ice_storms.png",
        F2 + "B_new_features/screenshots/10_tyre_marks.png", F2 + "B_new_features/screenshots/07_day_dusk_night.png",
        F2 + "B_new_features/screenshots/11_tracks_from_anything.png", F2 + "B_new_features/screenshots/13_snow_paint.png",
        F2 + "B_new_features/screenshots/14_unity_terrains.png", F2 + "A_replaces_old/screenshots/06_blizzards.png",
        F2 + "A_replaces_old/screenshots/03_deep_snow.png"]),
    # Same images, same order as the Asset Store listing (2.0).
    "downpour": ("Downpour/v20_media/StoreMedia/JPG_4K", ".jpg", ["01_Hero", "02_Diner_Demo", "03_Dry_To_Wet", "04_Weather_Zones",
                                                                  "05_Puddles", "06_Creep", "07_Drops", "08_Rain_Haze", "09_Lens_Flares",
                                                                  "10_Lit_Rain", "11_Shelter", "12_Slopes", "13_Puddle_Modes",
                                                                  "14_Footsteps", "15_Lens_Drops", "16_Presets"]),
    # Same images, same order as the Asset Store listing (2.0 draft); 01_Hero stands in for the 3:2 cover.
    "scorch": ("Scorch/StoreMedia", ".png", ["Scorch/StoreMedia_20/01_Hero.png", "Scorch/StoreMedia_20/02_Before_After.png",
                                             "Scorch/StoreMedia_20/11_Firelight.png", "Scorch/StoreMedia_20/13_Flame_Modes.png",
                                             "18_Enhanced_Bonfire_Tree", "19_Enhanced_Market",
                                             "Scorch/StoreMedia_20/04_Burn_Front.png", "Scorch/StoreMedia_20/03_New_Char.png",
                                             "21_Enhanced_Day_Night", "Scorch/StoreMedia_20/17_Lumber_Yard.png",
                                             "Scorch/StoreMedia_20/07_Water.png", "04_Spread",
                                             "Scorch/StoreMedia_20/06_Materials.png", "Scorch/StoreMedia_20/09_Barrels.png",
                                             "08_Marks", "10_Fire_Manager", "11_Flammable", "12_Brush_And_List",
                                             "13_Features", "14_Scripting", "25_Enhanced_Settings", "26_Whats_New_1.1"]),
    "carve": ("POM/Fab/Gallery", ".jpg", ["01_Hero", "02_Before_After", "03_Curved_Outlines", "05_Self_Shadows",
                                          "12_Decals", "14_Triplanar", "18_Town", "24_Materials"]),
    "editor-customizer": ("Editor Customizer/StoreMedia_v5", ".png", [
                                                         "Editor Customizer/StoreMedia_v5/01_whole_editor_upgraded.png",
                                                         "Editor Customizer/StoreMedia_v5/13_inspector_shortcuts.png",
                                                         "Editor Customizer/StoreMedia_v5/14_scene_tools.png",
                                                         "Editor Customizer/StoreMedia_v5/15_play_mode_recovery.png",
                                                         "Editor Customizer/StoreMedia_v5/03_themes.png",
                                                         "Editor Customizer/StoreMedia_v5/16_favourites_and_tools.png",
                                                         "Editor Customizer/StoreMedia_v5/17_unity_2022_and_unity_6.png",
                                                         "Editor Customizer/StoreMedia_v5/02_hierarchy.png",
                                                         "Editor Customizer/StoreMedia_v5/04_play_mode.png",
                                                         "Editor Customizer/StoreMedia_v5/06_project_folders.png",
                                                         "Editor Customizer/StoreMedia_v5/07_toolbar_quick_actions.png",
                                                         "Editor Customizer/StoreMedia_v5/08_editor_health.png",
                                                         "Editor Customizer/StoreMedia_v5/09_one_window.png",
                                                         "Editor Customizer/StoreMedia_v5/10_guided_tour.png",
                                                         "Editor Customizer/StoreMedia_v5/11_build_your_own_modules.png",
                                                         "Editor Customizer/StoreMedia_v5/12_safe_by_design.png"]),
    # Same images, same order as the Asset Store listing; the 3:2 cover comes first.
    "crimson": ("Crimson/StoreMedia", ".png", [
        ("Crimson/StoreMedia/KeyImages/Cover_1950x1300.png", "cover"), "01_Hero", "02_Live_Splash", "03_Characters",
        "04_Marks", "05_Pools", "06_Arteries", "07_Drying", "08_Washing", "09_Presets", "10_Gore_Levels",
        "11_Any_Material", "12_Footprints", "13_Drag_Trails", "14_Orthographic",
        "15_HDRP_And_URP", "16_Shooting_Range", "17_Tools", "18_Features", "19_Scripting"]),
    # StoreImages_v2 only (older sets show the old bolt handles); no 20_texture_maps here, because it shows the texture sheets.
    "assault-rifles": ("WeaponShowcase/StoreImages_v2", ".png", [
        ("WeaponShowcase/KeyImages_v2/C_workshop_cover_1950x1300.png", "cover"), "01_five_rifles", "02_take_apart", "03_workshop",
        "04_controls", "05_moving_parts", "06_zr15", "07_zk12", "08_zn2", "09_zk47", "10_zr7", "11_finishes", "15_part_names",
        "16_part_focus", "17_lamp_page", "22_hdrp_urp", "23_workshop_line_up"]),
    # No 22_texture_maps here, because it shows the texture sheets.
    "handguns": ("HandgunPack/StoreImages", ".png", [
        ("HandgunPack/KeyImages/masters/cover_1950x1300_master.png", "cover"), "01_five_handguns", "02_take_apart", "03_workshop",
        "04_controls", "05_moving_parts", "06_zs9", "07_zg45", "08_zv18", "09_zp15", "10_zm20", "11_finishes", "12_close_zg45",
        "14_part_names", "15_part_focus", "19_hdrp_urp", "23_workshop_scene"]),
    # Same images, same order as the Fab listing; no 13_texture_maps here, because it shows the texture sheets.
    "handguns-vol2": ("HandgunPackVol2/Fab/Gallery", ".jpg", [
        ("HandgunPackVol2/Fab/Thumbnail.jpg", "cover"), "01_all_finishes", "02_hands_on", "03_animations", "04_take_apart", "05_zt9",
        "06_zd17", "07_zx9", "08_zl9", "09_zenon_pistol", "10_close", "11_sockets", "12_detail_levels", "14_workshop_map",
        "15_contents"]),
}
CARD = {"handguns": "HandgunPack/KeyImages/masters/youtube_1280x720_master.png",
        "assault-rifles": "WeaponShowcase/KeyImages_v2/C_workshop_youtube_1280x720.png",
        "crimson": "Crimson/StoreMedia/KeyImages/YouTube_Thumbnail_1280x720.png",
        "editor-customizer": "Editor Customizer/StoreMedia_v5/KeyImages/YouTube_Thumbnail_v5_1280x720.png",
        "downpour": "Downpour/v20_media/StoreMedia/KeyImages/YouTube_Thumbnail_1280x720.png",
        "frostfall": F2 + "A_replaces_old/key_images/Fab_Thumbnail_1920x1080.jpg"}
HERO = {"handguns-vol2": "HandgunPackVol2/Fab/Thumbnail.jpg",
        "handguns": "HandgunPack/KeyImages/masters/youtube_1280x720_master.png",
        "assault-rifles": "WeaponShowcase/KeyImages_v2/C_workshop_youtube_1280x720.png",
        "frostfall": F2 + "A_replaces_old/key_images/Fab_Thumbnail_1920x1080.jpg",
        "downpour": "Downpour/v20_media/StoreMedia/JPG_4K/01_Hero.jpg"}

args = sys.argv[1:]
FORCE = "--force" in args
LOGO = args[args.index("--logo") + 1] if "--logo" in args else None
ONLY = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--logo")]

def save(im, path, width, q=82):
    if os.path.exists(path) and not FORCE:
        return
    im = im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "JPEG", quality=q, optimize=True, progressive=True)

def original(rel):
    """Full path of a store image. Downpour's media lives in the clone of its own repository."""
    path = f"{MEDIA}/{rel}"
    return path if os.path.exists(path) or not rel.startswith("Downpour/") else f"{DOWNPOUR}/{rel[len('Downpour/'):]}"

def source(folder, ext, pick):
    """(media-relative path, site name) for a gallery pick: a name, a path, or a (path, site name) pair."""
    if isinstance(pick, tuple):
        return pick
    if "/" in pick:
        return pick, os.path.splitext(os.path.basename(pick))[0].lower()
    return f"{folder}/{pick}{ext}", pick.lower()

def main():
    for slug, (folder, ext, picks) in GALLERY.items():
        if ONLY and slug not in ONLY:
            continue
        for pick in picks:
            rel, name = source(folder, ext, pick)
            src = Image.open(original(rel))
            png = rel.endswith(".png")
            out = f"{SITE}/img/{slug}/{name}"
            save(src, out + ".jpg", 1600, 86 if png else 82)
            save(src, out + "_thumb.jpg", 640, 80 if png else 78)
        card = CARD.get(slug, source(folder, ext, picks[0])[0])
        save(Image.open(original(card)), f"{SITE}/img/{slug}/card.jpg", 960, 86 if slug in CARD or card.endswith(".png") else 82)
        if slug in HERO:
            save(Image.open(original(HERO[slug])), f"{SITE}/img/{slug}/thumbnail.jpg", 1600, 86)

    if not ONLY or "assault-rifles" in ONLY:
        save(Image.open(f"{MEDIA}/WeaponShowcase/KeyImages_v2/C_workshop_social_1200x630.png"), f"{SITE}/img/assault-rifles/social.jpg", 1200, 88)
    if not ONLY or "handguns" in ONLY:
        save(Image.open(f"{MEDIA}/HandgunPack/KeyImages/social_1200x630.png"), f"{SITE}/img/handguns/social.jpg", 1200, 88)
    if not ONLY or "handguns-vol2" in ONLY:
        save(Image.open(f"{MEDIA}/HandgunPackVol2/Web/social_1200x630.png"), f"{SITE}/img/handguns-vol2/social.jpg", 1200, 88)

    if not LOGO:
        print("media ok (logo, social image and favicon unchanged)")
        return

    social =Image.open(f"{MEDIA}/Fab_Profile/JamzeySt_Fab_Cover_1920x540.png").convert("RGB")
    canvas = Image.new("RGB", (1200, 630), social.getpixel((4, 4)))
    s = social.resize((1200, round(540 * 1200 / 1920)), Image.LANCZOS)
    canvas.paste(s, (0, (630 - s.height) // 2))
    canvas.save(f"{SITE}/img/social.jpg", "JPEG", quality=86)

    # J mark from the logo: crop, key out the cream background
    logo = Image.open(LOGO).convert("RGBA")
    bg = logo.getpixel((2, 2))[:3]
    mark = logo.crop((30, 75, 111, 174))
    px = mark.load()
    for y in range(mark.height):
        for x in range(mark.width):
            r, g, b, a = px[x, y]
            d = math.dist((r, g, b), bg)
            px[x, y] = (r, g, b, 0 if d < 18 else 255 if d > 60 else int((d - 18) / 42 * 255))
    mark.save(f"{SITE}/img/mark.png")
    icon = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    m = mark.resize((round(mark.width * 116 / mark.height), 116), Image.LANCZOS)
    icon.paste(m, ((128 - m.width) // 2, 6), m)
    icon.save(f"{SITE}/favicon.png")
    icon.resize((48, 48), Image.LANCZOS).save(f"{SITE}/favicon-48.png", optimize=True)     # the one browser tabs load
    logo.convert("RGB").save(f"{SITE}/img/logo.png")
    print("media ok")

if __name__ == "__main__":
    main()
