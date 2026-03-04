from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass(slots=True)
class Action:
    name: str
    hotkey: str
    interval_sec: float
    enabled: bool = True


@dataclass(slots=True)
class Branch:
    variable: str
    op: str
    value: Any
    target_script: str
    policy: str = "pause"  # pause | replace

    def is_match(self, state: Dict[str, Any]) -> bool:
        left = state.get(self.variable)
        if self.op == "==":
            return left == self.value
        if self.op == "!=":
            return left != self.value
        if self.op == ">":
            return left is not None and left > self.value
        if self.op == "<":
            return left is not None and left < self.value
        return False


@dataclass(slots=True)
class Script:
    name: str
    actions: List[Action] = field(default_factory=list)
    branches: List[Branch] = field(default_factory=list)


class ScriptStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def save(self, scripts: List[Script]) -> None:
        payload = []
        for script in scripts:
            payload.append(
                {
                    "name": script.name,
                    "actions": [asdict(a) for a in script.actions],
                    "branches": [asdict(b) for b in script.branches],
                }
            )
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> List[Script]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        scripts: List[Script] = []
        for item in raw:
            scripts.append(
                Script(
                    name=item["name"],
                    actions=[Action(**a) for a in item.get("actions", [])],
                    branches=[Branch(**b) for b in item.get("branches", [])],
                )
            )
        return scripts


class RuntimeEngine:
    """간단한 타이머/분기 런타임 (핫키 전송은 콜백으로 주입)."""

    def __init__(self, send_hotkey):
        self.send_hotkey = send_hotkey
        self.current_script: Optional[Script] = None
        self.paused_stack: List[Script] = []
        self.last_run: Dict[str, float] = {}

    def set_script(self, script: Script, replace: bool = False) -> None:
        if self.current_script and not replace:
            self.paused_stack.append(self.current_script)
        self.current_script = script
        self.last_run.clear()

    def tick(self, state: Dict[str, Any], script_map: Dict[str, Script]) -> None:
        if not self.current_script:
            return

        for branch in self.current_script.branches:
            if branch.is_match(state):
                target = script_map.get(branch.target_script)
                if target:
                    self.set_script(target, replace=(branch.policy == "replace"))
                    return

        now = time.time()
        for action in self.current_script.actions:
            if not action.enabled:
                continue
            key = f"{self.current_script.name}:{action.name}"
            last = self.last_run.get(key, 0.0)
            if now - last >= action.interval_sec:
                self.send_hotkey(action.hotkey)
                self.last_run[key] = now

    def resume_previous(self) -> None:
        if self.paused_stack:
            self.current_script = self.paused_stack.pop()
            self.last_run.clear()
