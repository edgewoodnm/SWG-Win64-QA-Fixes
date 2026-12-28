"""Build the community Win64 client in an isolated checkout. In memory of IRISH."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SOURCE = "https://github.com/SWG-Source/client-tools.git"
START = "949451032647e45e42c3aaef3f41b132c8af36e3"
PORT = "0dc21e65c213a429628aaf3d51f2a6625c108737"
BUNDLE = ("https://raw.githubusercontent.com/edgewoodnm/SWG-2.0-64-bit-Source/"
          "62a2e7deb5fd157f3e341456de03ff9129e39156/client/swg-2.0-64bit-client.bundle")
BUNDLE_SHA = "613b0db552a20d09bb8d08b56402761e255ee09577b2c1a6f629615797e19b2a"
FILES = json.loads((HERE / "files.json").read_text("ascii"))
PROJECTS = {"SwgClient": "SwgClient_r.exe", "DllExport": "DllExport.dll",
            "Direct3d9": "gl05_r.dll", "Direct3d9_ffp": "gl06_r.dll",
            "Direct3d9_vsps": "gl07_r.dll", "Direct3d12": "gl12_r.dll", "dpvs": "dpvs.dll"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(tree, *args):
    return subprocess.check_output(
        ["git", "-C", str(tree), *args], text=True, encoding="utf-8").strip()


def digest(path, text=False):
    data = path.read_bytes()
    return sha256(data.replace(b"\r\n", b"\n") if text else data).hexdigest()


def check_tree(tree, updated):
    require(git(tree, "rev-parse", "HEAD") == PORT, "Unexpected base commit")
    require(not git(tree, "diff", "--cached", "--name-only"), "Unexpected staged files")
    changed = set(git(tree, "diff", "--name-only", "HEAD").splitlines())
    expected = {path for path, (before, _) in FILES.items() if before} if updated else set()
    require(changed == expected, f"Unexpected source changes: {sorted(changed ^ expected)}")
    for path, pair in FILES.items():
        dest = tree / path
        want = pair[int(updated)]
        if want is None:
            require(not dest.exists(), f"Header already exists: {path}")
        else:
            require(digest(dest, text=True) == want, f"Source mismatch: {path}")


def restore_stock(tree):
    """Use stock Source files or remove selected port changes while keeping x64 fixes."""
    steps = json.loads((HERE / "stock.json").read_text("ascii"))
    for name, step in steps.items():
        require(name in FILES, "Unknown stock restoration target")
        dest = tree / name
        if step == "source":
            data = subprocess.check_output(["git", "-C", str(tree), "show", START + ":" + name])
        else:
            expected, edits = step
            require(digest(dest, True) == expected, f"Unexpected restoration input: {name}")
            lines = dest.read_bytes().replace(b"\r\n", b"\n").splitlines(True)
            # Zero-based line, number of lines removed, replacement text.
            for pos, count, text in reversed(edits):
                require(0 <= pos <= pos + count <= len(lines), f"Invalid line range: {name}")
                lines[pos:pos + count] = [text.encode("latin1")]
            data = b"".join(lines)
        dest.write_bytes(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))


def prepare(tree, local):
    require(not tree.exists(), "Choose a new build directory or use --resume")
    if local:
        subprocess.run(["git", "clone", "--no-local", "--no-checkout", str(local.resolve()),
                        str(tree)], check=True)
    else:
        tree.mkdir(parents=True)
        git(tree, "init", "-q")
        git(tree, "fetch", "--no-tags", "--depth=1", SOURCE, START)
        git(tree, "update-ref", "refs/heads/source-base", START)
        with TemporaryDirectory() as temp:
            bundle = Path(temp) / "client.bundle"
            with urlopen(BUNDLE, timeout=120) as response:
                bundle.write_bytes(response.read(4 * 1024 * 1024))
            require(digest(bundle) == BUNDLE_SHA, "Unexpected DX12 source bundle")
            git(tree, "bundle", "verify", str(bundle))
            git(tree, "fetch", str(bundle), "refs/heads/swg2-x64")
            require(git(tree, "rev-parse", "FETCH_HEAD") == PORT, "Unexpected DX12 commit")
    git(tree, "config", "core.autocrlf", "true")
    git(tree, "checkout", "--detach", PORT)
    check_tree(tree, False)
    change = str(HERE / "client.patch")
    git(tree, "apply", "--check", change)
    git(tree, "apply", change)
    restore_stock(tree)
    for path, (before, _) in FILES.items():
        if before is None:
            with (tree / path).open("xb") as output:
                output.write((HERE / Path(path).name).read_bytes())
    check_tree(tree, True)
    git(tree, "diff", "--check")
    print(f"Verified {len(FILES)} files for the vanilla DX12 client.")


def check_dependencies(tree):
    # Verify what the compiler actually sees, including cached dependency trees.
    deps = tree / "deps_x64"
    for name, version, expected in [
        ("d3dx", "9.29.952.8", "a65c31bde74857156efcb193fc6e6cacb5be9fefd6d33520d602da7536e8e35f"),
        ("dxc", "1.8.2505", "6eb2ac09e85006ad1775f048a14f3d6832d97126a45db98d59e7f716c03945de"),
    ]:
        entries = sorted(p.relative_to(deps).as_posix() + " " + digest(p)
                         for p in (deps / name).rglob("*") if p.is_file())
        require(sha256("\n".join(entries).encode()).hexdigest() == expected,
                f"Unrecognized {name} files. Expected Microsoft {name} {version}.")


def compile_client(tree, vs18):
    check_tree(tree, True)
    flags = ["/p:PlatformToolset=v143"]
    if vs18:
        flags = ["/p:PlatformToolset=v145", "/p:VCToolsVersion=14.44.35207",
                 "/p:WindowsTargetPlatformVersion=10.0.26100.0"]
    env = dict(os.environ, CL="/MP2", _LINK_="/PDBALTPATH:%_PDB%")
    command = ["MSBuild.exe", "src/build/win32/swg_x64.proj", "/m:4",
               "/nologo", "/v:minimal", "/nr:false", *flags]
    subprocess.run([*command, "/t:FetchD3dx;FetchDxc"], env=env, cwd=tree, check=True)
    check_dependencies(tree)
    subprocess.run([*command, "/t:Build"], env=env, cwd=tree, check=True)


def require_x64(path):
    with path.open("rb") as f:
        require(f.read(2) == b"MZ", f"Invalid executable: {path.name}")
        f.seek(60)
        f.seek(struct.unpack("<I", f.read(4))[0])
        require(f.read(6) == b"PE\x00\x00\x64\x86", f"Expected AMD64: {path.name}")


def package(tree, out, dxvk):
    """Stage only the local binaries and notices from the build."""
    require(not out.exists(), "Choose a new output directory")
    deps = tree / "deps_x64"
    paths = {name: tree / "src/compile/x64" / project / "Release" / name
             for project, name in PROJECTS.items()}
    for name in ["dxcompiler.dll", "dxil.dll"]:
        paths[name] = deps / "dxc/bin/x64" / name
    for name in ["D3DX9_43.dll", "D3DCompiler_43.dll"]:
        paths[name] = deps / "d3dx/bin" / name
    for src in paths.values():
        require_x64(src)
    for name in ["LICENSE-LLVM.txt", "LICENSE-MS.txt", "LICENSE-MIT.txt"]:
        paths["notices/DXC-" + name] = deps / "dxc" / name
    for name in ["LICENSE.txt", "NOTICE.md"]:
        paths["notices/D3DX-" + name] = deps / "download/d3dx" / name
    paths["notices/Community.txt"] = HERE.parent / "LICENSE"
    paths["GRAPHICS.md"] = HERE.parent / "GRAPHICS.md"
    require(all(src.is_file() for src in paths.values()), "Missing dependency notices")
    out.mkdir(parents=True)
    (out / "notices").mkdir()
    hashes = []
    for name, data in sorted(dxvk.items()):
        dest = out / name
        dest.write_bytes(data)
        if name.endswith(".dll"):
            require_x64(dest)
        require(digest(dest) == sha256(data).hexdigest(), f"Write failed for {name}")
        hashes.append(f"{digest(dest)}  {name}\n")
    for name, src in sorted(paths.items()):
        dest = out / name
        shutil.copyfile(src, dest)
        h = digest(src)
        require(h == digest(dest), f"Copy failed for {name}")
        hashes.append(f"{h}  {name}\n")
    (out / "SHA256SUMS.txt").write_bytes("".join(hashes).encode("ascii"))
    print("Local runtime verified:", out)
    print("In memory of IRISH.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tree", type=Path, help="New short build path, outside your game install")
    p.add_argument("--local", type=Path, help="Local repository containing the published DX12 commit")
    p.add_argument("--resume", action="store_true", help="Recheck an already prepared tree and build")
    p.add_argument("--prepare-only", action="store_true", help="Stop before MSBuild")
    p.add_argument("--vs18", action="store_true", help="VS 2026 with 14.44 compiler and SDK 26100")
    p.add_argument("--out", type=Path, help="New directory for a local runtime after compilation")
    p.add_argument("--without-dxvk", action="store_true", help="Omit both optional Vulkan libraries")
    a = p.parse_args()
    tree = a.tree.resolve()
    if a.resume and (a.local or a.prepare_only):
        p.error("--resume uses an existing prepared tree")
    if a.prepare_only and a.out:
        p.error("--out requires a build")
    if not a.resume:
        prepare(tree, a.local)
    if not a.prepare_only:
        compile_client(tree, a.vs18)
        check_tree(tree, True)
        if a.out:
            from fallback import collect
            package(tree, a.out.resolve(), {} if a.without_dxvk else collect())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(f"Build stopped: {e}")
