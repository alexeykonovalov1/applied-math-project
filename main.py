"""Start Reflection Lab with python main.py, then visit http://127.0.0.1:3000."""

import runpy
import sys
from pathlib import Path


def main():
    lab_dir = Path(__file__).resolve().parent / "reflection-lab"
    # Resolve the app's sibling modules as Python does when running app.py directly.
    sys.path.insert(0, str(lab_dir))
    runpy.run_path(str(lab_dir / "app.py"), run_name="__main__")


if __name__ == "__main__":
    main()
