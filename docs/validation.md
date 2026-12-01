# Kiosk validation

## Fullscreen preview on Raspberry Pi

Bring up the dedicated shop monitor with a Pi running the Python viewer. It should show the current Sentinel Live preview without keyboard or mouse interaction after boot.

- [ ] On the target Pi and monitor, confirm a PNG fills the screen as far as its aspect ratio allows.
- [ ] Publish a second image and confirm the display updates within a few seconds.
- [ ] Clear the active preview and confirm the display goes black. Publish another image and confirm it comes back.
- [ ] Interrupt the network and confirm the viewer retains the last image and resumes polling on recovery.
- [ ] Reboot the Pi and confirm the viewer starts automatically.
- [ ] Repeat the display and clear checks against the Live endpoint once it is available.
