# FIKU container rack on Apollo Graph — requirements as pasted (2026-12-21), reading and open questions

Status: **requirements only. Nothing is built.** First only the summary sentence came; the full requirements and basic design document arrived later and is copied below (section "The pasted document").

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

## The pasted document (2026-12-21, copied in condensed form; the targets are the document's, not measured)
**1. Requirements**
- Functional: (a) multi-channel delivery, CATV style: several independent Unity (WebGL or headless rendering) instances run as Docker containers in parallel, each is a channel (Ch.1 to Ch.N); the viewer zaps channels in the browser without delay. (b) Seamless takeover: when nobody intervenes, an AI agent or an automatic demo play streams the picture; when a viewer triggers "Takeover / Use Client", control of that channel passes to the user at once, into a low-latency two-way mode. (c) AI Thinking Mode in a parallel pipeline: AI inference runs as asynchronous workers so it never blocks encoding and delivery; it does two things in parallel: dynamic traffic and quality control (QoS: from bandwidth, client performance and on-screen motion, set bitrate, resolution and frame rate per channel), and autonomous play and takeover assistance (play while nobody intervenes; predict and prefetch the state just before a takeover).
- Non-functional: glass-to-glass delay of 100 ms or less (WebRTC); fast container start and GPU sharing (NVIDIA Container Toolkit, GPU time slicing or MIG); traffic shaping: channels nobody watches drop frame rate and resolution and return to full quality at once when zapped to or predicted by the AI.

**2. Basic design**
- Layers: Client (Next.js / React `'use client'` components: WebRTC receiver, input capture, channel switcher); Edge and signaling (a WebRTC SFU such as LiveKit, Janus or Pion; an API gateway and state manager with Redis for channel state and control locks); Compute and rendering (Unity channel containers `unity-ch-01` to `unity-ch-N` with a virtual display (Xvfb or Wayland) and GPU, a Linux or WebGL build, hardware encoder NVENC); AI parallel control (the Thinking Mode engine: an orchestrator that reads video telemetry and network statistics and updates encoder settings (CRF, bitrate) and the in-game AI player).
- Containers: base image `nvidia/cudagl` or a light Linux; the Unity build runs in a headless Chromium with WebGL or WebGPU, or in native Vulkan or OpenGL mode. Zero-copy: the framebuffer goes straight from GPU memory to NVENC (H.264 or AV1). States: ACTIVE_PLAY (user in control): 60 fps, 1080p, high bitrate; WATCHING: 30 to 60 fps, 1080p, variable bitrate; STANDBY: 5 fps, 360p, minimum bitrate, container kept warm.
- Front end: subscribe to the Video Track of the watched channel only; prefetch key frames of neighbouring channels so zapping shows no black screen. Takeover: the client sends `REQUEST_TAKEOVER` over a WebRTC DataChannel to the gateway; a Redis distributed lock atomically moves control from `AI_DEFAULT` to `USER_<ID>`; the Unity Input System then takes the user's input and the autopilot is released.
- Three parallel lanes: Lane A (rendering, NVENC, WebRTC out) every 16.6 ms; Lane B (AI traffic and quality inference from packet loss, jitter and edge complexity) every 0.5 to 1 s, changing bitrate, GOP length and resolution scale; Lane C (AI behaviour and takeover prefetch: long-range prediction, autonomous play, the initial assist state for a takeover) asynchronous, event driven. The AI stays off the frame and input critical path.
- Docker Compose sketch: `sfu-gateway` (livekit/livekit-server, ports 7880, 7881/tcp, 50000-50100/udp, depends on redis), `redis` (redis:7-alpine), `unity-channel-1` (build `./docker/unity-node`, env `CHANNEL_ID=ch_01`, `DEFAULT_MODE=AI_AUTOPILOT`, `SFU_URL`, one NVIDIA GPU with `gpu` and `video` capabilities), `ai-thinking-orchestrator` (build `./docker/ai-orchestrator`, env `REDIS_URL`, `TARGET_CHANNELS=ch_01,ch_02,ch_03`).
- Trade-off noted by the document: rendering on the server in Docker and sending only video over WebRTC (cloud gaming style) gives the fastest zapping and easiest traffic control, independent of the viewer's device; AI reasoning that takes long goes to "bitrate control 0.5 to a few seconds ahead" and "autonomous play planning", never to the frame or input path.
- The document's own next-step choices: (1) concrete code (the `'use client'` WebRTC and takeover code, or the Dockerfile details); (2) AI model integration (telemetry collection, model API wiring); (3) channel count and infrastructure sizing (GPU and server layout for the expected channels and viewers).

## My notes on it
- Everything above is a design target. I have not verified any figure (100 ms, 60 fps, GPU sharing); the environment I run in has no GPU, so none of it can be tested here.
- The AI part again follows the key rule: the operator calls a model with the operator's own key; a player's key stays with the player.
- The FIKU part is not in the document: a natural fit is one channel per FIKU (Luna and Lenia Fairy), with the face-off page as the channel guide, and the takeover lock held by whoever has signed in as A or B. That is my suggestion, not yet agreed.
- Which of the three next steps to take first is yours to choose.

## Decisions (2026-12-21, later)
- **One container, one model slot, one CRN.** Each container carries exactly one virtual AI model slot (Lenia Fairy = `quoAI` or Luna = `sigAI`) together with one botanical CRN file and 2 to 8 selected APIs. Later, containers with different AI models and different CRN files will be built in parallel and behave differently, as part of research on computer use. The manifest and its checks are in `rack/` (`fikurack/1`, tests in `tests/backend/test_rack_manifest.py`); nothing runs yet.
- **Roles of the two repositories.** `YTfromXXX/ple-harness` is the canonical home of the Sonnet browser and acts as the **virtual front end**; `YTfromXXX/ChartUI` is the **virtual back end** (the Pop Pass server, the QPU and MENTE engines, the rack manifest). New front-end changes go to ple-harness only.
- **Apollo and the Pop Pass server tests: only what is needed, secured first.** A small contract (`sonnet-browser/contract/` in ple-harness): a snapshot of the two Pop Pass routes the browser uses, a GraphQL schema skeleton for the front end to talk to an Apollo layer, a table from schema fields to those routes, and the Pop Pass end-to-end test rewritten to start the ChartUI back end as a separate process (it needs `CHARTUI_PATH`). A real Apollo server, resolvers and federation are NOT built; that comes after the UpDoll beta.
- Computer-use safety rules for a container (design): the network is limited to the selected APIs' hosts; no credentials in the image; a person can take over at any time; every step is written to a hash-chained log; limits on cpu, memory, steps and time; nothing the agent reads is treated as an instruction.
- UpDoll wig contest entry format and the news providers wait until the UpDoll beta is finished.
