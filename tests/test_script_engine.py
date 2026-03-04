from app.script_engine import Action, Branch, RuntimeEngine, Script


def test_branch_replace_switches_script():
    sent = []
    engine = RuntimeEngine(sent.append)
    a = Script(name="A", actions=[Action(name="x", hotkey="F1", interval_sec=999)])
    b = Script(name="B", actions=[Action(name="y", hotkey="F2", interval_sec=999)])
    a.branches.append(Branch(variable="flag", op="==", value=True, target_script="B", policy="replace"))

    engine.set_script(a, replace=True)
    engine.tick({"flag": True}, {"A": a, "B": b})

    assert engine.current_script is b


def test_action_tick_sends_hotkey_once():
    sent = []
    engine = RuntimeEngine(sent.append)
    s = Script(name="A", actions=[Action(name="x", hotkey="F1", interval_sec=60)])
    engine.set_script(s, replace=True)

    engine.tick({}, {"A": s})
    engine.tick({}, {"A": s})

    assert sent == ["F1"]
