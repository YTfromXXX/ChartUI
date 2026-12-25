"""Wardrobe: bind custom wigs, outfits and video textures to Luna's rig spec, safely, and flag them as unverified.

The manifest comes from the file named by UNITY_WARDROBE_MANIFEST (a path) or, by default, unity_wardrobe_manifest.json next to this module.
Only the manifest's declared slots are bound, and only to bone groups / skin passes that exist in luna_rig_spec.json. Nothing is loaded or
rendered here: the result is a JSON frame for the Unity side. While any custom asset is applied the frame carries FLAG, and it never
touches a signature badge or a receipt status.
"""
import json
import os
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
RIG = HERE / "luna_rig_spec.json"
DEFAULT = HERE / "unity_wardrobe_manifest.json"
ENV = "UNITY_WARDROBE_MANIFEST"
FLAG = "CUSTOM_VISUAL / UNVERIFIED_ASSET"
SLOTS = {"wig", "outfit", "ornament", "video"}
VIDEO_EXT = (".webm", ".mp4")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".unity3d", ".bundle", ".glb")
PLACEHOLDER = re.compile(r"^placeholder://[a-z_]+/[A-Za-z0-9_.-]+$")
LOCAL = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")


class WardrobeError(ValueError):
    pass


def load(path=None):
    p = pathlib.Path(path or os.environ.get(ENV) or DEFAULT)
    return json.loads(p.read_text(encoding="utf-8"))


def _safe_asset(asset, slot):
    """A placeholder reference, or a relative path inside StreamingAssets/Wardrobe with an allowed extension. No URLs, no absolute paths, no '..'."""
    if not isinstance(asset, str) or not asset or len(asset) > 200:
        raise WardrobeError("asset must be a short string")
    if PLACEHOLDER.match(asset):
        return "placeholder"
    if "://" in asset or asset.startswith(("/", "\\", "~")) or ".." in asset.split("/") or "\\" in asset or ":" in asset or not LOCAL.match(asset):
        raise WardrobeError("asset path is not a safe relative path: %r" % asset)
    ext = pathlib.PurePosixPath(asset).suffix.lower()
    if ext not in (VIDEO_EXT if slot == "video" else IMAGE_EXT):
        raise WardrobeError("extension %r is not allowed for %s" % (ext, slot))
    return "local"


def bind(manifest, rig=None):
    """Validate the manifest against the rig spec and return the Unity-side frame."""
    rig = rig or json.loads(RIG.read_text(encoding="utf-8"))
    points = rig["wardrobe_binding"]["bind_points"]
    groups = rig["bones"]
    passes = {s["name"] for s in rig["skin_passes"]}
    if manifest.get("format") != "wardrobe/1":
        raise WardrobeError("unknown manifest format")
    applied, custom = [], False
    for model, slots in sorted(manifest.get("models", {}).items()):
        if model not in rig["wardrobe_binding"]["models"]:
            raise WardrobeError("unknown model %r" % model)
        for slot, item in sorted(slots.items()):
            if slot not in SLOTS:
                raise WardrobeError("unknown slot %r" % slot)
            bp = points.get(item.get("bind"))
            if bp is None:
                raise WardrobeError("%s.%s binds to an unknown point %r" % (model, slot, item.get("bind")))
            if bp["bone_group"] is not None and (bp["bone_group"] not in groups or not set(bp["bones"]) <= set(groups[bp["bone_group"]])):
                raise WardrobeError("bind point %r names bones that are not in the rig" % item["bind"])
            if bp["skin_pass"] is not None and bp["skin_pass"] not in passes:
                raise WardrobeError("bind point %r names a skin pass that is not in the rig" % item["bind"])
            kind = _safe_asset(item.get("asset"), slot)
            custom = True                      # fail closed: anything applied from a manifest is flagged, placeholder or not
            applied.append({"model": model, "slot": slot, "id": item["id"], "asset": item["asset"], "asset_kind": kind,
                            "bone_group": bp["bone_group"], "bones": bp["bones"], "skin_pass": bp["skin_pass"]})
    return {"format": "wardrobe-frame/1", "applied": applied, "customAssetsApplied": custom,
            "overlayFlag": FLAG if custom else None, "touchesSignatureStatus": False}


def frame(path=None):
    return bind(load(path))
