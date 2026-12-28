# SWG Source Win64 · Native face fix

**Experimental Direct3D 9 patch by Old Flurry** for [SWG Source Win64 QA 290d3b69a](https://github.com/SWG-Source/client-tools/releases/tag/win64-qa-290d3b69a). Use it when the face renders black while the scalp and hands still look normal.

[View the patch](patches/0001-native-face-readback.patch) · [View the regression test](tests/face_public.cpp) · [Upstream revision](https://github.com/SWG-Source/client-tools/commit/320e35f52bb441f4404f20f05fb902cb82039786)

The patch changes one renderer file, `Direct3d9_RenderTarget.cpp`. It leaves the stock two-row toolbar, UI, preferences and server behavior unchanged. Use your existing Source development server and its game data. No custom assets, launcher changes or graphics wrappers are required.

## What failed

On our Radeon RX 7600 XT, `GetRenderTargetData` reported success while reading black pixels into lower mip levels of a system-memory texture. A separate plain surface per render mip returned the expected colors. Each surface matches the full render target's format and dimensions, as required by [Direct3D 9](https://learn.microsoft.com/en-us/windows/win32/api/d3d9/nf-d3d9-idirect3ddevice9-getrendertargetdata).

The patch allocates surfaces on first use, reuses them for subsequent bakes and releases them on device loss. The final copy still crops rectangular textures. Render mip selection, the 512-pixel bake limit and the existing texture conversion stay unchanged.

| Native Windows D3D9 on one RX 7600 XT | Cases passed in each of 10 paired runs |
| --- | --- |
| Original system texture | 6 of 24, only mip 0 |
| Plain system surfaces | 24 of 24 |

Each run checks synthetic pixels at four render sizes from 512 to 64, full and half width, across three reuse cycles. The test checks both readback and the converted managed texture. Other GPUs may pass both paths. In-game verification on stock Source servers is still requested.

## Apply and build

Start in a new folder using a **VS 2026 x64 Developer Command Prompt**. Follow the [upstream Win64 guide](https://github.com/SWG-Source/client-tools/blob/320e35f52bb441f4404f20f05fb902cb82039786/docs/win64-native.md) for the v145 toolset, Git, CMake, Python 3.14+ and dependencies.

```bat
git clone https://github.com/edgewoodnm/SWG-Win64-QA-Fixes.git fixes
git clone --branch win64-qa-290d3b69a --depth 1 https://github.com/SWG-Source/client-tools.git client-tools
cd client-tools
git rev-parse HEAD
```

Confirm the checkout reads `320e35f52bb441f4404f20f05fb902cb82039786`. Stop if the check fails.

```bat
git apply --check ../fixes/patches/0001-native-face-readback.patch
git apply ../fixes/patches/0001-native-face-readback.patch
git diff --check
git diff --stat
python tools\build-vs2026\build.py --x64 --native-scene
python -m unittest discover -s tools/build-vs2026
```

For incremental builds with matching dependencies already built, append `--client-only` to the build command. Keep the matching PDBs locally.

## Compare on your GPU

From the `client-tools` root, run the following with no local `d3d9.dll` beside the test executable. The standalone test uses the upstream `SurfaceCopy.h`. You can run it before building the full client, without game assets or login.

```bat
cl /nologo /EHsc /O2 /W4 /std:c++17 /Isrc\engine\client\application\Direct3d9\src\win32 ..\fixes\tests\face_public.cpp d3d9.lib user32.lib
face_public.exe
face_public.exe --plain
```

The first run models the original path and can exit 1 on affected systems. The second models the fix and should report `Total passed=24/24` with exit 0.

## In-game verification

1. Back up a separate test installation with the game closed. Copy the five matching Release files listed in the upstream guide into it. Keep its normal Source data and login configuration.
2. Compare the same character before and after. Rotate the preview, switch characters and enter the world. Check faces on nearby characters as well.
3. Switch window modes, reconnect and check the preview again. Confirm the original toolbar remains intact. Report the build, GPU, driver and test totals. Keep account details, dumps, configs and game files private.

## Rollback

Close the test client and restore all five original files together. To undo the patch on an otherwise unchanged source checkout, run these commands from `client-tools`.

```bat
git apply -R --check ../fixes/patches/0001-native-face-readback.patch
git apply -R ../fixes/patches/0001-native-face-readback.patch
```

## Credit

SWG Source maintains the upstream client. **Old Flurry** contributed the native readback fix and regression test. [Free noncommercial reuse with Old Flurry credit](LICENSE) applies to our original contributions. Upstream and third-party material retains its own terms. This is an independent community project.
