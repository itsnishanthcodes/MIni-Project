from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class AdaptiveLearningService:
    """Shadow-test policy updates and promote only after repeated success."""

    def __init__(self, policy_path: Path) -> None:
        self.policy_path = policy_path
        self.policy_path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict[str, Any]:
        if self.policy_path.exists():
            try:
                return json.loads(self.policy_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "active_policy": {"version": 1, "name": "baseline"},
            "candidate_policy": None,
            "shadow_results": [],
            "promotion": {"streak": 0, "promoted": False},
        }

    def _save(self, state: dict[str, Any]) -> None:
        self.policy_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def record_outcome(
        self,
        run_id: str,
        strategy: dict[str, Any],
        quality_score: float,
        privacy_score: float,
        passed: bool,
    ) -> dict[str, Any]:
        state = self._load()
        candidate = {
            "strategy": strategy,
            "target_quality": 0.75,
            "target_privacy": 0.70,
        }
        state["candidate_policy"] = candidate

        success = bool(passed and quality_score >= candidate["target_quality"] and privacy_score >= candidate["target_privacy"])
        state["shadow_results"].append(
            {
                "run_id": run_id,
                "quality_score": quality_score,
                "privacy_score": privacy_score,
                "passed": passed,
                "success": success,
            }
        )
        state["shadow_results"] = state["shadow_results"][-20:]

        recent = state["shadow_results"][-5:]
        repeated_success = len(recent) >= 3 and sum(1 for r in recent if r.get("success")) >= 3

        if success:
            state["promotion"]["streak"] = int(state["promotion"].get("streak", 0)) + 1
        else:
            state["promotion"]["streak"] = 0

        if repeated_success and int(state["promotion"].get("streak", 0)) >= 3:
            current_version = int((state.get("active_policy") or {}).get("version", 1))
            state["active_policy"] = {
                "version": current_version + 1,
                "name": "adaptive",
                "strategy": strategy,
            }
            state["promotion"]["promoted"] = True
            state["promotion"]["streak"] = 0

        self._save(state)
        return {
            "active_policy": state.get("active_policy"),
            "candidate_policy": state.get("candidate_policy"),
            "shadow_recent": recent,
            "promotion": state.get("promotion"),
        }
