# SWG Source · Win64 DirectX 12

**In memory of IRISH.**

A contribution from **edgewoodnm** to the SWG Source community.

[Download the developer kit](https://github.com/edgewoodnm/SWG-Win64-QA-Fixes/releases/tag/dx12-irish-v1) · [Build instructions](#build-a-local-client) · [Graphics and client options](GRAPHICS.md) · [Tests](dx12/TESTING.md) · [Community license](LICENSE)

This kit builds the complete Windows x64 client with native DirectX 12 as the default renderer. It preserves the original 24-slot, two-row toolbar and uses your Source server's existing login configuration, UI and game data. The build runs locally. The download contains source changes, build tools and tests. Supply your own authorized game files and dependencies.

## What is included

| Area | Behavior |
| --- | --- |
| Graphics | Native DirectX 12, volumetric clouds, weather, terrain detail, longer view distances and texture-detail controls from the SWG 2.0 port. HD packs remain optional and separate. |
| Faces | Restores full mip chains for DirectX 12 character baking. Uses reusable readback surfaces on the Direct3D 9 fallback. |
| Startup | Preserves renderer preferences between sessions. One client owns recovery tracking so secondary windows and clean exits do not count as failed starts. |
| Movement | Includes Malakai’s high-frame-rate running fix and an adjustment to manual space flight timing. Automatic flight and network scheduling keep their original timing. |
| Settings | Merges machine preferences across windows, preserves character camera choices and fixes AFK drafts, command-button opacity, Windows-key options and several reset defaults. |
| UI and stability | Skips a missing optional cooldown checkbox, guards invalid GCW map widgets, protects object registrations during cleanup and skips a final frame if its window has already closed. |

This independent test build uses the stock Source commands, travel list, ability placement, space travel and network status checks. Instant ability animations are off by default. The kit adds no custom planets, items, encounters, artwork, server modules or replacement UI files.

**After a graphics change**, click OK, fully exit the client and launch the same copy again. In Options → Graphics, confirm the selected mode says **running now**. See [Graphics and client options](GRAPHICS.md) for renderer selection, performance settings, the second toolbar row and troubleshooting. The same guide is included in the locally built runtime.

**RX 7600 XT** users should choose native DX12 or Vulkan. On the affected adapter the client skips Windows D3D9On12 compatibility mode to avoid a corrupted display. Include the Vulkan libraries in the build for this fallback.

## Build a local client

Use **Windows x64**, **Git for Windows**, **Python 3.10+**, and a Visual Studio x64 developer prompt with Desktop development with C++, MSVC v143 and a Windows SDK. Use a short path with room for a complete build. Internet access is required for the first build.

Extract the release kit or clone this repository. From the directory containing this README, choose two **new** folders outside the game installation.

```bat
python -B dx12\build.py C:\SWG-build --out C:\SWG-runtime
```

The tested VS 2026 configuration uses the 14.44.35207 compiler with the v145 build rules and the Windows SDK 10.0.26100.0. With those components installed, run this version instead.

```bat
python -B dx12\build.py C:\SWG-build --vs18 --out C:\SWG-runtime
```

The tool fetches the [SWG Source baseline](https://github.com/SWG-Source/client-tools/commit/949451032647e45e42c3aaef3f41b132c8af36e3) and verifies [Malakai’s original DX12 bundle](https://github.com/edgewoodnm/SWG-2.0-64-bit-Source/tree/62a2e7deb5fd157f3e341456de03ff9129e39156/client) at `0dc21e65c213a429628aaf3d51f2a6625c108737`. It checks source hashes before and after the patch, compiles the client and renderers, then checks the x64 runtime files and writes `SHA256SUMS.txt`. It does not install, launch or connect to a server.

- Use `--prepare-only` without `--out` to inspect the patched source before compiling. Continue with `--resume` and your original build path.
- Use `--local PATH` for a local Git repository containing the original port commit.
- The runtime includes the two Vulkan alternatives from [DXVK 2.6.2](https://github.com/doitsujin/dxvk/releases/tag/v2.6.2) and [1.10.3](https://github.com/doitsujin/dxvk/releases/tag/v1.10.3). The tool checks the archives, DLLs and notices. Use `--without-dxvk` to leave these modes unavailable.
- MSBuild uses the upstream Microsoft D3DX and DXC dependencies. Only use components you are authorized to build and run, including dPVS. Keep the assembled runtime local. No game archives or third-party binaries are distributed here.

## Test on a Source development server

1. Close the game. Make a separate copy of a working Source game installation and keep your normal copy intact. Preserve the server's own game archives, UI and login configuration. Back up any local graphics wrappers.
2. Copy the contents of the new runtime directory into the test copy. Check the effective `[ClientGraphics]` settings below. Avoid later overrides, including settings written by a launcher.
3. Run `SwgClient_r.exe` with the test folder as its working directory. Confirm **DirectX 12 native** in Graphics. Change a setting, exit normally, and confirm it survives a restart. Test character preview, loading into the world, both toolbar rows, running and manual flight.

```ini
[ClientGraphics]
launcherGraphicsBackend=-1
rasterMajor=7
```

The client selects backend 4 and loads `gl12_r.dll` by default. The two values above allow a saved player selection to take effect. Forcing `rasterMajor=12` overrides it. To roll back, close the test client and use the untouched installation.

## Verification

See [test commands and results](dx12/TESTING.md). Please report the GPU, driver, Windows build, renderer, symptoms and steps to reproduce. Keep account details, crash dumps and personal configuration private.

The [separate native D3D9 patch](NATIVE-D3D9.md) targets the earlier QA 290d3b69a branch. The DX12 build already includes its own adapted fallback fix. Applying the two patch sets together is unsupported.

## Credits

- **SWG Source and contributors** — original client-tools project.
- **Malakai (Final)** — SWG 2.0 x64 port, native DirectX 12 renderer and high-frame-rate running correction.
- **edgewoodnm** — community integration, rendering fixes, flight timing, settings, stability changes and regression tests.

The [SWG Source Community Contribution License](LICENSE) grants noncommercial use and integration of the contributor’s original work. The game, upstream code and dependencies retain their respective owners and terms.
