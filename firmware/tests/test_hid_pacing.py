import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HID_CPP = ROOT / "firmware" / "components" / "espHID" / "espHID.cpp"


def _function_body(source, name):
    match = re.search(rf"\b[\w:<>*&\s]+\s+{re.escape(name)}\s*\(", source)
    assert match is not None, f"Could not find {name}"
    start = match.start()
    brace = source.index("{", start)
    depth = 0

    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:index]

    raise AssertionError(f"Could not find end of {name}")


def test_string_sending_uses_explicit_press_release_pacing():
    body = _function_body(HID_CPP.read_text(), "sendStringSlow")

    assert "keyboard0.print" not in body
    assert "keyboard0.press(ch)" in body
    assert "keyboard0.releaseAll()" in body
    assert body.index("keyboard0.press(ch)") < body.index("keyboard0.releaseAll()")
    assert body.count("vTaskDelay(pdMS_TO_TICKS(delayms))") >= 2


def test_string_queue_preserves_slow_mode_for_keyboard_worker():
    source = HID_CPP.read_text()
    task_body = _function_body(source, "keyboardTask")

    assert "bool slowMode;" in source
    assert "item.slowMode = slowMode;" in source
    assert "item.slowMode ? SLOWMODE_DELAY_MS : HID_FAST_DELAY_MS" in task_body
