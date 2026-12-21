from pathlib import Path
import numpy as np
from PIL import Image

from enchant_solver import fbm_2d, height_to_normal_dx, save_pbr_triplet, write_json_nobom

BOOK_SPECS = [
    ("enchanted_book", "book_enchanted", (0.28, 0.12, 0.38), (0.96, 0.78, 0.22), (0.78, 0.36, 1.00), 238, False, 101),
    ("book",           "book_normal",    (0.46, 0.26, 0.14), (0.78, 0.62, 0.28), (0.46, 0.26, 0.14),   0, False, 149),
    ("writable_book",  "book_writable",  (0.38, 0.24, 0.16), (0.76, 0.60, 0.28), (0.92, 0.94, 0.96),   0, True,  193),
    ("written_book",   "book_written",   (0.52, 0.16, 0.18), (0.95, 0.76, 0.22), (0.98, 0.74, 0.30), 145, False, 239),
    ("knowledge_book", "book_portfolio", (0.12, 0.36, 0.28), (0.74, 0.88, 0.42), (0.28, 0.96, 0.64), 220, False, 283),
]

def synthesize_book_item_2d_pbr(leather_c, trim_c, rune_c, rune_em: int, has_quill: bool, seed: int, res: int = 128):
    ux = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    vy = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    wob = (fbm_2d(xx * 11.0 + 2.0, yy * 11.0, octaves=3, seed=seed) - 0.5) * 0.024
    rx = (xx + wob) * 0.88 + (yy - wob) * 0.47
    ry = -(xx + wob) * 0.47 + (yy - wob) * 0.88

    in_cover = (np.abs(rx) <= 0.54) & (np.abs(ry) <= 0.66)
    in_pages = (rx > 0.46) & (rx <= 0.60) & (np.abs(ry + 0.03) <= 0.63)
    in_spine = (rx >= -0.57) & (rx <= -0.42) & (np.abs(ry) <= 0.67)

    in_corners = in_cover & (
        ((np.abs(rx) >= 0.38) & (np.abs(ry) >= 0.48))
        | ((np.abs(rx) <= 0.54) & (np.abs(rx) >= 0.49))
        | ((np.abs(ry) <= 0.66) & (np.abs(ry) >= 0.61))
    )
    in_strap = (rx >= 0.16) & (rx <= 0.59) & (np.abs(ry) <= 0.095)

    cr = np.sqrt((rx + 0.02) ** 2 + ry ** 2)
    ang = np.arctan2(ry, rx + 0.02)
    sigil_ring = (np.abs(cr - 0.22) <= 0.032) | (np.abs(cr - 0.11) <= 0.025)
    sigil_star = (cr <= 0.25) & (np.abs(np.sin(ang * 3.0 + seed * 0.1)) <= 0.16)
    in_rune = in_cover & (sigil_ring | sigil_star) & (rune_em > 0)
    in_gem = in_cover & (np.abs(rx + 0.02) + np.abs(ry) <= 0.12) & (rune_em > 0)
    in_ribbon = (np.abs(rx - 0.12 - 0.05 * np.sin(ry * 7.0)) <= 0.055) & (ry > 0.58) & (ry <= 0.88)

    grain = fbm_2d(rx * 22.0 + 4.0, ry * 22.0, octaves=5, seed=seed + 17)
    page_stripes = 0.5 + 0.5 * np.sin(rx * 160.0)

    lc = np.array(leather_c, dtype=np.float32) * (0.68 + 0.48 * grain[..., None])
    tc = np.array(trim_c, dtype=np.float32) * (0.72 + 0.42 * grain[..., None])
    rc = np.array(rune_c, dtype=np.float32)
    pc = np.array([0.93, 0.88, 0.75], np.float32) * (0.82 + 0.20 * page_stripes[..., None])

    spine_cyl = np.sqrt(np.clip(1.0 - ((rx + 0.495) / 0.08) ** 2, 0.0, 1.0))
    spine_ribs = 0.5 + 0.5 * np.sin(ry * 28.0)

    mask = in_pages | in_cover | in_spine | in_strap | in_ribbon
    rgb = np.zeros((res, res, 3), dtype=np.float32)
    rgb = np.where(in_ribbon[..., None], np.array([0.78, 0.14, 0.22], np.float32) * (0.75 + 0.30 * grain[..., None]), rgb)
    rgb = np.where(in_pages[..., None], np.clip(pc, 0.0, 1.0), rgb)
    rgb = np.where(in_cover[..., None], np.clip(lc, 0.0, 1.0), rgb)
    rgb = np.where(in_spine[..., None], np.clip(lc * (0.65 + 0.45 * spine_cyl[..., None]) * (0.88 + 0.20 * spine_ribs[..., None]), 0.0, 1.0), rgb)
    rgb = np.where(in_corners[..., None], np.clip(tc, 0.0, 1.0), rgb)
    rgb = np.where(in_strap[..., None], np.clip(tc * 0.92, 0.0, 1.0), rgb)
    rgb = np.where(in_rune[..., None], np.clip(rc * (0.85 + 0.30 * grain[..., None]), 0.0, 1.0), rgb)
    rgb = np.where(in_gem[..., None], np.clip(rc * 0.7 + np.array([0.45, 0.95, 1.0], np.float32) * 0.45, 0.0, 1.0), rgb)

    height = np.zeros((res, res), dtype=np.float32)
    height = np.where(in_ribbon, 0.30, height)
    height = np.where(in_pages, 0.42 + page_stripes * 0.08, height)
    height = np.where(in_cover, 0.54 + grain * 0.12, height)
    height = np.where(in_spine, 0.56 + spine_cyl * 0.24 + spine_ribs * 0.07, height)
    height = np.where(in_corners | in_strap, 0.74 + grain * 0.06, height)
    height = np.where(in_rune, 0.66, height)
    height = np.where(in_gem, 0.88, height)

    metal = np.where(in_corners | in_strap, 238, np.where(in_gem, 140, 0)).astype(np.uint8)
    emissive = np.where(in_gem, min(255, rune_em + 15), np.where(in_rune, rune_em, 0)).astype(np.uint8)
    rough = np.where(in_corners | in_strap, 38, np.where(in_gem, 18, np.where(in_cover | in_spine, 172, 195))).astype(np.uint8)

    if has_quill:
        qx = (xx - 0.18) * 0.707 - (yy + 0.06) * 0.707
        qy = (xx - 0.18) * 0.707 + (yy + 0.06) * 0.707
        in_shaft = (np.abs(qx) <= 0.020) & (qy >= -0.52) & (qy <= 0.48)
        vane_w = 0.14 * np.power(np.maximum(np.sin(np.clip((0.46 - qy) / 0.74, 0.0, 1.0) * np.pi), 0.0), 0.75)
        in_vane = (qy >= -0.30) & (qy <= 0.44) & (np.abs(qx) <= vane_w) & (~in_shaft)
        barbs = 0.5 + 0.5 * np.sin(qy * 130.0 - np.abs(qx) * 180.0)
        mask |= in_shaft | in_vane
        rgb = np.where(in_vane[..., None], np.array([0.94, 0.95, 0.97], np.float32) * (0.78 + 0.25 * barbs[..., None]), rgb)
        rgb = np.where(in_shaft[..., None], np.array([0.86, 0.76, 0.54], np.float32), rgb)
        height = np.where(in_vane, 0.84 + barbs * 0.08, np.where(in_shaft, 0.92, height))
        rough = np.where(in_vane | in_shaft, 128, rough).astype(np.uint8)

    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), np.where(mask, 255, 0).astype(np.uint8)[..., None]], axis=-1)
    norm = height_to_normal_dx(height, strength=4.2)
    mer = np.stack([metal, emissive, rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    return rgba, norm, mer

def build_enchanting_table_and_glint(pack_root: Path, res: int = 128):
    blocks_dir = pack_root / "textures" / "blocks"
    ent_dir = pack_root / "textures" / "entity"
    misc_dir = pack_root / "textures" / "misc"

    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    ob_n = fbm_2d(xx * 14.0, yy * 14.0, octaves=5, seed=311)
    ob_f = fbm_2d(xx * 32.0 + 2.0, yy * 32.0, octaves=3, seed=337)
    ob_col = np.array([0.09, 0.06, 0.14], np.float32) * (0.65 + 0.75 * ob_n[..., None]) + np.array([0.22, 0.12, 0.34], np.float32) * np.clip((ob_f - 0.58) * 2.2, 0.0, 1.0)[..., None] * 0.45
    ob_rgba = np.concatenate([np.clip(np.rint(np.clip(ob_col, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    ob_norm = height_to_normal_dx(ob_n * 0.65 + ob_f * 0.35, strength=4.0)
    ob_mer = np.stack([np.full((res, res), 35, dtype=np.uint8), np.zeros((res, res), dtype=np.uint8), np.clip(np.rint(36.0 + ob_n * 48.0), 24, 98).astype(np.uint8), np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(blocks_dir, "enchanting_table_bottom", ob_rgba, ob_norm, ob_mer)

    cx, cy = xx - 0.5, yy - 0.5
    weave = 0.5 + 0.5 * (np.sin(xx * np.pi * 64.0) * np.sin(yy * np.pi * 64.0))
    in_cloth = (np.abs(cx) <= 0.42) & (np.abs(cy) <= 0.42)
    in_gold_trim = (np.abs(cx) <= 0.445) & (np.abs(cy) <= 0.445) & (~in_cloth)
    in_diamonds = (np.abs(np.abs(cx) - 0.39) + np.abs(np.abs(cy) - 0.39)) <= 0.13
    rad = np.sqrt(cx * cx + cy * cy)
    ang = np.arctan2(cy, cx)
    in_rune_ring = (np.abs(rad - 0.24) <= 0.024) | ((rad <= 0.23) & (np.abs(np.sin(ang * 4.0)) <= 0.10) & (rad >= 0.08))

    top_rgb = ob_col.copy()
    cloth_c = np.array([0.62, 0.10, 0.16], np.float32) * (0.76 + 0.32 * ob_n[..., None]) * (0.88 + 0.20 * weave[..., None])
    gold_c = np.array([0.96, 0.78, 0.22], np.float32) * (0.78 + 0.32 * ob_f[..., None])
    dia_c = np.array([0.24, 0.92, 0.88], np.float32) * (0.80 + 0.32 * (1.0 - rad)[..., None])
    top_rgb = np.where(in_cloth[..., None], np.clip(cloth_c, 0.0, 1.0), top_rgb)
    top_rgb = np.where(in_gold_trim[..., None], np.clip(gold_c, 0.0, 1.0), top_rgb)
    top_rgb = np.where(in_rune_ring[..., None], np.array([0.86, 0.48, 1.00], np.float32), top_rgb)
    top_rgb = np.where(in_diamonds[..., None], np.clip(dia_c, 0.0, 1.0), top_rgb)

    top_h = np.where(in_diamonds, 0.86, np.where(in_gold_trim, 0.72, np.where(in_rune_ring, 0.64, np.where(in_cloth, 0.52 + weave * 0.08, ob_n * 0.35))))
    top_m = np.where(in_gold_trim, 240, np.where(in_diamonds, 130, 35)).astype(np.uint8)
    top_e = np.where(in_rune_ring, 225, np.where(in_diamonds, 155, 0)).astype(np.uint8)
    top_r = np.where(in_diamonds, 18, np.where(in_gold_trim, 38, np.where(in_cloth, 198, 42))).astype(np.uint8)
    save_pbr_triplet(
        blocks_dir, "enchanting_table_top",
        np.concatenate([np.clip(np.rint(top_rgb * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1),
        height_to_normal_dx(top_h, strength=4.2),
        np.stack([top_m, top_e, top_r, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    )

    in_slab = yy >= 0.25
    in_drape = in_slab & (np.abs(xx - 0.5) <= (0.28 - (yy - 0.25) * 0.26)) & (yy <= 0.76)
    in_drape_gold = in_slab & (np.abs(np.abs(xx - 0.5) - (0.28 - (yy - 0.25) * 0.26)) <= 0.025) & (yy <= 0.78)
    in_side_dia = in_slab & ((xx <= 0.14) | (xx >= 0.86)) & (yy >= 0.31) & (yy <= 0.56)
    in_side_rune = in_slab & (np.abs(yy - 0.86) <= 0.032) & (np.abs(np.sin(xx * np.pi * 12.0)) > 0.35)

    side_rgb = np.where(in_slab[..., None], ob_col, 0.0)
    side_rgb = np.where(in_drape[..., None], np.clip(cloth_c, 0.0, 1.0), side_rgb)
    side_rgb = np.where(in_drape_gold[..., None], np.clip(gold_c, 0.0, 1.0), side_rgb)
    side_rgb = np.where(in_side_dia[..., None], np.clip(dia_c, 0.0, 1.0), side_rgb)
    side_rgb = np.where(in_side_rune[..., None], np.array([0.82, 0.42, 1.0], np.float32), side_rgb)

    side_h = np.where(in_side_dia, 0.85, np.where(in_drape_gold, 0.74, np.where(in_drape, 0.56 + weave * 0.08, np.where(in_slab, 0.38 + ob_n * 0.22, 0.0))))
    side_m = np.where(in_drape_gold, 240, np.where(in_side_dia, 130, 35)).astype(np.uint8)
    side_e = np.where(in_side_rune, 220, np.where(in_side_dia, 150, 0)).astype(np.uint8)
    side_r = np.where(in_side_dia, 18, np.where(in_drape_gold, 38, np.where(in_drape, 198, 42))).astype(np.uint8)
    save_pbr_triplet(
        blocks_dir, "enchanting_table_side",
        np.concatenate([np.clip(np.rint(side_rgb * 255.0), 0, 255).astype(np.uint8), np.where(in_slab, 255, 0).astype(np.uint8)[..., None]], axis=-1),
        height_to_normal_dx(side_h, strength=4.2),
        np.stack([side_m, side_e, side_r, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    )

    bw, bh = 256, 128
    by, bx = np.meshgrid(np.linspace(0.0, 1.0, bh, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, bw, endpoint=False, dtype=np.float32), indexing="ij")
    bn = fbm_2d(bx * 24.0, by * 12.0, octaves=4, seed=401)
    is_page_uv = ((bx >= 0.375) & (by <= 0.65)) | ((bx < 0.375) & (by >= 0.3125))
    gold_border = (~is_page_uv) & ((by < 0.05) | (np.abs(by - 0.30) < 0.03) | (np.abs(bx - 0.1875) < 0.02))
    rune_lines = is_page_uv & (np.sin(by * np.pi * 38.0) > 0.42) & (fbm_2d(bx * 64.0, by * 32.0, octaves=2, seed=433) > 0.46)

    eb_rgb = np.where(
        is_page_uv[..., None],
        np.array([0.94, 0.89, 0.76], np.float32) * (0.85 + 0.20 * bn[..., None]),
        np.array([0.34, 0.12, 0.42], np.float32) * (0.72 + 0.45 * bn[..., None])
    )
    eb_rgb = np.where(gold_border[..., None], np.array([0.96, 0.78, 0.22], np.float32), eb_rgb)
    eb_rgb = np.where(rune_lines[..., None], np.array([0.74, 0.32, 1.00], np.float32), eb_rgb)

    eb_h = np.where(gold_border, 0.78, np.where(rune_lines, 0.64, np.where(is_page_uv, 0.48 + bn * 0.08, 0.56 + bn * 0.14)))
    eb_m = np.where(gold_border, 238, 0).astype(np.uint8)
    eb_e = np.where(rune_lines, 230, 0).astype(np.uint8)
    eb_r = np.where(gold_border, 38, np.where(is_page_uv, 192, 168)).astype(np.uint8)
    save_pbr_triplet(
        ent_dir, "enchanting_table_book",
        np.concatenate([np.clip(np.rint(np.clip(eb_rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((bh, bw, 1), 255, dtype=np.uint8)], axis=-1),
        height_to_normal_dx(eb_h, strength=3.8),
        np.stack([eb_m, eb_e, eb_r, np.full((bh, bw), 255, dtype=np.uint8)], axis=-1)
    )

    misc_dir.mkdir(parents=True, exist_ok=True)
    gn1 = fbm_2d(xx * 8.0, yy * 8.0, octaves=4, seed=509, px=8, py=8)
    wave1 = np.power(0.5 + 0.5 * np.sin((xx * 2.0 + yy * 3.0) * 2.0 * np.pi + gn1 * 3.2), 3.2)
    wave2 = np.power(0.5 + 0.5 * np.cos((xx * 3.0 - yy * 1.0) * 2.0 * np.pi - gn1 * 2.6), 4.0)
    glint_rgb = (
        np.array([0.56, 0.22, 0.96], np.float32) * wave1[..., None] * 0.85
        + np.array([0.24, 0.82, 1.00], np.float32) * wave2[..., None] * 0.70
        + np.array([0.98, 0.74, 1.00], np.float32) * np.power(wave1 * wave2, 1.5)[..., None] * 0.90
    )
    glint_u8 = np.concatenate([np.clip(np.rint(np.clip(glint_rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(glint_u8, mode="RGBA").save(misc_dir / "enchanted_item_glint.png", format="PNG", compress_level=5)

def build_3d_handheld_tomes(pack_root: Path):
    ent_tex_dir = pack_root / "textures" / "entity" / "mifjpn_enchant"
    models_dir = pack_root / "models" / "entity"
    att_dir = pack_root / "attachables"

    s = 64
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), indexing="ij")
    n1 = fbm_2d(xx * 18.0, yy * 18.0, octaves=4, seed=613)
    tl = (xx < 0.5) & (yy < 0.5)
    tr = (xx >= 0.5) & (yy < 0.5)
    bl = (xx < 0.5) & (yy >= 0.5)
    br = (xx >= 0.5) & (yy >= 0.5)

    for geo_key, with_halo in [("tome_standard", False), ("tome_arcane", True)]:
        bones = [
            {"name": "root_item", "pivot": [0, 0, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"},
            {
                "name": "tome_body",
                "parent": "root_item",
                "pivot": [0.0, 4.0, 0.0],
                "cubes": [
                    {"origin": [-3.6, 0.0, -4.6], "size": [7.2, 0.7, 9.2], "uv": [0, 0]},
                    {"origin": [-3.6, 2.5, -4.6], "size": [7.2, 0.7, 9.2], "uv": [0, 0]},
                    {"origin": [-3.8, 0.1, -4.65],"size": [1.1, 3.0, 9.3], "uv": [0, 0]},
                    {"origin": [-3.1, 0.65, -4.2],"size": [6.4, 1.9, 8.4], "uv": [0, 32]},
                    {"origin": [2.6, 0.8, -0.9],  "size": [1.15, 1.6, 1.8],"uv": [32, 0]},
                    {"origin": [2.2, 2.55, 2.8],  "size": [1.6, 0.75, 1.9],"uv": [32, 0]},
                    {"origin": [2.2, 2.55, -4.7], "size": [1.6, 0.75, 1.9],"uv": [32, 0]}
                ]
            },
            {
                "name": "ribbon_tail",
                "parent": "tome_body",
                "pivot": [0.5, 1.4, 4.3],
                "rotation": [12.0, 0.0, 4.0],
                "cubes": [
                    {"origin": [0.0, 0.3, 4.2], "size": [1.0, 0.35, 2.8], "uv": [32, 0]}
                ]
            }
        ]
        if with_halo:
            bones.append({
                "name": "arcane_sigil",
                "parent": "tome_body",
                "pivot": [0.0, 4.1, 0.0],
                "cubes": [
                    {"origin": [-2.3, 3.75, -2.3], "size": [4.6, 0.25, 4.6], "uv": [32, 32]},
                    {"origin": [-0.9, 3.55, -0.9], "size": [1.8, 0.65, 1.8], "uv": [32, 0]}
                ]
            })

        write_json_nobom(models_dir / f"mifjpn_{geo_key}.geo.json", {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": f"geometry.mifjpn.{geo_key}",
                    "texture_width": 64,
                    "texture_height": 64,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.35, 0]
                },
                "bones": bones
            }]
        })

    write_json_nobom(pack_root / "animations" / "mifjpn_enchant_tomes.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.mifjpn.tome.first_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [1.8, -2.3, -1.6],
                        "rotation": [26.0, -24.0, -10.0],
                        "scale": 0.84
                    },
                    "tome_body": {
                        "position": [
                            "math.sin(q.life_time * 115.0) * 0.16",
                            "math.sin(q.life_time * 165.0) * 0.34",
                            "0.0"
                        ],
                        "rotation": [
                            "math.sin(q.life_time * 130.0) * 2.6",
                            "math.cos(q.life_time * 110.0) * 2.2",
                            "math.sin(q.life_time * 145.0) * 2.0"
                        ]
                    },
                    "ribbon_tail": {
                        "rotation": [
                            "12.0 + math.sin(q.life_time * 220.0) * 7.5",
                            "0.0",
                            "4.0 + math.cos(q.life_time * 190.0) * 5.0"
                        ]
                    },
                    "arcane_sigil": {
                        "position": ["0.0", "math.sin(q.life_time * 240.0) * 0.28 + 0.15", "0.0"],
                        "rotation": ["0.0", "q.life_time * 95.0", "0.0"]
                    }
                }
            },
            "animation.mifjpn.tome.third_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [0.0, 1.2, -1.5],
                        "rotation": [76.0, 4.0, 0.0],
                        "scale": 0.78
                    },
                    "tome_body": {
                        "position": ["0.0", "math.sin(q.life_time * 165.0) * 0.25", "0.0"]
                    },
                    "arcane_sigil": {
                        "rotation": ["0.0", "q.life_time * 95.0", "0.0"]
                    }
                }
            }
        }
    })

    items_dir = pack_root / "textures" / "items"
    for item_id, item_stem, lc, tc, rc, rem, has_q, seed in BOOK_SPECS:
        rgba2d, norm2d, mer2d = synthesize_book_item_2d_pbr(lc, tc, rc, rem, has_q, seed, res=128)
        save_pbr_triplet(items_dir, item_stem, rgba2d, norm2d, mer2d)

        l_arr = np.array(lc, dtype=np.float32) * (0.72 + 0.44 * n1[..., None])
        t_arr = np.array(tc, dtype=np.float32) * (0.76 + 0.36 * n1[..., None])
        p_stripes = 0.5 + 0.5 * np.sin(yy * 140.0)
        p_arr = np.array([0.93, 0.88, 0.75], np.float32) * (0.82 + 0.20 * p_stripes[..., None])

        sx, sy = (xx - 0.75) * 4.0, (yy - 0.75) * 4.0
        sr = np.sqrt(sx * sx + sy * sy)
        sang = np.arctan2(sy, sx)
        sig_mask = (sr <= 0.92) & ((np.abs(sr - 0.78) <= 0.11) | (np.abs(sr - 0.42) <= 0.09) | (np.abs(np.sin(sang * 4.0)) <= 0.18))
        r_arr = np.array(rc, dtype=np.float32) * (0.82 + 0.30 * n1[..., None])

        a_rgb = np.zeros((s, s, 3), dtype=np.float32)
        a_rgb = np.where(tl[..., None], np.clip(l_arr, 0.0, 1.0), a_rgb)
        a_rgb = np.where(tr[..., None], np.clip(t_arr, 0.0, 1.0), a_rgb)
        a_rgb = np.where(bl[..., None], np.clip(p_arr, 0.0, 1.0), a_rgb)
        a_rgb = np.where(br[..., None], np.clip(r_arr, 0.0, 1.0), a_rgb)

        a_alpha = np.where(br, np.where(sig_mask, 245, 0), 255).astype(np.uint8)
        a_h = np.where(tl, 0.54 + n1 * 0.14, np.where(tr, 0.76 + n1 * 0.06, np.where(bl, 0.45 + p_stripes * 0.08, 0.70)))
        a_m = np.where(tr, 238, 0).astype(np.uint8)
        a_e = np.where(br & sig_mask, rem, 0).astype(np.uint8)
        a_r = np.where(tr, 36, np.where(br, 24, np.where(tl, 170, 196))).astype(np.uint8)

        atlas_stem = f"tome3d_{item_id}"
        save_pbr_triplet(
            ent_tex_dir, atlas_stem,
            np.concatenate([np.clip(np.rint(a_rgb * 255.0), 0, 255).astype(np.uint8), a_alpha[..., None]], axis=-1),
            height_to_normal_dx(a_h, strength=3.8),
            np.stack([a_m, a_e, a_r, np.full((s, s), 255, dtype=np.uint8)], axis=-1)
        )

        is_arcane = rem >= 180
        mat_def = "entity_alphatest_glint" if item_id in ("enchanted_book", "written_book") else "entity_alphatest"
        write_json_nobom(att_dir / f"{item_id}.attachable.json", {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"minecraft:{item_id}",
                    "materials": {
                        "default": mat_def,
                        "enchanted": "entity_alphatest_glint"
                    },
                    "textures": {
                        "default": f"textures/entity/mifjpn_enchant/{atlas_stem}",
                        "enchanted": "textures/misc/enchanted_item_glint"
                    },
                    "geometry": {
                        "default": "geometry.mifjpn.tome_arcane" if is_arcane else "geometry.mifjpn.tome_standard"
                    },
                    "animations": {
                        "fp_hold": "animation.mifjpn.tome.first_person",
                        "tp_hold": "animation.mifjpn.tome.third_person"
                    },
                    "scripts": {
                        "animate": [
                            {"fp_hold": "c.is_first_person"},
                            {"tp_hold": "!c.is_first_person"}
                        ]
                    },
                    "render_controllers": ["controller.render.default"]
                }
            }
        })

def build_pack_icon(pack_root: Path):
    book_im = Image.open(pack_root / "textures" / "items" / "book_enchanted.png").convert("RGBA").resize((94, 94), Image.Resampling.LANCZOS)
    sp = np.array(book_im, dtype=np.float32) / 255.0

    res = 128
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)

    ring = np.exp(-((r - 0.72) ** 2) / 0.0022) + np.exp(-((r - 0.54) ** 2) / 0.0018) * (0.5 + 0.5 * np.cos(ang * 8.0))
    bg = (
        np.array([0.05, 0.04, 0.11], np.float32) * (1.0 - np.clip(r * 0.52, 0.0, 0.70))[..., None]
        + np.array([0.36, 0.14, 0.58], np.float32) * np.exp(-(r ** 2) * 2.2)[..., None] * 0.72
        + np.array([0.52, 0.88, 1.00], np.float32) * np.clip(ring, 0.0, 1.0)[..., None] * 0.48
    )
    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    bg = np.where(border[..., None], np.array([0.92, 0.74, 0.28], np.float32), bg)

    canvas = bg.copy()
    ox, oy = 17, 17
    fg_a = sp[..., 3:4]
    sub = canvas[oy:oy + 94, ox:ox + 94]
    canvas[oy:oy + 94, ox:ox + 94] = sub * (1.0 - fg_a) + sp[..., :3] * fg_a

    u8 = np.concatenate([np.clip(np.rint(np.clip(canvas, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8, mode="RGBA").save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
