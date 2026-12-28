"""Collect the optional Vulkan renderers from checksum-pinned upstream archives."""
from hashlib import sha256
from io import BytesIO
import tarfile
from urllib.request import urlopen

RELEASES = (
    ("2.6.2", "d3d9.dll", "9d6f54a1ade20d1d27dd421024717a636f3d8c68",
     "17761876556afd55736cb895d184f5a1c55d43350f1b1e3b129f8d28706d7992",
     "01e7ae2b0544b6031fe695fd16fbc76786ded57fdbe3f6bd11eee7c98d2c370d",
     "a5cb1a6ded7d2d7e92d550ba28edd21be2d1d4044662b399887351023e30ce64"),
    ("1.10.3", "dxvk_compat_d3d9.dll", "e4fd5e9e8d335e8a2c0814829207cbd421f7e40e",
     "8d1a3c912761b450c879f98478ae64f6f6639e40ce6848170a0f6b8596fd53c6",
     "7129d7e67b9abb06608fe1c30bec4c7a7c7f0649198e39425cd7ef322569c383",
     "240101b852af584ded719e7335a36f9a3aae3ac816774cf3f460c00d2c88c161"),
)


def checked(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("DXVK checksum mismatch")
    return data


def read(url, cache, name):
    if cache is not None:
        return (cache / name).read_bytes()
    with urlopen(url, timeout=120) as response:
        return response.read(16 * 1024 * 1024)


def collect(cache=None):
    files = {}
    for version, name, commit, checksum, dll, license_hash in RELEASES:
        archive = f"dxvk-{version}.tar.gz"
        url = f"https://github.com/doitsujin/dxvk/releases/download/v{version}/{archive}"
        raw = checked(read(url, cache, archive), checksum)
        with tarfile.open(fileobj=BytesIO(raw), mode="r:gz") as tar:
            entry = tar.getmember(f"dxvk-{version}/x64/d3d9.dll")
            if not entry.isfile() or entry.size > 5_000_000:
                raise ValueError("Unexpected DXVK archive member")
            files[name] = checked(tar.extractfile(entry).read(), dll)
        url = f"https://raw.githubusercontent.com/doitsujin/dxvk/{commit}/LICENSE"
        text = checked(read(url, cache, "LICENSE-" + version), license_hash)
        files[f"notices/DXVK-{version}.txt"] = text
    return files
