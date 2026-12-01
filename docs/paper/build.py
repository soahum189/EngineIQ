"""Rebuild docs/paper/EngineIQ_IEEE_paper.tex from template.tex and the results/ CSVs.

Run from the project root:  python docs/paper/build.py
Then compile the .tex (for example, upload the .tex and IEEEtran.cls to Overleaf).
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tables import T  # noqa: E402

s = (HERE / "template.tex").read_text()
for k, v in T.items():
    s = s.replace(f"%%{k}%%", v)
assert "%%" not in s, re.findall(r"%%\w+%%", s)
(HERE / "EngineIQ_IEEE_paper.tex").write_text(s)
print("written", HERE / "EngineIQ_IEEE_paper.tex")
