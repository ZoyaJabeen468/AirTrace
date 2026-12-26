"""Load the site's own code so that every visitor gets one whole version of it.

Streamlit Cloud copies new files into the running site. All visitors share one Python, and
Streamlit takes changed modules out of its memory without waiting for the visitors whose page is
just loading. They then got an error or old and new code together. So here:

* one visitor at a time looks whether files changed, and loads the new code for everybody;
* loading waits until the files stop changing, and starts again if it was disturbed;
* what was loaded is kept as one set, and put back if Streamlit took a part of it away.

A page that is already loading keeps the version it started with."""

from __future__ import annotations

import importlib
import os
import sys
import threading
import time
from pathlib import Path
from types import FunctionType, ModuleType

STATE = "airtrace_loaded_code"  # its place in sys.modules: outlives every reload of this file
TRIES = 5
SETTLE_S = 0.4


def _state() -> ModuleType:
    new = ModuleType(STATE)
    new.lock, new.sets = threading.RLock(), {}  # folder -> (stamp of the files, name -> module)
    return sys.modules.setdefault(STATE, new)  # one step, so two visitors get the same one


def stamp(folder: Path) -> tuple:
    """Changes whenever a Python file of the site is added, changed or removed."""
    found = []
    for path in sorted(folder.rglob("*.py")):
        try:
            info = path.stat()
        except FileNotFoundError:  # being replaced right now
            continue
        found.append((str(path), info.st_mtime_ns, info.st_size))
    return tuple(found)


def _settled(folder: Path) -> tuple:
    now = stamp(folder)
    for _ in range(TRIES * 2):
        time.sleep(SETTLE_S)
        before, now = now, stamp(folder)
        if before == now:
            break
    return now


def _ours(folder: Path) -> dict[str, ModuleType]:
    """The loaded modules whose file is in the site's folder. Compared as text: asking the disk
    about each of the thousands of loaded modules takes seconds."""
    homes = tuple(
        os.path.normcase(str(way)) + os.sep for way in {folder, folder.absolute(), folder.resolve()}
    )
    found = {}
    for name, mod in list(sys.modules.items()):
        # a folder without __init__.py has no file of its own, only a place; left in memory it
        # would hand out the old pages in it
        file = getattr(mod, "__file__", None) or next(iter(getattr(mod, "__path__", ())), None)
        if name != "__main__" and file and os.path.normcase(file).startswith(homes):
            found[name] = mod
    return found


def _whole(modules: dict[str, ModuleType]) -> bool:
    """Nothing in the set comes from another copy of one of its modules (a module that was taken
    away during the loading is loaded a second time)."""
    for mod in modules.values():
        for value in list(vars(mod).values()):
            if isinstance(value, ModuleType):
                home = vars(value)
            elif isinstance(value, FunctionType):
                home = value.__globals__
            else:
                continue
            twin = modules.get(home.get("__name__", ""))
            if twin is not None and vars(twin) is not home:
                return False
    return True


def load(folder: Path, name: str) -> ModuleType:
    """The module `name` of the site in `folder`, with everything it imports, in the version that
    is on the disk now."""
    state = _state()
    with state.lock:
        known, modules = state.sets.get(folder, (None, {}))
        now = stamp(folder)
        if now == known:
            sys.modules.update(modules)
            return modules[name]
        if known is not None:
            now = _settled(folder)
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
        for attempt in range(TRIES):
            for old in _ours(folder):
                sys.modules.pop(old, None)
            importlib.invalidate_caches()  # new files count too
            try:
                page = importlib.import_module(name)
            except Exception:
                if attempt == TRIES - 1:
                    raise  # really broken code: say so; the next visit tries again
                now = _settled(folder)
                continue
            modules, after = _ours(folder), stamp(folder)
            if after == now and modules.get(name) is page and _whole(modules):
                state.sets[folder] = (now, modules)
                break
            now = _settled(folder)
        return page
