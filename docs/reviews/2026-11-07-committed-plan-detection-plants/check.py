from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / "tests"))
from plan_handling_test import check
for skill in ("pr", "commit"):
    for proof in ("union", "fallback", "done", "frontmatter", "suffix", "root", "wiring", "scope", "post-commit"):
        try:
            check(Path.cwd(), skill, proof)
        except AssertionError as error:
            print(f"VERDICT: assertion:{skill}:{error}")
            raise SystemExit(1)
print("VERDICT: all-contracts-green")
