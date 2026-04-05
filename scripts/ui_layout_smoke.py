from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from storyboard_mix_lite.ui_smoke import run_layout_smoke


def main() -> int:
    parser = argparse.ArgumentParser(description="高洁 UI 布局烟测")
    parser.add_argument("--root", default="", help="工作目录（默认：脚本同目录下 smoke_workspace_ui）")
    args = parser.parse_args()
    workspace_root = (
        Path(args.root).resolve()
        if str(args.root).strip()
        else PROJECT_ROOT / "smoke_workspace_ui"
    )
    return run_layout_smoke(workspace_root)


if __name__ == "__main__":
    raise SystemExit(main())
