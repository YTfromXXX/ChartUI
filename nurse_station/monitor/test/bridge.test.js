import test from "node:test";
import assert from "node:assert";
import * as b from "../monitor_bridge.js";

const FRAME = {};
const cfg = { allowedOrigins: ["https://sig2.online", "https://cure-api.com"], frameWindow: FRAME, allowedHosts: ["sig2.online", "cure-api.com"] };
const ev = (data, origin = "https://sig2.online", source = FRAME) => ({ origin, source, data });
const msg = (type, payload) => ({ v: 1, type, payload });

test("iframe attributes are sandboxed to scripts only, with no permissions and no referrer", () => {
  const a = b.iframeAttrs("https://sig2.online/monitor", cfg);
  assert.strictEqual(a.sandbox, "allow-scripts"); assert.strictEqual(a.allow, ""); assert.strictEqual(a.referrerpolicy, "no-referrer");
  assert.ok(b.sandboxIsSafe(a.sandbox));
  assert.strictEqual(b.iframeAttrs("/monitor/dock", cfg).src, "/monitor/dock");
  for (const bad of ["http://sig2.online/x", "https://evil.com/x", "https://sig2.online.evil.com/", "https://user:pw@sig2.online/", "//evil.com/x", "/a/../b", "/a\\b", "javascript:alert(1)", "data:text/html,x", "", "x".repeat(301), 5, null])
    assert.throws(() => b.iframeAttrs(bad, cfg), /bad_src/);
});

test("sandbox attribute checker refuses same-origin, navigation, popups and anything extra", () => {
  assert.ok(b.sandboxIsSafe("allow-scripts")); assert.ok(b.sandboxIsSafe("  allow-scripts "));
  for (const bad of ["", "allow-scripts allow-same-origin", "allow-same-origin", "allow-scripts allow-popups", "allow-scripts allow-top-navigation", "allow-scripts allow-modals", "allow-scripts allow-forms", "allow-scripts allow-downloads", "allow-scripts allow-unknown", null, 5])
    assert.ok(!b.sandboxIsSafe(bad), String(bad));
  assert.ok(b.FORBIDDEN_SANDBOX.includes("allow-same-origin") && !b.SAFE_SANDBOX.includes("allow-same-origin"));
});

test("good messages are accepted, as objects or as JSON strings", () => {
  assert.deepStrictEqual(b.acceptMessage(ev(msg("door.state", { channelId: 17, doorState: "NO_ENTRY" })), cfg), { ok: true, type: "door.state", payload: { channelId: 17, doorState: "NO_ENTRY" } });
  assert.ok(b.acceptMessage(ev(JSON.stringify(msg("monitor.state", { state: "ready" }))), cfg).ok);
  assert.ok(b.acceptMessage(ev(msg("fairy.cue", { text: "BEAT 3" })), cfg).ok);
  assert.ok(b.acceptMessage(ev(msg("plan.show", { steps: ["zap 1", "compile socket0", "sync 98"] })), cfg).ok);
});

test("wrong origin, wrong source and oversize messages are refused", () => {
  const m = msg("monitor.state", { state: "ready" });
  assert.strictEqual(b.acceptMessage(ev(m, "https://evil.com"), cfg).reason, "origin_not_allowed");
  assert.strictEqual(b.acceptMessage(ev(m, "https://sig2.online.evil.com"), cfg).reason, "origin_not_allowed");
  assert.strictEqual(b.acceptMessage(ev(m, "null"), cfg).reason, "origin_not_allowed");
  assert.strictEqual(b.acceptMessage(ev(m, "https://sig2.online", {}), cfg).reason, "source_not_the_monitor_frame");
  assert.strictEqual(b.acceptMessage({ origin: "https://sig2.online", data: m }, cfg).reason, "source_not_the_monitor_frame");
  assert.strictEqual(b.acceptMessage(ev(m), { ...cfg, frameWindow: undefined }).reason, "source_not_the_monitor_frame");
  assert.strictEqual(b.acceptMessage(ev("x".repeat(b.MAX_MESSAGE_CHARS + 1)), cfg).reason, "too_large");
  assert.strictEqual(b.acceptMessage(ev(msg("fairy.cue", { text: "x".repeat(10000) })), cfg).reason, "too_large");
  assert.strictEqual(b.acceptMessage(null, cfg).reason, "origin_not_allowed");
});

test("envelopes and payloads are checked strictly", () => {
  const cases = [
    [null, "bad_envelope"], [[], "bad_envelope"], [5, "bad_envelope"], ["not json", "not_json"], [{ v: 2, type: "monitor.state", payload: { state: "ready" } }, "bad_envelope"],
    [{ v: 1, type: "monitor.state", payload: { state: "ready" }, extra: 1 }, "bad_envelope"], [msg("__proto__", {}), "unknown_type"], [msg("toString", {}), "unknown_type"], [msg("run.command", { cmd: "rm" }), "unknown_type"],
    [msg("monitor.state", { state: "exploding" }), "bad_payload"], [msg("monitor.state", { state: "ready", x: 1 }), "bad_payload"], [msg("monitor.state", null), "bad_payload"], [msg("monitor.state", []), "bad_payload"],
    [msg("door.state", { channelId: 0, doorState: "AVAILABLE" }), "bad_payload"], [msg("door.state", { channelId: 20, doorState: "AVAILABLE" }), "bad_payload"], [msg("door.state", { channelId: 1.5, doorState: "AVAILABLE" }), "bad_payload"],
    [msg("door.state", { channelId: "1", doorState: "AVAILABLE" }), "bad_payload"], [msg("door.state", { channelId: 1, doorState: "OPEN" }), "bad_payload"],
    [msg("fairy.cue", { text: "<img onerror=x>" }), "bad_payload"], [msg("fairy.cue", { text: "" }), "bad_payload"], [msg("fairy.cue", { text: "x".repeat(41) }), "bad_payload"],
    [msg("plan.show", { steps: ["rm -rf /"] }), "bad_payload"], [msg("plan.show", { steps: ["zap 1; rm x"] }), "bad_payload"], [msg("plan.show", { steps: [] }), "bad_payload"],
    [msg("plan.show", { steps: new Array(51).fill("zap 1") }), "bad_payload"], [msg("plan.show", { steps: [5] }), "bad_payload"],
  ];
  for (const [data, reason] of cases) assert.strictEqual(b.acceptMessage(ev(data), cfg).reason, reason, JSON.stringify(data).slice(0, 80));
});

test("events for the fairy come only from accepted messages", () => {
  const ok = (type, payload) => b.acceptMessage(ev(msg(type, payload)), cfg);
  assert.strictEqual(b.eventFor(ok("monitor.state", { state: "blocked" })), "blocked");
  assert.strictEqual(b.eventFor(ok("door.state", { channelId: 17, doorState: "NO_ENTRY" })), "blocked");
  assert.strictEqual(b.eventFor(ok("door.state", { channelId: 2, doorState: "AVAILABLE" })), "ready");
  assert.strictEqual(b.eventFor(ok("door.state", { channelId: 5, doorState: "ZZZ" })), "idle");
  assert.strictEqual(b.eventFor(ok("plan.show", { steps: ["zap 1"] })), "point");
  assert.strictEqual(b.eventFor({ ok: false, reason: "x" }), null);
});

test("the bridge has no DOM, network or eval", async () => {
  const { readFileSync } = await import("node:fs");
  const src = readFileSync(new URL("../monitor_bridge.js", import.meta.url), "utf8").split("\n").filter((l) => !/^\s*(\/\/|\/\*|\*)/.test(l)).join("\n");
  for (const bad of ["document.", "innerHTML", "eval(", "new Function", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "window."]) assert.ok(!src.includes(bad), bad);
});
