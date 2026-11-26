# Implement a change

1. Locate the entry point and the affected boundary in the [design](../design.md). Read the [invariants](../invariants/README.md) and [Python convention](../../conventions/python.md).
2. Make the change through the normal entry point. Reuse the local HTTP and display fixtures when checking changes to polling or rendering.
3. Update the owning documentation for changed interfaces or behavior. Verify the change and [review the diff](review.md).

## Verify a change

Follow the [development setup](../../README.md#development) and run the same checks as [CI](../../.github/workflows/verify.yml).

```sh
python -m ruff check .
python -m ruff format --check .
python -m mypy viewer.py
python -m pytest
git diff --check
```

The test suite uses a loopback HTTP server and simulated display. Check changed documentation links and commands. Use the [Pi bring-up checklist](https://github.com/qprime/sentinel-live-view/issues/1) for fullscreen, startup, and shop-network acceptance. Record which checks ran.
