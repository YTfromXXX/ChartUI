# FIKU container rack on Apollo Graph — requirements as pasted (2026-12-21), reading and open questions

Status: **requirements only. Nothing is built.** The text below is the summary you pasted; the full requirements document was not attached, only this sentence.

## Pasted requirement (as received)
Run several headless or browser-based Unity instances in parallel on Docker containers; deliver them as multi-channel, low-latency streams like cable TV (CATV); and, with an AI "Thinking Mode" (reasoning model) working in parallel, optimise image quality and traffic, and switch seamlessly back to the default when a player intervenes. Build the container rack for FIKU on Apollo Graph.

## How I read it
- One container per FIKU (Luna and Lenia Fairy first), each running a Unity instance (headless or in a browser) that renders a channel.
- A viewer sees channels like a cable guide (channel list, switch channel, low delay).
- An optimiser (a reasoning model, run in parallel) adjusts quality and bandwidth per channel and per viewer.
- When a player intervenes (takes control), their session leaves the default channel and later returns to it without a visible break.
- Apollo Graph (GraphQL federation) is the single place that lists channels, container states and viewer sessions.

## What this would need (from my memory; not checked against current docs)
- Unity can be built for Linux and run without a window (batch mode) or as WebGL in a browser; real-time streaming of the rendered picture normally needs a GPU or software rendering and a streaming layer (WebRTC or HLS); Unity has a Render Streaming package for WebRTC. The licence terms for running many server instances need checking.
- Docker with GPU access (NVIDIA container runtime), an orchestrator for many containers, and a media server or WebRTC gateway for the channels.
- An Apollo router and subgraphs: channels, containers, sessions, optimiser decisions.
- The optimiser: any reasoning model, called by the operator with the operator's own key; the player keeps their own keys, as everywhere else here.

## Open questions
1. What does each channel show (a FIKU's view, a game, the remix album, the evening)?
2. How many channels and viewers at once, and what delay is acceptable?
3. Where does it run (your own machine, a cloud, which GPU)? This session's cloud container has no GPU and a limited network, so it cannot test any of this.
4. Is Unity already part of the project (licence, version, existing scenes)? I found none in this repository.
5. "Player intervention": which inputs, and what is the default they return to?
6. How do the two FIKU keys (Luna A, Lenia Fairy B) relate to the containers: one key per container, or one per viewer?

## What I can do without hardware
A paper design: the GraphQL schema (channel, container, session, intervention), the state machine for switching between the default and an intervened session, and a simulated rack (no video) that tests the switching rules. Not started.
