"""Display the current Sentinel Live preview on a dedicated monitor."""

from __future__ import annotations

import argparse
import logging
import subprocess
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from http import HTTPStatus
from http.client import HTTPException, HTTPResponse
from io import BytesIO
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 4096 * 2160
REQUEST_TIMEOUT_SECONDS = 5
MONITOR_COMMAND_TIMEOUT_SECONDS = 3
DEFAULT_POLL_INTERVAL_SECONDS = 2
WORKER_CHECK_INTERVAL_MS = 50

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PreviewUpdate:
    image: Image.Image | None
    etag: str | None


@dataclass(frozen=True)
class MonitorConfig:
    output: str
    sleep_after_clear: int | None = None


def set_monitor_power(output: str, *, awake: bool) -> bool:
    option = "--on" if awake else "--off"
    try:
        command = subprocess.run(
            ["wlopm", option, output],
            timeout=MONITOR_COMMAND_TIMEOUT_SECONDS,
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        _logger.warning("Could not set monitor %s %s: %s", output, option, error)
        return False
    # wlopm can report a missing output or failed operation with exit status zero.
    if command.returncode or command.stderr:
        _logger.warning(
            "Could not set monitor %s %s: %s",
            output,
            option,
            command.stderr.strip() or f"exit status {command.returncode}",
        )
        return False
    return True


def fetch_preview(url: str, etag: str | None) -> PreviewUpdate | None:
    """Return an update to display or clear, or None if the preview is unchanged."""
    headers = {"Accept": "image/png", "Cache-Control": "no-cache"}
    if etag:
        headers["If-None-Match"] = etag
    try:
        response: HTTPResponse = urlopen(
            Request(url, headers=headers), timeout=REQUEST_TIMEOUT_SECONDS
        )
    except HTTPError as error:
        error.close()
        if error.code == HTTPStatus.NOT_MODIFIED and etag:
            return None
        raise

    with response:
        if response.status == HTTPStatus.NO_CONTENT:
            return PreviewUpdate(image=None, etag=None)
        if response.status != HTTPStatus.OK:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        if response.headers.get_content_type() != "image/png":
            raise ValueError("Preview response must be image/png")
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("Preview exceeds the 12 MiB download limit")
        with Image.open(BytesIO(body), formats=("PNG",)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("Preview exceeds the image size limit")
            image.load()
            return PreviewUpdate(image, response.headers.get("ETag"))


def fit_preview(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = min(width / image.width, height / image.height)
    size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    return image.resize(size, Image.Resampling.BILINEAR) if size != image.size else image


def run(url: str, interval_ms: int, monitor: MonitorConfig | None = None) -> None:
    import tkinter as tk

    from PIL import ImageTk

    root = tk.Tk()
    root.title("Sentinel Live View")
    root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
    root.attributes("-fullscreen", True)
    display = tk.Label(
        root,
        background="black",
        cursor="none",
        borderwidth=0,
        highlightthickness=0,
        padx=0,
        pady=0,
    )
    display.pack(fill="both", expand=True)
    root.bind("<Escape>", lambda _event: root.destroy())

    current = PreviewUpdate(image=None, etag=None)
    last_error: str | None = None
    displayed_image: ImageTk.PhotoImage | None = None
    clear_since: float | None = None
    standby_sent = False
    wake_pending = True

    def poll_preview(etag: str | None) -> PreviewUpdate | None:
        nonlocal clear_since, standby_sent, wake_pending
        result = fetch_preview(url, etag)
        if monitor is None:
            return result

        if result is not None and result.image is None:
            wake_pending = True
            now = monotonic()
            if clear_since is None:
                clear_since = now
            delay = monitor.sleep_after_clear
            if delay is not None and not standby_sent and now - clear_since >= delay:
                standby_sent = set_monitor_power(monitor.output, awake=False)
        else:
            clear_since = None
            standby_sent = False
            if wake_pending:
                # A 304 can retry a wake that failed after accepting the frame.
                wake_pending = not set_monitor_power(monitor.output, awake=True)
        return result

    def redraw(_event: tk.Event[tk.Misc] | None = None) -> None:
        nonlocal displayed_image
        width, height = display.winfo_width(), display.winfo_height()
        if current.image is None:
            display.configure(image="")
            displayed_image = None
        elif width > 1 and height > 1:
            fitted = fit_preview(current.image, width, height)
            displayed_image = ImageTk.PhotoImage(fitted, master=root)
            display.configure(image=str(displayed_image))

    display.bind("<Configure>", redraw)
    with ThreadPoolExecutor(max_workers=1) as executor:

        def poll() -> None:
            future = executor.submit(poll_preview, current.etag)
            root.after(WORKER_CHECK_INTERVAL_MS, finish_poll, future)

        def finish_poll(future: Future[PreviewUpdate | None]) -> None:
            nonlocal current, last_error
            if not future.done():
                root.after(WORKER_CHECK_INTERVAL_MS, finish_poll, future)
                return
            try:
                result = future.result()
            except (
                OSError,
                HTTPException,
                ValueError,
                SyntaxError,
                Image.DecompressionBombError,
            ) as error:
                if str(error) != last_error:
                    _logger.warning("Could not refresh preview: %s", error)
                    last_error = str(error)
            else:
                last_error = None
                if result is not None:
                    current = result
                    redraw()
            root.after(interval_ms, poll)

        root.after_idle(poll)
        root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Full HTTP or HTTPS URL of the Live preview")
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_POLL_INTERVAL_SECONDS,
        help="Poll interval in seconds (default: %(default)s)",
    )
    parser.add_argument("--monitor-output", help="Wayland output name (for example, HDMI-A-1)")
    parser.add_argument(
        "--sleep-after-clear",
        type=int,
        metavar="SECONDS",
        help="Put the monitor in standby after a confirmed clear and this delay",
    )
    parser.add_argument("--monitor-power", choices=("sleep", "wake"), help="Set monitor power")
    args = parser.parse_args()
    output = args.monitor_output
    if output is not None and (not output.strip() or output.startswith("*")):
        parser.error("--monitor-output requires one named output")
    if args.monitor_power is not None:
        if output is None or args.url is not None or args.sleep_after_clear is not None:
            parser.error("--monitor-power requires --monitor-output and runs without a preview URL")
        if not set_monitor_power(output, awake=args.monitor_power == "wake"):
            raise SystemExit(1)
        return
    if args.sleep_after_clear is not None and (output is None or args.sleep_after_clear < 0):
        parser.error("--sleep-after-clear requires --monitor-output and a non-negative delay")
    if args.url is None:
        parser.error("provide a valid HTTP or HTTPS preview URL")
    try:
        url = urlsplit(args.url)
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError
    except ValueError:
        parser.error("provide a valid HTTP or HTTPS preview URL")
    if args.interval < 1:
        parser.error("--interval must be at least one second")
    monitor = MonitorConfig(output, args.sleep_after_clear) if output is not None else None
    run(args.url, args.interval * 1000, monitor)


if __name__ == "__main__":
    main()
