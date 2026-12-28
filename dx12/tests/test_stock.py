"""Check a prepared client tree and, optionally, a local runtime. No game data needed."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build


def check_source(tree):
    build.check_tree(tree, True)
    changes = json.loads((build.HERE / "stock.json").read_text("ascii"))
    restored = [path for path, action in changes.items() if action == "source"]
    build.require(len(restored) == 16, "Review the stock restoration list")
    for name in restored:
        baseline = subprocess.check_output(["git", "-C", tree, "show", build.START + ":" + name])
        build.require(baseline.replace(b"\r\n", b"\n") == (tree / name).read_bytes().replace(b"\r\n", b"\n"),
                      f"Stock source differs: {name}")
    page = tree / "src/game/client/library/swgClientUserInterface/src/shared/page"
    toolbar = (page / "SwgCuiToolbar.cpp").read_bytes()
    build.require(b"DEFAULT_ITEM_COUNT_PER_PANE = 24;" in toolbar and b"s_autoPlaceNewCommands" not in toolbar,
                  "Unexpected toolbar layout or command placement override")
    graphics = (page / "SwgCuiOptGraphics.cpp").read_bytes()
    build.require(b"position == 3 ? 4 : position" in graphics and b"sliderX64GraphicsBackend" in graphics,
                  "Renderer slider mapping changed")
    combat = tree / "src/engine/client/library/clientGame/src/shared/combat/GroundCombatActionManager.cpp"
    build.require(b"bool s_instant = false;" in combat.read_bytes(), "Review ability animation default")
    print(f"PASS {len(build.FILES)} source hashes, {len(restored)} stock files, toolbar and graphics defaults")


def check_runtime(root):
    required = set(build.PROJECTS.values()) | {"D3DX9_43.dll", "D3DCompiler_43.dll", "dxil.dll", "dxcompiler.dll",
                                              "GRAPHICS.md", "notices/Community.txt", "notices/D3DX-LICENSE.txt",
                                              "notices/D3DX-NOTICE.md", "notices/DXC-LICENSE-LLVM.txt",
                                              "notices/DXC-LICENSE-MS.txt", "notices/DXC-LICENSE-MIT.txt"}
    if (root / "d3d9.dll").exists():
        required.update({"d3d9.dll", "dxvk_compat_d3d9.dll", "notices/DXVK-1.10.3.txt", "notices/DXVK-2.6.2.txt"})
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    build.require(actual == required | {"SHA256SUMS.txt"}, "Unexpected runtime contents")
    entries = (root / "SHA256SUMS.txt").read_text("ascii").splitlines()
    build.require(sorted(entries) == sorted(f"{build.digest(root / n)}  {n}" for n in required),
                  "Runtime checksums differ")
    for name in required:
        if name.lower().endswith((".exe", ".dll")):
            build.require_x64(root / name)
    build.require(build.digest(root / "GRAPHICS.md", True) == build.digest(build.HERE.parent / "GRAPHICS.md", True),
                  "Runtime guide differs")
    print(f"PASS {len(actual)} runtime files, AMD64 binaries and graphics guide")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--runtime", type=Path, help="Fresh output before copying to a game folder")
    args = parser.parse_args()
    check_source(args.tree)
    if args.runtime:
        check_runtime(args.runtime)
