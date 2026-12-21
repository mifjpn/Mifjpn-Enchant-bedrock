import uuid
import time
import shutil
import zipfile
from pathlib import Path

from enchant_solver import write_json_nobom
from enchant_assets import (
    build_enchanting_table_and_glint,
    build_3d_handheld_tomes,
    build_pack_icon,
)

BASE_DIR = Path.cwd()
PACK_DIR = BASE_DIR / "Mifjpn-Enchant-Bedrock"
MCPACK_PATH = BASE_DIR / "Mifjpn-Enchant-Bedrock.mcpack"

def package_mcpack(src_dir: Path, mcpack_path: Path):
    if mcpack_path.exists():
        mcpack_path.unlink()
    with zipfile.ZipFile(mcpack_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(src_dir).as_posix())

def main():
    t0 = time.perf_counter()
    if PACK_DIR.exists():
        shutil.rmtree(PACK_DIR)
    PACK_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/3] Synthesizing 128x Enchanting Table PBR, 256x128 3D Altar Book PBR & Aurora Enchantment Glint...")
    build_enchanting_table_and_glint(PACK_DIR, res=128)

    print("[2/3] Generating 5 Levitating 3D Attachable Handheld Grimoires/Tomes, 128x Book PBR & pack_icon.png...")
    build_3d_handheld_tomes(PACK_DIR)
    build_pack_icon(PACK_DIR)

    print("[3/3] Writing manifest.json (min_engine_version: [1, 26, 0]) & packaging Mifjpn-Enchant-Bedrock.mcpack...")
    write_json_nobom(PACK_DIR / "manifest.json", {
        "format_version": 2,
        "header": {
            "name": "Mifjpn 3D Enchant & Grimoires PBR (Bedrock)",
            "description": "Levitating 3D Attachable Grimoires, Hovering Arcane Sigils, 128x Enchanting Altar PBR & Aurora Glint for Bedrock 26.0+",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.enchant.bedrock.pbr.header.v1")),
            "version": [1, 0, 0],
            "min_engine_version": [1, 26, 0]
        },
        "modules": [{
            "type": "resources",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.enchant.bedrock.pbr.module.v1")),
            "version": [1, 0, 0]
        }],
        "capabilities": ["pbr"]
    })

    package_mcpack(PACK_DIR, MCPACK_PATH)
    elapsed = time.perf_counter() - t0
    print(f"[OK] Built {PACK_DIR.name} in {elapsed:.2f}s -> {MCPACK_PATH.name} ({MCPACK_PATH.stat().st_size / 1024:.1f} KB)")

if __name__ == "__main__":
    main()
