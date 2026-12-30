// Safe plumbing between the assistant panel (left) and the iframe monitor (Pop Pass pages, plan viewer). Pure functions: no DOM, no network, no eval.
const MAX_MESSAGE_CHARS = 8192;
const MAX_PLAN_STEPS = 50;
const SAFE_SANDBOX = ["allow-scripts"];                       // never together with allow-same-origin; no popups, modals, top navigation, downloads, forms
const FORBIDDEN_SANDBOX = ["allow-same-origin", "allow-top-navigation", "allow-top-navigation-by-user-activation", "allow-popups", "allow-popups-to-escape-sandbox", "allow-modals", "allow-forms", "allow-downloads", "allow-pointer-lock", "allow-presentation", "allow-orientation-lock"];
const DOOR_STATES = ["AVAILABLE", "NO_ENTRY", "DO_NOT_DISTURB", "ZZZ"];
const MONITOR_STATES = ["loading", "ready", "blocked", "error", "provisional"];
const COMMAND = /^(?:zap|compile|deploy|morph|sync|emerge)(?: [A-Za-z0-9_.-]{1,40}){0,3}$/;

/** iframe attributes for the monitor. src must be https on an allowed host (or a same-site path); anything else throws. */
function iframeAttrs(src, cfg) {
  if (typeof src !== "string" || src.length > 300) throw new Error("bad_src");
  if (src.startsWith("/") && !src.startsWith("//") && !src.includes("\\") && !src.includes("..")) { /* same-site path */ }
  else {
    let u; try { u = new URL(src); } catch { throw new Error("bad_src"); }
    if (u.protocol !== "https:" || u.username || u.password || !cfg.allowedHosts.includes(u.hostname)) throw new Error("bad_src");
  }
  return { src, sandbox: SAFE_SANDBOX.join(" "), referrerpolicy: "no-referrer", allow: "", loading: "lazy", title: "Monitor (DEMO / PROVISIONAL)", "data-frame": "gemBlue" };
}

/** True only for a sandbox attribute that is exactly the safe set. */
function sandboxIsSafe(value) {
  if (typeof value !== "string") return false;
  const t = value.trim().split(/\s+/).filter(Boolean);
  return t.length === SAFE_SANDBOX.length && t.every((x) => SAFE_SANDBOX.includes(x)) && !t.some((x) => FORBIDDEN_SANDBOX.includes(x));
}

const isInt = (v) => Number.isInteger(v);
const SCHEMAS = {
  "door.state": (p) => isInt(p.channelId) && p.channelId >= 1 && p.channelId <= 19 && DOOR_STATES.includes(p.doorState) && Object.keys(p).length === 2,
  "monitor.state": (p) => MONITOR_STATES.includes(p.state) && Object.keys(p).length === 1,
  "fairy.cue": (p) => typeof p.text === "string" && p.text.length >= 1 && p.text.length <= 40 && !/[<>]/.test(p.text) && Object.keys(p).length === 1,
  "plan.show": (p) => Array.isArray(p.steps) && p.steps.length >= 1 && p.steps.length <= MAX_PLAN_STEPS && p.steps.every((s) => typeof s === "string" && COMMAND.test(s)) && Object.keys(p).length === 1,
};

/**
 * Accept a postMessage from the monitor iframe or refuse it with a fixed reason.
 * event: {origin, source, data}; cfg: {allowedOrigins: [...exact origins], frameWindow: the iframe's contentWindow}.
 * The result carries data only; nothing in it is ever executed. Rendering is the caller's job and must use textContent, never innerHTML.
 */
function acceptMessage(event, cfg) {
  if (!event || typeof event.origin !== "string" || !cfg.allowedOrigins.includes(event.origin)) return { ok: false, reason: "origin_not_allowed" };
  if (cfg.frameWindow === undefined || event.source !== cfg.frameWindow) return { ok: false, reason: "source_not_the_monitor_frame" };
  let msg = event.data;
  if (typeof msg === "string") {
    if (msg.length > MAX_MESSAGE_CHARS) return { ok: false, reason: "too_large" };
    try { msg = JSON.parse(msg); } catch { return { ok: false, reason: "not_json" }; }
  } else if (JSON.stringify(msg === undefined ? null : msg).length > MAX_MESSAGE_CHARS) return { ok: false, reason: "too_large" };
  if (msg === null || typeof msg !== "object" || Array.isArray(msg) || Object.keys(msg).length !== 3 || msg.v !== 1) return { ok: false, reason: "bad_envelope" };
  if (typeof msg.type !== "string" || !Object.prototype.hasOwnProperty.call(SCHEMAS, msg.type)) return { ok: false, reason: "unknown_type" };
  if (msg.payload === null || typeof msg.payload !== "object" || Array.isArray(msg.payload) || !SCHEMAS[msg.type](msg.payload)) return { ok: false, reason: "bad_payload" };
  return { ok: true, type: msg.type, payload: msg.payload };
}

/** The humanoid event the fairy should play for an accepted message (names from unity/humanoid_spec.json). */
function eventFor(result) {
  if (!result.ok) return null;
  if (result.type === "monitor.state") return result.payload.state;
  if (result.type === "door.state") return result.payload.doorState === "NO_ENTRY" ? "blocked" : result.payload.doorState === "AVAILABLE" ? "ready" : "idle";
  if (result.type === "plan.show") return "point";
  return "idle";
}

export { MAX_MESSAGE_CHARS, SAFE_SANDBOX, FORBIDDEN_SANDBOX, iframeAttrs, sandboxIsSafe, acceptMessage, eventFor };
