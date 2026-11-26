# Sentinel Live View

A fullscreen display for Sentinel Live previews. Live composes the bed, stock, millimeter grid, work zero, and proposed drawing or carve into one PNG. The viewer polls for that image, fits it to the monitor, and displays black when Live clears the preview.

## Run on Raspberry Pi OS

Install Tk and Pillow, then run the viewer from a graphical session. Use the actual URL of the Live preview endpoint in place of the example. Press Escape to exit.

```sh
sudo apt install python3-tk python3-pil.imagetk
/usr/bin/python3 viewer.py http://live-host:8080/preview.png
```

The default interval is two seconds. Use `--interval 5` to poll every five seconds. The image keeps its aspect ratio and is centered on black. A failed request or invalid image leaves the last valid image on screen.

### Start when the Pi boots

On a Raspberry Pi OS desktop using labwc, enable desktop auto login in `raspi-config` and turn off Screen Blanking for the kiosk. Add this line to the executable `~/.config/labwc/autostart`, adjusting the path and URL for your setup.

```sh
/usr/bin/python3 "$HOME/sentinel-live-view/viewer.py" http://live-host:8080/preview.png &
```

On Raspberry Pi OS Lite, install `xserver-xorg` and `xinit` as well. Start the viewer from the Pi's local console.

```sh
startx /usr/bin/python3 "$HOME/sentinel-live-view/viewer.py" http://live-host:8080/preview.png -- -s 0 -dpms
```

For Lite boot startup, enable console auto login in `raspi-config` and add that command to the login shell's startup file, guarded so only the physical console starts X. For the default shell, add the following to `~/.profile`.

```sh
if [ -z "${DISPLAY:-}" ] && [ "$(tty)" = /dev/tty1 ]; then
    startx /usr/bin/python3 "$HOME/sentinel-live-view/viewer.py" http://live-host:8080/preview.png -- -s 0 -dpms
fi
```

## Live endpoint

The viewer takes the full HTTP or HTTPS URL. The proposed Live path is `/preview.png`.

| Response | Meaning |
| --- | --- |
| `200 OK` with `Content-Type: image/png` | Display the PNG. An optional `ETag` lets the viewer skip downloading an unchanged image. |
| `304 Not Modified` | Keep displaying the image identified by the viewer's `If-None-Match` header. |
| `204 No Content` | Clear the image and show black until a new preview arrives. |

Live should send `Cache-Control: no-cache` so clients revalidate the current preview. Use a different `ETag` when the image changes. A 1920 × 1080 PNG is a suitable starting size for a 1080p display. The viewer accepts up to 12 MiB and 4096 × 2160 pixels total.

## Try it without Live

Serve a PNG from a directory with no other files you need to expose. Copy any PNG to `preview.png` in that directory, then run the server from there.

```sh
python3 -m http.server --bind 127.0.0.1 8080
```

Start the viewer in a second terminal with `http://127.0.0.1:8080/preview.png`. Replace the PNG to see it update. Stop the server to check that the last image stays visible.

The viewer can be exercised against a test server today. The Live renderer and endpoint are tracked in the [issue drafts](docs/issue-drafts.md).
