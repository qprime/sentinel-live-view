# Viewer invariants

| Guarantee | Where to verify it |
| --- | --- |
| Live owns preview geometry. The viewer consumes an image and has no job approval or machine control path. | [Design](../design.md) |
| A decoded PNG replaces the frame. A conditional `304` or failed poll preserves the frame and tag. A `204` explicitly clears both. | [HTTP contract](../design.md#preview-http-contract) and [tests](../../tests/test_viewer.py) |
| One poll runs at a time. Fetch and decode run on the worker, and Tk operations run on the event loop. | [Viewer entry point](../design.md#viewer-entry-point) and [implementation](../../viewer.py) |
| The displayed image fits the viewport and preserves aspect ratio. | [Viewer entry point](../design.md#viewer-entry-point) and [tests](../../tests/test_viewer.py) |
