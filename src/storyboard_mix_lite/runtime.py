from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def is_frozen_app() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_root() -> Path:
    if is_frozen_app():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def get_resource_root() -> Path:
    if is_frozen_app():
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root:
            candidate = Path(bundle_root).resolve() / "storyboard_mix_lite"
            if candidate.exists():
                return candidate
            return Path(bundle_root).resolve()
    return Path(__file__).resolve().parent


def get_default_workspace_root() -> Path:
    return get_app_root() / "workspace"


def get_asset_path(*parts: str) -> Path:
    return get_resource_root().joinpath("ui", "assets", *parts).resolve()


def get_media_tool_path(tool_name: str) -> str:
    executable_name = tool_name
    if sys.platform.startswith("win") and not executable_name.lower().endswith(".exe"):
        executable_name = f"{tool_name}.exe"

    candidates = [
        get_app_root() / "ffmpeg" / executable_name,
        get_app_root() / executable_name,
        get_resource_root() / "ffmpeg" / executable_name,
        get_resource_root() / executable_name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate.resolve())

    discovered = shutil.which(tool_name) or shutil.which(executable_name)
    if discovered:
        return discovered
    raise FileNotFoundError(
        f"未找到媒体工具：{tool_name}。请在发布包内放置 ffmpeg/{executable_name}，或安装到系统 PATH。"
    )


def run_ffmpeg_command(command: list[str], *, description: str) -> None:
    if not command:
        raise ValueError("FFmpeg 命令不能为空。")
    normalized_command = [command[0], "-hide_banner", "-loglevel", "error", *command[1:]]
    result = subprocess.run(
        normalized_command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    if result.returncode == 0:
        return
    stderr = (result.stderr or "").strip()
    details = "\n".join(line for line in stderr.splitlines() if line.strip()) or f"退出码：{result.returncode}"
    raise RuntimeError(f"{description}\n{details}")
