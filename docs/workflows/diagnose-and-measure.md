# Diagnose and measure

## Diagnose a display problem

1. Record the viewer and Live revisions, preview URL, response status, media type, and tag. Record what appeared on screen and which frame was last visible.
2. Check the HTTP response against the [contract](../design.md#preview-http-contract) before inspecting decoding, polling, and Tk behavior. Reproduce failures with a local response or a known PNG.
3. Fix the first boundary where the evidence diverges. For timing comparisons, keep image size, Pi model, network, and poll settings consistent. Re-run the reproduction and [relevant checks](implement.md#verify-a-change).

## Diagnose an agent-workflow problem

Start at [AGENTS.md](../../AGENTS.md) and follow the links the agent used. Fix the missing or conflicting instruction in its owning document.
