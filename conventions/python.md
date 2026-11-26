# Python convention

Use the shared [QPrime Python coding convention](https://github.com/qprime/sentinel-live/blob/a85416b56a6b5122d446fcb691bd030b2c80fa9c/conventions/python.md#qprime-python-coding-convention). This repository's project-specific rules apply to the viewer.

- Target Python 3.11 and newer. Keep dependency and check configuration in [pyproject.toml](../pyproject.toml).
- Keep HTTP and PNG decoding on the polling worker. Create and update Tk objects on the Tk event loop.
- Represent a replacement, an explicit clear, and an unchanged preview as distinct outcomes. Report transport or decode failures through the module logger and keep the last valid frame visible.
- Keep viewport dimensions in pixels. Live owns millimeter coordinates, work zero, and the rendered geometry.
- Use a local HTTP server and a simulated Tk event loop for automated checks. Importing the viewer must work without a graphical session.

Run the [verification checks](../docs/workflows/implement.md#verify-a-change) before pushing a Python change.
