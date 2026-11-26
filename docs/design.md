# Sentinel Live View design

Live composes the preview, including the bed, stock, millimeter grid, work zero, and proposed drawing or carve. The viewer displays the finished image on the Pi. Preview requests read display content only. Job approval and controller communication belong to Live and Sender. See the [Sentinel Live design](https://github.com/qprime/sentinel-live/blob/main/docs/design.md).

## Viewer entry point

Run `viewer.py` with the full HTTP or HTTPS preview URL and an optional polling interval in seconds. The default interval is two seconds. The viewer starts black and polls immediately, then schedules each subsequent request after the preceding one finishes. See [Pi setup](../README.md#run-on-raspberry-pi-os).

A single background worker downloads and decodes PNGs. The Tk event loop keeps the last valid frame, scales it to the available screen area without changing the aspect ratio, and centers it on a black background. Press Escape to exit. The entry point and both parts of the polling loop are in [viewer.py](../viewer.py).

## Preview HTTP contract

The viewer takes a configurable URL. The proposed Live route is `GET /preview.png`.

| Response | Viewer action |
| --- | --- |
| `200 OK` with a valid `image/png` | Replace the frame and remember its optional `ETag`. |
| `304 Not Modified` following a conditional request | Keep the frame and its tag. |
| `204 No Content` | Show black and forget the previous tag. |
| Network, HTTP, or image error | Keep the last valid frame and tag, log the failure, and retry on the next poll. |

The viewer sends `Cache-Control: no-cache` and sends `If-None-Match` when it has a tag. Live should revalidate cached responses, return a new tag when the image changes, and publish a complete PNG before serving it. The viewer accepts up to 12 MiB and 8,847,360 pixels per image. The viewer is usable with a test server while the [Live publisher and renderer](issue-drafts.md) are pending.
