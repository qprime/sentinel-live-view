import sys
from collections import deque
from concurrent.futures import Future
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from threading import Thread
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call

import PIL
import pytest
from PIL import Image, UnidentifiedImageError

import viewer


def test_preview_http_contract() -> None:
    buffer = BytesIO()
    Image.new("RGB", (30, 20), "red").save(buffer, format="PNG")
    requests: list[str | None] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            requests.append(self.headers.get("If-None-Match"))
            if self.path == "/clear":
                self.send_response(204)
                self.end_headers()
                return
            if self.headers.get("If-None-Match") == '"red"':
                self.send_response(304)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("ETag", '"red"')
            self.end_headers()
            self.wfile.write(b"invalid PNG" if self.path == "/invalid" else buffer.getvalue())

        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        base_url = f"http://127.0.0.1:{server.server_port}"
        try:
            update = viewer.fetch_preview(f"{base_url}/preview.png", None)
            assert update is not None
            assert update.image is not None
            assert update.image.getpixel((0, 0)) == (255, 0, 0)
            assert update.etag == '"red"'
            assert viewer.fetch_preview(f"{base_url}/preview.png", update.etag) is None
            assert viewer.fetch_preview(f"{base_url}/clear", update.etag) == viewer.PreviewUpdate(
                image=None, etag=None
            )
            with pytest.raises(UnidentifiedImageError):
                viewer.fetch_preview(f"{base_url}/invalid", None)
        finally:
            server.shutdown()
            thread.join()

    assert requests == [None, '"red"', '"red"', None]


def simulate_viewer(
    monkeypatch: pytest.MonkeyPatch,
    outcomes: list[viewer.PreviewUpdate | OSError | None],
    monitor: viewer.MonitorConfig | None = None,
) -> tuple[Mock, Mock, Mock]:
    fetch = Mock(side_effect=outcomes)
    monkeypatch.setattr(viewer, "fetch_preview", fetch)

    root, display = Mock(), Mock()
    root.winfo_screenwidth.return_value = display.winfo_width.return_value = 300
    root.winfo_screenheight.return_value = display.winfo_height.return_value = 100
    tk = SimpleNamespace(Tk=Mock(return_value=root), Label=Mock(return_value=display))
    monkeypatch.setitem(sys.modules, "tkinter", tk)

    photo_image = Mock(side_effect=["red-frame", "blue-frame"])
    monkeypatch.setattr(PIL, "ImageTk", SimpleNamespace(PhotoImage=photo_image), raising=False)

    def submit(function, *args):
        future = Future()
        try:
            future.set_result(function(*args))
        except OSError as error:
            future.set_exception(error)
        return future

    executor = MagicMock()
    executor.__enter__.return_value.submit.side_effect = submit
    monkeypatch.setattr(viewer, "ThreadPoolExecutor", Mock(return_value=executor))

    callbacks = deque()
    root.after_idle.side_effect = callbacks.append
    root.after.side_effect = lambda _delay, callback, *args: callbacks.append(
        partial(callback, *args)
    )

    def mainloop() -> None:
        for _ in range(2 * len(outcomes)):
            callbacks.popleft()()

    root.mainloop.side_effect = mainloop
    url = "http://localhost/preview.png"
    viewer.run(url, 2000, monitor)
    return fetch, display, photo_image


def test_poll_replaces_clears_and_preserves_the_display(monkeypatch: pytest.MonkeyPatch) -> None:
    red = viewer.PreviewUpdate(Image.new("RGB", (30, 20), "red"), '"red"')
    blue = viewer.PreviewUpdate(Image.new("RGB", (30, 20), "blue"), '"blue"')
    outcomes: list[viewer.PreviewUpdate | OSError | None] = [
        red,
        None,
        OSError("network offline"),
        viewer.PreviewUpdate(None, None),
        blue,
    ]
    fetch, display, photo_image = simulate_viewer(monkeypatch, outcomes)

    assert display.configure.call_args_list == [
        call(image="red-frame"),
        call(image=""),
        call(image="blue-frame"),
    ]
    assert [image.args[0].size for image in photo_image.call_args_list] == [(150, 100), (150, 100)]
    url = "http://localhost/preview.png"
    assert fetch.call_args_list == [
        call(url, None),
        call(url, '"red"'),
        call(url, '"red"'),
        call(url, '"red"'),
        call(url, None),
    ]


def test_monitor_power_tracks_confirmed_clears_and_preview_return(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = viewer.PreviewUpdate(Image.new("RGB", (30, 20), "red"), '"red"')
    cleared = viewer.PreviewUpdate(None, None)
    outcomes: list[viewer.PreviewUpdate | OSError | None] = [
        image,
        None,
        cleared,
        cleared,
        OSError("network offline"),
        cleared,
        cleared,
        OSError("network offline"),
        image,
        None,
    ]
    power = Mock(return_value=True)
    monotonic = Mock(side_effect=[10, 15, 25, 30])
    events = Mock()
    events.attach_mock(monotonic, "monotonic")
    events.attach_mock(power, "power")
    monkeypatch.setattr(viewer, "set_monitor_power", power)
    monkeypatch.setattr(viewer, "monotonic", monotonic)
    simulate_viewer(monkeypatch, outcomes, viewer.MonitorConfig("HDMI-A-1", 15))

    assert events.mock_calls == [
        call.power("HDMI-A-1", awake=True),
        call.monotonic(),
        call.monotonic(),
        call.monotonic(),
        call.power("HDMI-A-1", awake=False),
        call.monotonic(),
        call.power("HDMI-A-1", awake=True),
    ]


def test_manual_monitor_power_reports_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    command = Mock(return_value=SimpleNamespace(returncode=0, stderr="ERROR: missing output"))
    monkeypatch.setattr(viewer.subprocess, "run", command)
    monkeypatch.setattr(
        sys, "argv", ["viewer.py", "--monitor-output", "HDMI-A-1", "--monitor-power", "sleep"]
    )

    with pytest.raises(SystemExit) as exit_error:
        viewer.main()

    assert exit_error.value.code == 1
    assert command.call_args.args == (["wlopm", "--off", "HDMI-A-1"],)
