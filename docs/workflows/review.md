# Review and close out a change

1. Read the request, diff, [design](../design.md), and applicable [invariants](../invariants/README.md). Check Python changes against the [convention](../../conventions/python.md).
2. Trace normal and failure paths through the changed boundary. Confirm a valid preview reaches the display, clear stays distinct from failure, and Tk work stays on the event loop.
3. Report actionable findings with the location, evidence, and consequence. Recheck fixes using the [verification workflow](implement.md#verify-a-change).
4. Summarize what changed, which checks ran, and which integration or hardware checks remain. Link evidence when closing a tracked issue and stage only task-related changes.
