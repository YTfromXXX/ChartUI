"""Validator for humanoid_spec.json: bone names, blendshape names, angle limits, speeds, loops, event wiring. Pure data checks; nothing here needs Unity."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
HUMAN_BONES = {"Hips", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "RightShoulder",
               "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand", "LeftToes", "RightToes", "LeftEye", "RightEye", "Jaw"}
BLENDSHAPES = {"browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "cheekSquintLeft", "cheekSquintRight", "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight",
               "eyeWideLeft", "eyeWideRight", "jawOpen", "mouthFrownLeft", "mouthFrownRight", "mouthPressLeft", "mouthPressRight", "mouthSmileLeft", "mouthSmileRight", "mouthDimpleLeft", "mouthDimpleRight"}
AXES = ("x", "y", "z")


class SpecError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "humanoid_spec.json").read_text(encoding="utf-8"))


def check(spec):
    lim = spec["limits"]
    for b, axes in lim["bones"].items():
        if b not in HUMAN_BONES:
            raise SpecError("limit for unknown bone %s" % b)
        for a in AXES:
            lo, hi = axes[a]
            if lo > hi:
                raise SpecError("%s.%s limit is inverted" % (b, a))
    for name, ex in spec["expressions"].items():
        for shape, w in ex.items():
            if shape not in BLENDSHAPES:
                raise SpecError("expression %s uses unknown blendshape %s" % (name, shape))
            if not (isinstance(w, (int, float)) and not isinstance(w, bool) and 0 <= w <= lim["maxBlendshapeWeight"]):
                raise SpecError("expression %s: weight of %s outside 0..%s" % (name, shape, lim["maxBlendshapeWeight"]))
        for shape in ex:
            if shape.endswith("Left") and shape[:-4] + "Right" in ex and abs(ex[shape] - ex[shape[:-4] + "Right"]) > lim["maxLeftRightDifference"]:
                raise SpecError("expression %s is too lopsided on %s" % (name, shape[:-4]))
    if set(spec["blink"]["blendshapes"]) - BLENDSHAPES:
        raise SpecError("blink uses an unknown blendshape")
    lo, hi = spec["blink"]["intervalMs"]
    if not 2000 <= lo <= hi <= 10000:
        raise SpecError("blink interval must be 2-10 s")
    for name, m in spec["motions"].items():
        dur = m["durationMs"]
        if not 400 <= dur <= 6000:
            raise SpecError("motion %s: duration must be 0.4-6 s" % name)
        for bone, axes in m["tracks"].items():
            if bone not in lim["bones"]:
                raise SpecError("motion %s drives %s, which has no limit entry" % (name, bone))
            for axis, frames in axes.items():
                if axis not in AXES:
                    raise SpecError("motion %s: bad axis %s" % (name, axis))
                lo_, hi_ = lim["bones"][bone][axis]
                ts = [t for t, _ in frames]
                if ts[0] != 0 or ts[-1] != dur or any(b <= a for a, b in zip(ts, ts[1:])):
                    raise SpecError("motion %s %s.%s: keyframes must run strictly from 0 to the duration" % (name, bone, axis))
                for (t0, v0), (t1, v1) in zip(frames, frames[1:]):
                    if not (lo_ <= v0 <= hi_ and lo_ <= v1 <= hi_):
                        raise SpecError("motion %s %s.%s: angle outside the bone's limit" % (name, bone, axis))
                    if abs(v1 - v0) / ((t1 - t0) / 1000.0) > lim["maxAngularSpeedDegPerS"]:
                        raise SpecError("motion %s %s.%s: faster than the angular speed limit" % (name, bone, axis))
                if m["loop"] and frames[0][1] != frames[-1][1]:
                    raise SpecError("looping motion %s %s.%s must end where it starts" % (name, bone, axis))
                if not m["loop"] and not m.get("hold") and frames[-1][1] != 0:
                    raise SpecError("motion %s %s.%s must return to the rest pose (or be marked hold)" % (name, bone, axis))
    for ev, d in spec["events"].items():
        if d["expression"] not in spec["expressions"] or d["motion"] not in spec["motions"]:
            raise SpecError("event %s names an unknown expression or motion" % ev)
        for c in spec["characters"].values():
            if d["line"] is not None and d["line"] not in c["lines"]:
                raise SpecError("event %s needs line %s for every character" % (ev, d["line"]))
    if set(spec["reducedMotion"]["allowedMotions"]) - set(spec["motions"]):
        raise SpecError("reducedMotion names an unknown motion")
    g = spec["gaze"]
    if g["eyeMaxDeg"] > 25 or g["headMaxDeg"] > 40:
        raise SpecError("gaze limits exceed the bone limits")
    for c in spec["characters"].values():
        if c["engine"] != "luna-6":
            raise SpecError("characters run on luna-6")
        for line in c["lines"].values():
            if len(line) > 28:
                raise SpecError("a spoken line is at most 28 characters")
    return True
