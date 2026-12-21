# Mifjpn 3D Enchant & Grimoires PBR — Bedrock Edition

![Bedrock](https://img.shields.io/badge/Bedrock_Edition-26.0%2B-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.0-1f6feb?style=flat-square)
![Grimoires](https://img.shields.io/badge/3D_Attachables-5_Levitating_Tomes_%2B_Altar_PBR-9333ea?style=flat-square)
![Pipeline](https://img.shields.io/badge/RenderDragon-Vibrant_Visuals_PBR-8957e5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **Levitating 3D Attachable Grimoires, 128x128 Enchanting Altar PBR & Aurora Glint Overlay (`Mifjpn-Enchant-Bedrock.mcpack`)** engineered from scratch for **Minecraft Bedrock Edition 26.0+** (`min_engine_version: 1.26.0`, RenderDragon / Vibrant Visuals).

外部画像や第三者アセットを一切使用せず、**呼吸揺らぎ＆回転する浮遊魔法陣プレート付きの 3D Attachable 手持ち魔導書全5種**、エンチャント台（黒曜石・真紅ベルベット・ダイヤ象嵌・浮遊3D本）の 128x PBR 一式、およびオーロラ波形エンチャントグレア（`enchanted_item_glint.png`）を `NumPy` + `Pillow` から完全自動合成するオーバーレイパック（MITライセンス）です。

---

## Key Features / 技術仕様

* **5 Levitating 3D Attachable Grimoires & Tomes (`attachables/` + `models/entity/*.geo.json`)**
  * Full 3D handheld bound volumes for `enchanted_book`, `book`, `writable_book`, `written_book`, and `knowledge_book` with gentle levitation sway, fluttering bookmark ribbon, and a rotating luminous arcane sigil hovering above `enchanted_book` & `knowledge_book`.
* **128x128 Enchanting Altar & 256x128 Floating Altar Book PBR (`blocks/enchanting_table_*`, `entity/enchanting_table_book`)**
  * Specular obsidian (`R=24..42`), woven crimson velvet cloth, 24K gold filigree (`M=240`), diamond inlays, and glowing arcane runes (`E=220..230`).
* **128x128 Seamless Aurora Enchantment Glint (`textures/misc/enchanted_item_glint.png`)**
  * Dual-harmonic violet-cyan aurora interference pattern enriching enchanted gear across the entire game.

---

## Architecture / モジュール構成

| Path | Description |
| :--- | :--- |
| **`Mifjpn-Enchant-Bedrock.mcpack`** | Compiled Bedrock 26.0+ 3D grimoire, enchanting altar PBR & glint overlay |
| `Mifjpn-Enchant-Bedrock/` | Unpacked 3D tomes, attachables, altar PBR, entity book PBR, glint & `pack_icon.png` |
| `enchant_solver.py` | Periodic noise perturbation, Gaussian kernel & DirectX (`-Y`) normal/MER serializer |
| `enchant_assets.py` | 3D levitating grimoire builder, 128x book/altar PBR, aurora glint & `pack_icon.png` |
| `build_enchant_bedrock.py` | Clean build & `.mcpack` packager |

---

## Installation & Load Order / 導入と推奨ロード順

Import `Mifjpn-Enchant-Bedrock.mcpack` into Minecraft Bedrock Edition 26.0+ and place it **above** your base texture pack in **Active Resource Packs**:
（`.mcpack` を開くと、統合版へのインポートができます。リソースパック画面でベーステクスチャより**上**に配置してください）

1. **[`Mifjpn-PT-Clouds-Refurbish-Bedrock-Shader.mcpack`](https://github.com/mifjpn/mifjpn-pt-clouds-refurbish-addon)** *(or Clouds / Standard PT shader)*
2. **`Mifjpn-Enchant-Bedrock.mcpack`** — *3D levitating grimoires, 128x enchanting altar PBR & aurora glint*
3. **[`Mifjpn-3D-Tools-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3D-tools)** *(47 3D attachable tools/weapons & 128x forged PBR)*
4. **[`Mifjpn-Bow-Arrow-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Bow-Arrow-betrock)** *(128x 3D-relief bow & arrow PBR overlay)*
5. **[`Mifjpn-3DRail-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3DRail-bedrock)** *(3D handheld rails & 128x track PBR)*
6. **[`Mifjpn-3D-Ladder-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3D-Ladder-bedrock)** *(3D handheld ladder & 128x cedar-iron PBR)*
7. **[`Mifjpn-3D-Food-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3d-Food-betrock)** *(3D attachable handheld foods & 128x culinary PBR)*
8. **[`Mifjpn-3D-Exp-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3D-Exp-bedrock)** *(3D polyhedral experience crystals & Lissajous orbital PBR)*
9. **[`Mifjpn-3D-Bottles-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3D-bottols-bedrock)** *(3D attachable flasks & 128x refractive PBR bottles)*
10. **[`Mifjpn-Fire3D-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Fire3D-bedrock)** *(3D-relief fire & campfire PBR overlay)*
11. **[`Mifjpn-x128-FastLeaves.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Optional opaque foliage overlay)*
12. **[`Mifjpn-x128-Texture.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Base 128x128 PBR material pack)*

---

## License

MIT License
