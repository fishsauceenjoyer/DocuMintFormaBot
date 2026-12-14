from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
SKIP_FILES = {"docs/PD_AUDIT.md"}

found = False
for dirpath, dirnames, filenames in os.walk(ROOT):
    for name in filenames:
        path = Path(dirpath) / name
        try:
            rel = path.relative_to(ROOT).as_posix()
        except ValueError:
            continue
        if rel == "docs/PD_AUDIT.md":
            print(f"FOUND: dirpath={dirpath!r}, name={name!r}, rel={rel!r}")
            print(f"  path={path!r}")
            print(f"  in SKIP_FILES: {rel in SKIP_FILES}")
            found = True
            break
    if found:
        break

if not found:
    print("docs/PD_AUDIT.md NOT found in walk")
