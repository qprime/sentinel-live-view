# Sentinel Live View design

Live composes the preview, including the bed, stock, millimeter grid, work zero, and proposed drawing or carve. The viewer displays the finished image on the Pi. Preview requests read display content only. Job approval and controller communication belong to Live and Sender. See the [Sentinel Live design](https://github.com/qprime/sentinel-live/blob/main/docs/design.md).

## Viewer entry point

Run `viewer.py` with the full HTTP or HTTPS preview URL and an optional polling interval in seconds. The default interval is two seconds. The viewer starts black and polls immediately, then schedules each subsequent request after the preceding one finishes. See [Pi setup](../README.md#run-on-raspberry-pi-os).

A single background worker downloads and decodes PNGs. The Tk event loop keeps the last valid frame, scales it to the available screen area without changing the aspect ratio, and centers it on a black background. Press Escape to exit. The entry point and both parts of the polling loop are in [viewer.py](../viewer.py).

## Monitor power

Monitor power is optional and targets one named Wayland output through `wlopm`. The same worker that polls for previews serializes automatic power operations with successful responses. A completed drawing stays visible while it remains the active preview. A successful clear blanks the frame and starts the optional monotonic delay. The first successful clear at or beyond the deadline requests standby. A new image cancels the delay, and the first image after a clear or startup requests wake. An unchanged or failed poll preserves the displayed frame and power state. If a power request fails, a subsequent successful poll can retry it while the same preview state applies.

The explicit CLI command changes the output directly in the kiosk's Wayland session. Repeated clears after automatic standby and repeated requests for an active preview leave that manual state in place until another automatic transition. Monitor power commands have a timeout, and the viewer keeps polling after command failure. See the [monitor setup](../README.md#monitor-sleep-and-wake).

## Preview HTTP contract

The viewer takes a configurable URL. The planned Live publisher route is `GET /preview.png`.

| Response | Viewer action |
| --- | --- |
| `200 OK` with a valid `image/png` | Replace the frame and remember its optional `ETag`. |
| `304 Not Modified` following a conditional request | Keep the frame and its tag. |
| `204 No Content` | Show black and forget the previous tag. |
| Network, HTTP, or image error | Keep the last valid frame and tag, log the failure, and retry on the next poll. |

The viewer sends `Cache-Control: no-cache` and sends `If-None-Match` when it has a tag. Live should revalidate cached responses, return a new tag when the image changes, and publish a complete PNG before serving it. The viewer accepts up to 12 MiB and 8,847,360 pixels per image. The [standalone demo](../README.md#try-it-locally) uses a local HTTP server. Live already renders a local plot PNG. Its built-in HTTP publisher is planned.
