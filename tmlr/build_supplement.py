"""Build the anonymised supplementary ZIP for TMLR double-blind review.
Frozen files are copied byte-for-byte except PROTOCOL.md, whose 'Runner' line names the author; that single line is
redacted (PROTOCOL.md is inside the frozen-code hash, so the copy in this ZIP will not match freeze.json for that file;
the README in the ZIP says so). Usage: python build_supplement.py <repo_root> <out_zip>"""
import re, sys, zipfile, subprocess
from pathlib import Path

root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
files = subprocess.check_output(["git", "-C", str(root), "ls-files"], text=True).split("\n")
files = [f for f in files if f and not f.startswith(("paper/", "tmlr/"))]
BAD = re.compile(r"bhaduri|capa\.?cloud|capacloud|jaybhaduri|ceo@|defense\.codes|onealpha|yusuf|takahashi", re.I)

README = """Anonymised supplementary material (double-blind review)

Contents: the code (src/, scripts/, tests/), the frozen protocol (config/protocol.toml, PROTOCOL.md), the freeze record
(freeze/), the 32 sealed scenario files with MANIFEST.sha256 (outputs/paths/), scores.json, REPORT.md, the figures, and the
post-hoc analysis scripts (analysis/).

Anonymisation: the author name and affiliation have been removed. The only edited file is PROTOCOL.md, where the
'Runner' line is redacted. PROTOCOL.md is part of the frozen-code hash, so the code hash recorded in freeze/freeze.json
will not verify against this copy for that one file; it verifies against the full repository, which will be linked after review.
Everything else is byte-for-byte as frozen.

Not included: the 13 MB OMNI2 snapshot CSV (its SHA-256 is in data/snapshot/), and the TimesFM weights.
Check the sealed outputs with:  sha256sum -c outputs/MANIFEST.sha256   (from the outputs/ directory layout as shipped)
"""

n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(files):
        data = (root / f).read_bytes()
        if f == "PROTOCOL.md":
            txt = data.decode("utf-8")
            txt = re.sub(r"^(\*\*Runner:\*\*).*$", r"\1 [redacted for double-blind review]", txt, flags=re.M)
            data = txt.encode("utf-8")
        zi = zipfile.ZipInfo(f, date_time=(2026, 12, 17, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, data); n += 1
    zi = zipfile.ZipInfo("README_ANONYMOUS.txt", date_time=(2026, 12, 17, 0, 0, 0)); z.writestr(zi, README)

# verification: scan every member's bytes (text and binary) for identifying strings
bad = []
with zipfile.ZipFile(out) as z:
    for name in z.namelist():
        b = z.read(name)
        if BAD.search(b.decode("latin-1")): bad.append(name)
print("files", n + 1, "size MB", round(out.stat().st_size / 1e6, 2), "identifying hits:", bad)
sys.exit(1 if bad else 0)
