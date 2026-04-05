from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from storyboard_mix_lite.constants import TRANSITION_OPTIONS  # noqa: E402
from storyboard_mix_lite.runtime import get_media_tool_path  # noqa: E402


WIDTH = 320
HEIGHT = 180
FPS = 30


def main() -> int:
    output_dir = PROJECT_ROOT / "src" / "storyboard_mix_lite" / "ui" / "assets" / "transitions"
    output_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_media_tool_path("ffmpeg")

    with tempfile.TemporaryDirectory(prefix="gaojie_transition_preview_") as temp_dir:
        temp_root = Path(temp_dir)
        scene_a = temp_root / "scene_a.png"
        scene_b = temp_root / "scene_b.png"
        _build_scene(
            ffmpeg,
            scene_a,
            "#3B82F6",
            "#FDBA74",
            "#BFDBFE",
            main_box=(24, 22, 120, 64),
            accent_box=(202, 98, 82, 44),
        )
        _build_scene(
            ffmpeg,
            scene_b,
            "#16A34A",
            "#E879F9",
            "#A7F3D0",
            main_box=(176, 24, 120, 64),
            accent_box=(28, 102, 88, 46),
        )
        _build_none_preview(ffmpeg, scene_a, scene_b, output_dir / "none.jpg")
        for label, effect in TRANSITION_OPTIONS:
            if effect == "none":
                continue
            _build_transition_preview(ffmpeg, scene_a, scene_b, effect, output_dir / f"{effect}.jpg")
            print(f"generated {effect} ({label})")

    print(f"preview count: {len(list(output_dir.glob('*.jpg')))}")
    print(f"output: {output_dir}")
    return 0


def _build_scene(
    ffmpeg: str,
    output_path: Path,
    background_color: str,
    box_color: str,
    accent_color: str,
    *,
    main_box: tuple[int, int, int, int],
    accent_box: tuple[int, int, int, int],
) -> None:
    mx, my, mw, mh = main_box
    ax, ay, aw, ah = accent_box
    filter_chain = (
        f"color=c={background_color}:s={WIDTH}x{HEIGHT}:d=1,"
        f"format=rgba,"
        f"drawbox=x={mx}:y={my}:w={mw}:h={mh}:color={box_color}@1:t=fill,"
        f"drawbox=x={ax}:y={ay}:w={aw}:h={ah}:color={accent_color}@1:t=fill,"
        f"drawbox=x=0:y={HEIGHT - 20}:w={WIDTH}:h=20:color=black@0.15:t=fill"
    )
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            filter_chain,
            "-frames:v",
            "1",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _build_none_preview(ffmpeg: str, scene_a: Path, scene_b: Path, output_path: Path) -> None:
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(scene_a),
            "-i",
            str(scene_b),
            "-filter_complex",
            f"[0:v]scale={WIDTH // 2}:{HEIGHT}[l];[1:v]scale={WIDTH // 2}:{HEIGHT}[r];[l][r]hstack=inputs=2,format=yuv420p",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _build_transition_preview(ffmpeg: str, scene_a: Path, scene_b: Path, effect: str, output_path: Path) -> None:
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            "0.9",
            "-i",
            str(scene_a),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            "0.9",
            "-i",
            str(scene_b),
            "-filter_complex",
            f"[0:v][1:v]xfade=transition={effect}:duration=0.36:offset=0.24,format=yuv420p",
            "-ss",
            "0.45",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


if __name__ == "__main__":
    raise SystemExit(main())
