"""New code reaches a running site while people are using it (dashboard/fresh.py): every visitor
must get one whole version, never an error and never old and new code together."""

from __future__ import annotations

import ast
import sys
import threading
import time
from pathlib import Path

import pytest

DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import fresh  # noqa: E402

PARTS = ("rl_front", "rl_words", "rl_colours", "rl_views.one")


def write(site: Path, n: int, gap: float = 0.0) -> None:
    """Version n of a small site whose files need each other (a new name in every version, like
    the update that once broke the live site)."""
    files = {
        "rl_front.py": f"import rl_words\nfrom rl_views import one\nV = {n}\n"
        f"from rl_words import only_in_{n}\n"
        "def seen():\n    return (V, rl_words.V, one.V, *one.seen(), only_in_%d())\n" % n,
        "rl_words.py": f"import rl_colours\nV = {n}\ndef only_in_{n}():\n    return {n}\n",
        "rl_colours.py": f"V = {n}\n",
        "rl_views/one.py": f"import rl_colours\nfrom rl_words import only_in_{n}\nV = {n}\n"
        f"def seen():\n    return (rl_colours.V, only_in_{n}())\n",
    }
    for name, text in files.items():
        (site / name).parent.mkdir(exist_ok=True)
        (site / name).write_text(text, encoding="utf-8")
        time.sleep(gap)


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(fresh, "SETTLE_S", 0.05)
    write(tmp_path, 0)
    yield tmp_path
    fresh._state().sets.pop(tmp_path, None)
    for name in fresh._ours(tmp_path):
        sys.modules.pop(name, None)


def test_an_update_reaches_the_next_visit_and_a_running_page_keeps_its_version(site):
    before = fresh.load(site, "rl_front")
    assert before.seen() == (0,) * 6
    assert fresh.load(site, "rl_front") is before  # nothing changed: nothing is loaded again
    write(site, 1)
    after = fresh.load(site, "rl_front")
    assert after.seen() == (1,) * 6
    assert before.seen() == (0,) * 6


def test_a_part_that_streamlit_took_away_is_put_back(site):
    front = fresh.load(site, "rl_front")
    parts = {name: sys.modules[name] for name in PARTS}
    for name in PARTS[1:]:
        del sys.modules[name]
    assert fresh.load(site, "rl_front") is front
    assert all(sys.modules[name] is mod for name, mod in parts.items())


def test_a_part_taken_away_during_the_loading_does_not_leave_two_copies(site, monkeypatch):
    """Streamlit removes modules at the start of another visitor's run, also in the middle of
    ours. The two halves of the site would then hold different copies of the same module."""
    real, taken = fresh.importlib.import_module, []

    def import_module(name):
        if not taken:  # the first time: a module goes away between two imports
            taken.append(real("rl_words"))
            sys.modules.pop("rl_colours")
        return real(name)

    monkeypatch.setattr(fresh.importlib, "import_module", import_module)
    front = fresh.load(site, "rl_front")
    assert taken and front.rl_words is not taken[0]
    assert front.rl_words.rl_colours is front.one.rl_colours is sys.modules["rl_colours"]


def test_an_update_that_arrives_during_the_loading_is_loaded_as_well(site, monkeypatch):
    real, late = fresh.importlib.import_module, []

    def import_module(name):
        page = real(name)
        if not late:  # version 0 has just been read when version 1 lands on the disk
            late.append(1)
            write(site, 1)
        return page

    monkeypatch.setattr(fresh.importlib, "import_module", import_module)
    assert fresh.load(site, "rl_front").seen() == (1,) * 6


def test_added_and_removed_files_count_as_an_update(site):
    fresh.load(site, "rl_front")
    (site / "rl_extra.py").write_text("V = 5\n", encoding="utf-8")
    front = site / "rl_front.py"
    front.write_text("import rl_extra\n" + front.read_text(encoding="utf-8"), encoding="utf-8")
    assert fresh.load(site, "rl_front").rl_extra.V == 5
    write(site, 2)
    (site / "rl_extra.py").unlink()
    assert fresh.load(site, "rl_front").seen() == (2,) * 6
    assert "rl_extra" not in sys.modules


def test_broken_code_shows_its_error_and_the_next_update_repairs_the_site(site):
    fresh.load(site, "rl_front")
    (site / "rl_words.py").write_text("V = \n", encoding="utf-8")
    for _ in range(2):  # it is not hidden, and not remembered as loaded
        with pytest.raises(SyntaxError):
            fresh.load(site, "rl_front")
    write(site, 3)
    assert fresh.load(site, "rl_front").seen() == (3,) * 6


def test_many_visitors_during_many_updates_always_get_one_whole_version(site):
    fresh.load(site, "rl_front")
    seen, errors, done = [], [], threading.Event()

    def visitor():
        while not done.is_set():
            try:
                seen.append(fresh.load(site, "rl_front").seen())
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))
            time.sleep(0.002)

    visitors = [threading.Thread(target=visitor) for _ in range(8)]
    for v in visitors:
        v.start()
    for n in range(1, 9):
        write(site, n, gap=0.01)
        for name in PARTS:  # what Streamlit does when it notices the change
            sys.modules.pop(name, None)
        time.sleep(0.15)
    done.set()
    for v in visitors:
        v.join(20)
    assert not errors, errors[:3]
    assert [s for s in seen if len(set(s)) > 1] == []
    assert len({s[0] for s in seen}) > 3  # the updates did arrive in between
    assert fresh.load(site, "rl_front").seen() == (8,) * 6


def test_app_py_only_starts_the_site():
    """Its old text can go on running after an update, so nothing that changes belongs in it, and
    an ordinary import of our own code there would bring the old problem back."""
    tree = ast.parse((DASH / "app.py").read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        if isinstance(node, ast.ImportFrom):
            names.add(node.module)
    assert names == {"importlib.util", "pathlib"}
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
