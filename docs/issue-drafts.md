# GitHub issue drafts

## Sentinel Live View — Bring up the fullscreen preview on the Pi

Bring up the dedicated shop monitor with a Pi running the Python viewer. It should show the current Sentinel Live preview without keyboard or mouse interaction after boot.

- [ ] On the target Pi and monitor, confirm a PNG fills the screen as far as its aspect ratio allows.
- [ ] Publish a second image and confirm the display updates within a few seconds.
- [ ] Clear the active preview and confirm the display goes black. Publish another image and confirm it comes back.
- [ ] Interrupt the network and confirm the viewer retains the last image and resumes polling on recovery.
- [ ] Reboot the Pi and confirm the viewer starts automatically.
- [ ] Repeat the display and clear checks against the Live endpoint once it is available.

## Sentinel Live — Render a CNC layout preview on a millimeter grid

Compose a top-down preview from the selected machine profile, the recorded stock size and placement, and the compiled job. Start with the matching SVG from the plot compiler. The same view should support a top-down carve preview when the compiler can provide its geometry.

- [ ] Draw the full configured XY work area, stock outline, and proposed drawing or carve at the same scale. If the profile only records axis travel, label the outline as the work area.
- [ ] Label the millimeter grid in work coordinates and mark work zero and the positive X and Y directions.
- [ ] Position the stock and job using the recorded setup. Verify that a known point in the preview has the same coordinates as in the job, including with work zero away from the machine origin.
- [ ] After a placement adjustment in Live, render the revised compile and show the shifted layout.
- [ ] If the geometry or recorded setup is insufficient to place the job, report that in Live and clear the obsolete preview.

## Sentinel Live — Serve the active preview to Sentinel Live View

Make the current preview available to the display Pi from a stable HTTP URL on the shop network. Follow the [preview HTTP contract](design.md#preview-http-contract).

- [ ] Serve the complete current PNG at `GET /preview.png` with `Content-Type: image/png` and an `ETag`.
- [ ] Return `304` for a matching `If-None-Match` when the same preview is still active.
- [ ] Return `204` before the first preview and when Live clears or invalidates the active preview.
- [ ] Replace the PNG atomically so a poll sees a complete image even while Live publishes another one.
- [ ] Confirm that a successful recompile replaces the active preview and a late result for an older revision cannot overwrite it.
