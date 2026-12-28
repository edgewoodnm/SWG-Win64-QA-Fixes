# Win64 test guide

Run these checks in an x64 Visual Studio developer command prompt after following the [build guide](../README.md#build-a-local-client). Adjust the example paths to your checkout. Use an empty scratch directory for test executables.

```bat
set "KIT=C:\SWG-Source-DX12-IRISH"
set "SRC=C:\SWG-build"
set "OUT=C:\SWG-runtime"
mkdir C:\SWG-checks
cd /d C:\SWG-checks
python -B "%KIT%\dx12\tests\test_stock.py" "%SRC%" --runtime "%OUT%"
python -B "%KIT%\dx12\tests\test_track.py" "%SRC%"
python -B "%KIT%\dx12\tests\toolbar_test.py" "%SRC%"
cl /nologo /W4 /WX /O2 /fp:precise /std:c++17 /EHsc /I"%SRC%\src\engine\client\library\clientGame\src\shared\controller" "%KIT%\dx12\tests\test_flight.cpp" /Fe:test_flight.exe
test_flight.exe
call "%KIT%\dx12\tests\build_gl12_face_test.cmd" "%SRC%"
copy "%OUT%\dxcompiler.dll" .
copy "%OUT%\dxil.dll" .
gl12_face_test.exe
gl12_face_test.exe --plain
```

Run each command separately and stop on failure. Use the runtime check before adding game files. Omit `--runtime` for the source-only check after `--prepare-only`.

## What the checks cover

- **Stock behavior.** The build checks the pinned port and the hashes of 51 files. In [stock.json](stock.json), `"source"` restores a complete file from the pinned Source revision. Other entries give the expected input hash and a list of zero-based line positions, line counts to remove and replacement text. The tool applies edits from the end of each file and verifies the final content. The check compares 16 complete files with Source and checks the 24-slot pane, automatic command placement, renderer slider mapping and ability animation default.
- **Runtime.** The test verifies file names, checksums, AMD64 headers and the player guide. A full runtime contains 23 files including notices. No game installation is needed for these checks.
- **Motion.** The animation test covers high frame rates, zero time, pauses and queued clips. The flight test checks the manual steering time step from 30 through 500 FPS. It does not measure network latency or simulate a multiplayer flight.
- **UI.** The isolated binding test checks both presence and absence of the optional toolbar timer control.
- **Face baking.** The GPU tests exercise the native DX12 implementation with synthetic colors, mip chains and texture conversion. Expect 24 of 24 passes in each mode. Character appearance still needs an in-game check.

## Local test results

The x64 client and renderers built using Visual Studio 2026, MSVC 14.44.35207 and Windows SDK 10.0.26100.0. The stock, runtime, motion and UI checks passed. On a Radeon RX 7600 XT, both GPU modes passed 24 of 24. Native DX12 reached an offline Mos Eisley scene using stock data and passed both skin-bake mip-chain startup checks.

The restart test used temporary renderer overrides and then removed them to check saved preferences. Both Vulkan modes and native DX12 survived restarts. Closing a Vulkan window reproduced a final-frame failure before the fix. The updated client closed cleanly. Windows D3D9On12 compatibility mode produced a corrupted picture on the RX 7600 XT despite a successful startup. This build skips that path on the affected adapter. The workaround uses an alternate renderer and leaves the underlying Windows compatibility issue unresolved.

## Source server checks still needed

1. Start a separate test installation using your server's normal configuration. Compare the same face in the character selector and in the world. Check lighting, clothing, distant characters, loading screens and reconnects.
2. In **Options → Interface**, enable **Double Toolbar** and verify both rows, key bindings and new ability placement. Try the cooldown timer if the UI supplies it.
3. Follow [Graphics and client options](../GRAPHICS.md). Change the renderer using the slider, click **OK**, fully exit and relaunch. Check the running renderer and the picture. Repeat with two game windows and close them in reverse order.
4. Run through a crowded area and compare first-person and chase-camera manual turns in space at low and high refresh rates. Check normal travel, commands, group interactions and automatic flight.
5. Record the GPU, driver, Windows version, renderer, build revision and reproducible steps. Keep accounts, private server addresses and personal files out of reports.
