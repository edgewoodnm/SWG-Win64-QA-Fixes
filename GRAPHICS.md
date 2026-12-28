# Graphics and client options for SWG Source Win64

**To change renderers, open Options → Graphics, scroll below Interface size, move the Graphics slider, and click OK. Fully exit the game and start it again.** Returning to character selection leaves the current renderer loaded.

## Check your choice

1. For the first test, use one game window. Take a picture of your current settings before you change them.
2. In **Options → Graphics**, scroll down inside the right panel. The **Graphics** slider has four positions. Its label shows **running now** for the active renderer or **on the next start** for a pending change. Hover over the slider to check which renderer is active.
3. Click **OK** and exit normally. Wait for the client to close. Launch the same copy again and check for **running now** next to your choice. Some settings apply immediately. Restart after tuning to check that your choices were saved and all textures reloaded.

| Slider position, from left to right | When to try it |
| --- | --- |
| 1 · Vulkan | An alternative if native DX12 has visual problems or stutters on your PC. Requires the standard DXVK library and a compatible driver. |
| 2 · Vulkan for older cards | Try this when your GPU or driver has trouble with the newer Vulkan path. Requires the older DXVK library and Vulkan support. |
| 3 · DirectX 12 (compatibility) | Uses Windows to run the older graphics path through DirectX 12. Try this if the other modes fail to start. |
| 4 · DirectX 12 native | Default. Start here to use the native renderer. |

The Vulkan choices need the optional DLLs from a full build. Hardware and drivers affect performance. Changing the renderer alone does not lower the other graphics settings.

**Radeon RX 7600 XT** owners should use **DirectX 12 native** or **Vulkan**. The Windows compatibility renderer produced a dark screen with colored dots across the HUD on our test card. The client skips that renderer on the affected model and tries Vulkan first. Your selection is preserved. If the slider still says **on the next start**, hover over it or check the log to see what actually loaded. Pick the working mode and click **OK** to keep it.

## Tune what you see

Change one setting at a time and compare the same view, first standing still and then moving. Give the scenery a moment to update after moving a slider.

| What you notice | Where to start |
| --- | --- |
| Slow in cities or forests | In **Graphics**, lower **Distant buildings**, **Distant trees** and **Distant bushes and rocks**. Off for buildings returns to normal SWG distances. In **Terrain**, reduce the nearby vegetation distances as needed. |
| Slow near water, in storms or outdoors | Disable **Water reflects the world** and **Distant shadows**. Try **Sky clouds → classic SWG (flat)**, lower **Weather effects** and reduce particle limits. |
| Soft textures or memory pressure | **Texture detail → standard** uses original game detail. High and Ultra can use finer textures when present. This kit supplies no HD textures. Restart to reload every texture. |
| Ground detail pops into view | Try **Realistic ground** and **Smooth ground detail**. **New ground** needs native DX12 with Realistic ground. For more speed, try turning off **Full ground detail at every distance**. |
| Small text or controls | **Graphics → Interface size** scales the whole UI. Start with automatic. Changing scale can move windows back to their default positions. |
| Uneven frame pacing | Start with **Frame rate matches monitor**. Try **Steady half frame rate** separately on a fixed-refresh display. Compare turning in the same place. **Edge smoothing (FXAA)** softens jagged edges. |
| Busy space background or camera lag | **Graphics → Space background → classic SWG** restores the original sky. **Interface → Space Camera Elasticity** changes third-person camera follow. Zero follows directly. Higher values smooth movement and add delay. Compare with first-person flight. |
| Other characters appear to jump | Try **Smooth movement of other players and creatures**. **Instant ability animations** is off by default. It changes animation timing, and the server still determines the outcome. |

## Other client-side options

- **Interface** has **Double Toolbar** for the original second row. Turn it on for two rows of 12. Raise **Command Button Opacity** if the buttons are hard to see. Some UI versions also offer the cooldown timer.
- **Controls** holds cockpit camera controls. **Keymap** changes bindings. Check the active preset before resetting a keymap because a reset can replace custom bindings. Check the Windows key settings separately for fullscreen and windowed play.
- **AFK** sets the automatic away delay and reply for the current character. Click **OK** to keep an edited reply.
- **OK** saves settings. **Cancel** asks the panel to restore the values you opened it with. Key bindings can save when switching tabs. **Reset Defaults** affects supported controls on the current page. Check the confirmation before accepting.
- The renderer and many graphics controls are shared by clients using the same installation. Some settings, including space camera elasticity, are character-specific. Close other game windows when troubleshooting settings.

## If it switches back or will not start

First check that you reopened the same installation. In the client folder, look near the end of `SwgClient_x64_graphics.log` for the latest startup and the renderer that actually loaded. Startup recovery can select a fallback if a renderer fails. Avoid repeatedly forcing a renderer that fails on your PC.

If your launcher offers a graphics mode, select **Automatic** to let the game choose. An older setup utility can change display settings but cannot select all four Win64 renderers. The in-game slider works without a new launcher.

**For testers managing a separate installation**, close all clients and back up the configuration before editing it. Check the effective values in the existing `[ClientGraphics]` section, including any overrides in `options.cfg`. Preserve the rest of the file and the server's settings.

```ini
[ClientGraphics]
launcherGraphicsBackend=-1
rasterMajor=7
```

These values let the saved preference decide. A forced `rasterMajor=12` selects native DX12. A launcher setting of 0 through 4 overrides the saved choice. Those numbers use a different order from the slider. A launcher may rewrite its configuration each time it starts.

If the picture is unreadable, you can recover in a standalone test installation. Keep `rasterMajor=7` and set `launcherGraphicsBackend=4` for one launch of native DX12, or `0` for Vulkan if installed. Exit normally, return the override to `-1` and check the next startup. Restore your backup if necessary.

Keep `local_machine_options.iff` writable. This binary file holds installation preferences. Avoid editing it by hand. If the test installation no longer starts, use your untouched installation and report the renderer, GPU, driver and what changed. Keep login information, private configuration and character files out of reports.
