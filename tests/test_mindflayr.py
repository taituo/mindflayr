import shutil
from pathlib import Path

import pytest
from wadachi.validate import validate_path

from mindflayr import classify as C
from mindflayr.count import count_text, report, run


def example_store() -> Path:
    here = Path(__file__).resolve().parents[1]
    for candidate in sorted(here.parent.glob("wadachi*/examples/store")):
        return candidate
    pytest.skip("needs a wadachi checkout next to this repo (examples/store)")


def test_finnish_swearing_counts_inflections_and_compounds():
    v = count_text("vitun hidas, perkeleen paskakoodi ei toimi")
    assert v["swears"] == 3 and v["source"] == "typed"


def test_code_paths_and_acronyms_are_not_shouting():
    v = count_text("check the API and README\n```\nFOO_BAR = LOUD_CONSTANT  # vittu\n```\nsee /usr/LIB/X and `HUGE`")
    assert v["caps"] == 0 and v["swears"] == 0


def test_caps_and_exclamations():
    v = count_text("MIKSI tämä EI toimi!!! korjaa nyt!")
    assert v["caps"] == 2 and v["excl"] == 4 and v["excl_runs"] == 1


def test_labels_and_hyphen_names_are_not_shouting():
    v = count_text("ONE: read the file. KNOWN-OPEN items stay. Do NOT touch it")
    assert v["caps"] == 1


def test_template_source():
    assert count_text("Read /tmp/orch/TASK.md and go", template=True)["source"] == "template"


def test_pasted_trace_is_detected():
    v = count_text("Traceback (most recent call last):\n  File \"a.py\", line 1\nValueError: bad")
    assert v["source"] == "pasted"


def test_lowercase_start():
    assert count_text("korjaa tää")["lower_start"] is True
    assert count_text("Korjaa tää")["lower_start"] is False


class FakeBackend:
    def __init__(self):
        self.states = []

    async def ask(self, state):
        self.states.append(state)
        return "fake-1", {
            "turn_role": {"type": "choice", "choice": "refine", "confidence": 0.7, "probabilities": {"refine": 0.7, "intent": 0.3}},
            "correction": {"type": "noul", "noul": 0.2},
            "clarity": {"type": "score", "score": 1.5, "confidence": 0.6, "probabilities": {0: 0.1, 1: 0.4, 2: 0.4, 3: 0.1}},
        }

    async def close(self):
        pass


def test_count_and_classify_write_valid_wadachi_layers(tmp_path):
    store = tmp_path / "store"
    shutil.copytree(example_store(), store)
    assert run(store) == 0
    assert "human messages: 3," in report(store)
    fake = FakeBackend()
    assert C.main(store, [], "jev", None, False, False, False, 4, instance=fake) == 0
    assert len(fake.states) == 4
    assert "sk-" not in str(fake.states)
    assert validate_path(store) == []
    again = FakeBackend()
    C.main(store, [], "jev", None, False, False, False, 4, instance=again)
    assert again.states == []
