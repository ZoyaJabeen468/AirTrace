"""AirTrace dashboard (Module 9): air quality, fires, forecasts, data reliability and
alerts for 20 Pakistani cities, in English and Urdu. It reads only the open dataset, so
what you see is what you can download.

    streamlit run dashboard/app.py

This file only starts the site; everything else is in frame.py. Keep it this small: after an
update Streamlit can go on running the OLD text of this one file with the new version of all
the others (when nobody had the site open during the update)."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).parent
# read from its file each time: an ordinary import could be disturbed by the very thing it guards
_spec = spec_from_file_location("fresh", HERE / "fresh.py")
fresh = module_from_spec(_spec)
_spec.loader.exec_module(fresh)
fresh.load(HERE, "frame").show()
