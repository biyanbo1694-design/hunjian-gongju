from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from storyboard_mix_lite.cli import run_cli_self_check
from storyboard_mix_lite.runtime import get_default_workspace_root


def main() -> int:
    parser = argparse.ArgumentParser(description="高洁自检脚本")
    parser.add_argument("--root", default="", help="工作目录（默认：程序目录下 workspace）")
    args = parser.parse_args()
    workspace_root = Path(args.root).resolve() if str(args.root).strip() else get_default_workspace_root()
    return run_cli_self_check(workspace_root)


if __name__ == "__main__":
    raise SystemExit(main())
