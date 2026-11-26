"""Display the current Sentinel Live preview on a dedicated monitor."""

import argparse
import logging
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.client import HTTPException
from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 4096 * 2160


def fetch_preview(url, etag):
    """Return the new image and tag, or None if the preview is unchanged."""
    headers = {"Accept": "image/png", "Cache-Control": "no-cache"}
    if etag:
        headers["If-None-Match"] = etag
    try:
        response = urlopen(Request(url, headers=headers), timeout=5)
    except HTTPError as error:
        error.close()
        if error.code == HTTPStatus.NOT_MODIFIED and etag:
            return None
        raise

    with response:
        if response.status == HTTPStatus.NO_CONTENT:
            return None, None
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
            return image, response.headers.get("ETag")


def fit_preview(image, width, height):
    scale = min(width / image.width, height / image.height)
    size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    return image.resize(size, Image.Resampling.BILINEAR) if size != image.size else image


def run(url, interval_ms):
    import tkinter as tk
    from PIL import ImageTk

    root = tk.Tk()
    root.title("Sentinel Live View")
    root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
    root.attributes("-fullscreen", True)
    display = tk.Label(
        root, background="black", cursor="none", borderwidth=0,
        highlightthickness=0, padx=0, pady=0,
    )
    display.pack(fill="both", expand=True)
    root.bind("<Escape>", lambda _event: root.destroy())

    etag = last_error = preview = displayed_image = None

    def redraw(_event=None):
        nonlocal displayed_image
        width, height = display.winfo_width(), display.winfo_height()
        if preview is None:
            display.configure(image="")
            displayed_image = None
        elif width > 1 and height > 1:
            fitted = fit_preview(preview, width, height)
            displayed_image = ImageTk.PhotoImage(fitted, master=root)
            display.configure(image=displayed_image)

    display.bind("<Configure>", redraw)
    with ThreadPoolExecutor(max_workers=1) as executor:
        def poll():
            future = executor.submit(fetch_preview, url, etag)
            root.after(50, finish_poll, future)

        def finish_poll(future):
            nonlocal etag, last_error, displayed_image
            if not future.done():
                root.after(50, finish_poll, future)
                return
            try:
                result = future.result()
            except (OSError, HTTPException, ValueError, SyntaxError,
                    Image.DecompressionBombError) as error:
                if str(error) != last_error:
                    logging.warning("Could not refresh preview: %s", error)
                    last_error = str(error)
            else:
                last_error = None
                if result is not None:
                    preview, etag = result
                    redraw()
            root.after(interval_ms, poll)

        root.after_idle(poll)
        root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Full HTTP or HTTPS URL of the Live preview")
    parser.add_argument("--interval", type=int, default=2, help="Poll interval in seconds (default: 2)")
    args = parser.parse_args()
    try:
        url = urlsplit(args.url)
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError
    except ValueError:
        parser.error("provide a valid HTTP or HTTPS preview URL")
    if args.interval < 1:
        parser.error("--interval must be at least one second")
    run(args.url, args.interval * 1000)


if __name__ == "__main__":
    main()
