# Repository instructions

## Authority

- Follow the user's requirements and the repository's documented design. Start with the [README](README.md) for scope and setup.
- Read the relevant [design](docs/design.md) and [invariants](docs/invariants/README.md) before changing behavior. Use the [Python convention](conventions/python.md) for code and the [Markdown convention](conventions/markdown.md) for documents.

## Implementation

- Make the smallest complete change through the normal entry point. Check both sides of the handoff before changing the [preview contract](docs/design.md#preview-http-contract).
- Update the owning design or invariant when the change affects a handoff or operator-visible behavior.
- Verify with local HTTP responses and a simulated display. Use the Pi and monitor for hardware acceptance.

## Development workflows

- [Design and specify a change](docs/workflows/specify.md)
- [Implement a change](docs/workflows/implement.md)
- [Build and verify](docs/workflows/implement.md#verify-a-change)
- [Diagnose a problem](docs/workflows/diagnose-and-measure.md)
- [Review and close out a change](docs/workflows/review.md)

## Repository workflow

- Work directly on `main` and push completed, verified changes there.
- Use a separate branch, worktree, or pull request when requested by the project owner.
