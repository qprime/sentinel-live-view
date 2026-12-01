# Sentinel Live View

A fullscreen PNG viewer for CNC layout previews. It polls an HTTP endpoint, fits the image to the display, and goes black when the endpoint clears the preview. It can put a kiosk monitor into standby after a clear and wake it when an image returns.

## Try it locally

The fullscreen demo needs Python 3.11 or newer, Tk, Pillow, and a graphical session. On Raspberry Pi OS, install Tk and Pillow with `sudo apt install python3-tk python3-pil.imagetk`. On other systems, install Tk for your Python and use the [development environment](#development) to install Pillow. Use the same interpreter in both terminals.

```sh
mkdir -p demo
python3 -c 'from PIL import Image; Image.new("RGB", (640, 360), "steelblue").save("demo/preview.png")'
python3 -m http.server --bind 127.0.0.1 --directory demo 8080
```

```sh
python3 viewer.py http://127.0.0.1:8080/preview.png
```

Generate the PNG again with a different color to see it update. Stop the server to see the viewer retain the last frame. Press Escape to exit. The automated tests also exercise an explicit HTTP clear.

For source review, start with [viewer.py](viewer.py), the [HTTP contract](docs/design.md#preview-http-contract), and the [tests](tests/test_viewer.py). The tests use loopback HTTP and a simulated display.

## Run on Raspberry Pi OS

Use Raspberry Pi OS with Python 3.11 or newer. Install Tk and Pillow, then run the viewer from a graphical session. Use the actual URL of the Live preview endpoint in place of the example. Press Escape to exit.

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

### Monitor sleep and wake

On labwc, install `wlopm` and run it in the kiosk session to see the output name. Add the output and delay to the viewer's startup command. The example uses the output name `HDMI-A-1` and a 30-second delay.

```sh
/usr/bin/python3 viewer.py http://live-host:8080/preview.png \
    --monitor-output HDMI-A-1 --sleep-after-clear 30
```

Live's clear makes the screen black immediately. Standby starts on the first successful poll that still reports a clear after the delay. The viewer keeps polling and wakes the monitor when an image returns. Omit `--sleep-after-clear` to leave automatic standby disabled.

To command sleep or wake explicitly, run one of these in the kiosk session. Over SSH, use the kiosk login and set its `XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY` so the command reaches the running session.

```sh
/usr/bin/python3 viewer.py --monitor-output HDMI-A-1 --monitor-power sleep
/usr/bin/python3 viewer.py --monitor-output HDMI-A-1 --monitor-power wake
```

An explicit command changes HDMI power immediately. The viewer still manages the next automatic transition based on Live's preview state. The commands work from the same graphical session even while HDMI is in standby.

## Live endpoint

The viewer takes the full HTTP or HTTPS URL. The planned built-in Sentinel Live publisher uses `/preview.png`. You can run the viewer today with any endpoint that follows the contract. A 1920 × 1080 PNG is a suitable starting size for a 1080p display. See the [preview HTTP contract](docs/design.md#preview-http-contract) for response behavior and limits.

## Development

Start with the [repository instructions](AGENTS.md), [design](docs/design.md), and [invariants](docs/invariants/README.md). Create a Python 3.11+ development environment from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install ".[dev]"
```

Run the [verification commands](docs/workflows/implement.md#verify-a-change) before pushing a change.

## Copyright

All rights reserved. This repository is shared for portfolio review. See [COPYRIGHT](COPYRIGHT).
