#!/usr/bin/env python3
"""Deterministic preflight checks for KSBio video manifests.

Usage:
    python video/validators/preflight.py path/to/video.manifest.yaml

Requires PyYAML.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

HARD_PASS = "PASS"
HARD_FAIL = "FAIL"


def load_manifest(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest root must be a mapping")
    return data


def fail(results: list[str], gate: str, message: str) -> None:
    results.append(f"{HARD_FAIL} {gate}: {message}")


def passed(results: list[str], gate: str, message: str) -> None:
    results.append(f"{HARD_PASS} {gate}: {message}")


def check_source_truth(m: dict[str, Any], results: list[str]) -> bool:
    gate = "G0"
    src = m.get("source_truth", {}) or {}
    obj = m.get("objective", {}) or {}
    ok = True
    required = {
        "product_identity": src.get("product_identity"),
        "approved_claims": src.get("approved_claims"),
        "prohibited_claims": src.get("prohibited_claims"),
        "audience": obj.get("audience"),
        "primary_message": obj.get("primary_message"),
        "conversion_goal": obj.get("conversion_goal"),
    }
    for name, value in required.items():
        if value in (None, "", []):
            fail(results, gate, f"missing {name}")
            ok = False
    if src.get("exact_packaging_required") and not src.get("exact_packaging_asset"):
        fail(results, gate, "exact packaging is required but no exact_packaging_asset is set")
        ok = False
    if ok:
        passed(results, gate, "source truth is complete")
    return ok


def check_visual_architecture(m: dict[str, Any], results: list[str]) -> bool:
    gate = "G2"
    shots = m.get("shots", []) or []
    runtime = (m.get("runtime", {}) or {}).get("target_seconds", 0) or 0
    target = (m.get("quality_targets", {}) or {}).get("min_visual_events_per_20s", 5) or 5
    ok = True
    if not shots:
        fail(results, gate, "no shots defined")
        return False
    missing_transition = [s.get("id", "?") for i, s in enumerate(shots) if i > 0 and not s.get("transition_from_previous")]
    if missing_transition:
        fail(results, gate, f"missing transition intent for {', '.join(missing_transition)}")
        ok = False
    distinct_events = [s.get("visual_event") for s in shots if s.get("visual_event")]
    required_events = max(1, int((runtime / 20.0) * target + 0.999)) if runtime else target
    if len(distinct_events) < required_events:
        fail(results, gate, f"visual-event density too low: {len(distinct_events)} events, need at least {required_events} for {runtime:.1f}s")
        ok = False
    if ok:
        passed(results, gate, f"{len(distinct_events)} visual events satisfy density target")
    return ok


def check_semantic_safety(m: dict[str, Any], results: list[str]) -> bool:
    gate = "G3"
    shots = m.get("shots", []) or []
    ok = True
    for shot in shots:
        method = shot.get("method")
        if method in {"fal", "other", "placeholder", "deterministic_graphics"}:
            if not shot.get("forbidden_visuals"):
                fail(results, gate, f"{shot.get('id', '?')} has no forbidden_visuals")
                ok = False
    if ok:
        passed(results, gate, "all relevant shots define forbidden visual semantics")
    return ok


def check_previs(m: dict[str, Any], results: list[str]) -> bool:
    gate = "G4"
    p = m.get("previs", {}) or {}
    required = ["full_runtime_rendered", "narration_synced", "benchmark_reviewed", "approved"]
    missing = [k for k in required if p.get(k) is not True]
    if missing:
        fail(results, gate, "previs not approved: " + ", ".join(missing))
        return False
    if not p.get("path"):
        fail(results, gate, "approved previs has no path")
        return False
    passed(results, gate, "full deterministic previs approved")
    return True


def check_shot_eligibility(m: dict[str, Any], results: list[str]) -> bool:
    gate = "G5"
    ok = True
    for shot in m.get("shots", []) or []:
        missing = []
        for key in ("id", "start", "end", "purpose", "visual_event", "acceptance"):
            if shot.get(key) in (None, "", []):
                missing.append(key)
        if shot.get("method") in {"fal", "other"}:
            for key in ("max_attempts", "allowed_visuals", "forbidden_visuals"):
                if shot.get(key) in (None, "", []):
                    missing.append(key)
        if missing:
            fail(results, gate, f"{shot.get('id', '?')} missing {', '.join(missing)}")
            ok = False
        if isinstance(shot.get("start"), (int, float)) and isinstance(shot.get("end"), (int, float)) and shot["end"] <= shot["start"]:
            fail(results, gate, f"{shot.get('id', '?')} end must be greater than start")
            ok = False
    if ok:
        passed(results, gate, "all shots are production-eligible")
    return ok


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: preflight.py <manifest.yaml>")
        return 2
    path = Path(sys.argv[1])
    m = load_manifest(path)
    results: list[str] = []
    checks = [
        check_source_truth(m, results),
        check_visual_architecture(m, results),
        check_semantic_safety(m, results),
        check_shot_eligibility(m, results),
        check_previs(m, results),
    ]
    print("\n".join(results))
    if all(checks):
        print("\nPRODUCTION_READY")
        return 0
    print("\nPRODUCTION_BLOCKED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
