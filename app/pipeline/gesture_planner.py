"""Maps glosses to library signs. Never invents a sign; never plays a partial sentence."""
import json
from pathlib import Path
from ..schemas import GesturePlan, GlossPlan, PlannedSign, Understanding

DATA = Path(__file__).resolve().parents[2] / "data" / "gestures.json"


class GestureLibrary:
    def __init__(self, path: Path = DATA):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.by_gloss = {s["gloss"]: s for s in raw["signs"]}
        self.lexicon = {w: s["gloss"] for s in raw["signs"] for w in s["words"]}

    def plan(self, gloss_plan: GlossPlan, u: Understanding, validated_only: bool = False,
             demo_mode: bool = False) -> GesturePlan:
        base = {"non_manual": gloss_plan.non_manual, "unsupported": gloss_plan.unsupported}

        def fallback(reason: str) -> GesturePlan:
            return GesturePlan(playable=False, fallback_reason=reason, **base)

        if u.urgent:
            return fallback("Warning or emergency wording: read the caption. It is not signed by demo motions.")
        if gloss_plan.unsupported and not (demo_mode and gloss_plan.glosses):
            return fallback("Not in the sign vocabulary: " + ", ".join(gloss_plan.unsupported))
        if set(gloss_plan.unsupported) & {"nothing", "none", "nobody", "neither", "nor", "nowhere"}:
            return fallback("Negative wording has no sign here; skipping it would reverse the meaning.")
        if not gloss_plan.glosses:
            return fallback("Nothing to sign in this sentence.")
        entries = [self.by_gloss.get(g) for g in gloss_plan.glosses]
        if any(e is None for e in entries):
            return fallback("A gloss has no library entry.")
        validated = all(e["validation_status"] == "validated" for e in entries)
        if validated_only and not validated:
            return fallback("Only unvalidated demo motions exist for this sentence.")
        signs = [PlannedSign(sign_id=e["sign_id"], gloss=e["gloss"], animation=e["animation"],
                             validation_status=e["validation_status"]) for e in entries]
        return GesturePlan(playable=True, signs=signs, all_validated=validated,
                           partial=bool(gloss_plan.unsupported), **base)
