"""Run offline from the repository root with python -B research/replay/verify.py."""
import csv
import hashlib
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from shutil import copytree

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path.cwd()
archive = root / "local/originals.zip"
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "2e8c7bd0eb646697e66adc21b125503c8032699a46082f32fd32c661d121b263"
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / "README.md").write_bytes((root / "README.md").read_bytes())
    (work / "NOTICES.md").write_bytes((root / "NOTICES.md").read_bytes())
    for folder in ("sdk", "research", "tests", "explorer", "docs"):
        copytree(root / folder, work / folder, ignore=lambda path, names: [n for n in names if Path(path).name == "replay" and n.endswith(".luau.in")])
    with zipfile.ZipFile(archive) as z:
        z.extractall(work)
    local = work / "local"
    refs = local / "references"
    for name in ("NPC-classification.csv", "Tested-models.csv", "passenger-selection.csv"):
        (refs / name).write_bytes((root / "local/references" / name).read_bytes())
    def run(*args):
        subprocess.run([sys.executable, "-B", *args], cwd=work, check=True)
    run("-m", "unittest", "discover", "-s", "tests")
    run("research/replay/crosswalk.py", refs, "--report", refs / "Three-way-crosswalk.csv")
    run("research/replay/screen.py")
    assert (local / "screen.luau").read_bytes() == (local / "archive/checkpoint/screen.luau").read_bytes()
    assert (local / "F21.luau").read_text(encoding="utf8") == (root / "local/F21.luau").read_text(encoding="utf8")
    def rows(name):
        with (local / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    attempts = rows("forced-attempts.csv")
    assert len(attempts) == 622 and len({x["key"] for x in attempts}) == 620
    assert sum(x["status"] == "exact" for x in rows("forced-results.csv")) == 589
    for tag in Counter(x["tag"] for x in attempts):
        log = (local / (tag + ".log")).read_text(encoding="utf8")
        assert all(x["model"] in log for x in attempts if x["tag"] == tag)
    review = local / "passenger-review"
    outputs = [p for p in review.rglob("*") if p.suffix in (".json", ".csv", ".luau", ".html")]
    for p in outputs:
        p.unlink()
    run("research/replay/assess.py", refs)
    run("research/replay/check.py", refs)
    with zipfile.ZipFile(archive) as z:
        for p in outputs:
            assert p.read_bytes() == z.read(p.relative_to(work).as_posix()), p
    print("Verified",len(outputs),"reconstructed outputs against archived bytes")
