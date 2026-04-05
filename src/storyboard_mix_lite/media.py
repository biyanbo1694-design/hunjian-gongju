from __future__ import annotations

import json
import math
import sqlite3
import subprocess
from dataclasses import dataclass
from pathlib import Path

from storyboard_mix_lite.constants import (
    AUDIO_EXTENSIONS,
    DEFAULT_PREVIEW_TIMESTAMP,
    IMAGE_EXTENSIONS,
    VIDEO_EXTENSIONS,
    VISUAL_EXTENSIONS,
)
from storyboard_mix_lite.runtime import get_media_tool_path, run_ffmpeg_command


_VISUAL_FILE_CACHE: dict[tuple[str, str], list[Path]] = {}


@dataclass(slots=True)
class VisualMediaInfo:
    width: int
    height: int
    rotation: int = 0

    @property
    def display_width(self) -> int:
        if abs(self.rotation) % 180 == 90:
            return self.height
        return self.width

    @property
    def display_height(self) -> int:
        if abs(self.rotation) % 180 == 90:
            return self.width
        return self.height

    @property
    def aspect_ratio(self) -> float:
        if self.display_height <= 0:
            return 16 / 9
        return self.display_width / self.display_height

    @property
    def aspect_label(self) -> str:
        width = max(1, int(self.display_width))
        height = max(1, int(self.display_height))
        divisor = math.gcd(width, height)
        return f"{width // divisor}:{height // divisor}"

    @property
    def resolution_label(self) -> str:
        return f"{self.display_width}x{self.display_height}"


def is_image_path(path: Path | str) -> bool:
    return Path(path).suffix.lower() in IMAGE_EXTENSIONS


def is_video_path(path: Path | str) -> bool:
    return Path(path).suffix.lower() in VIDEO_EXTENSIONS


def is_visual_path(path: Path | str) -> bool:
    return Path(path).suffix.lower() in VISUAL_EXTENSIONS


def is_audio_path(path: Path | str) -> bool:
    return Path(path).suffix.lower() in AUDIO_EXTENSIONS


def clear_visual_file_cache(folder: Path | str | None = None) -> None:
    if folder is None:
        _VISUAL_FILE_CACHE.clear()
        return
    folder_key = str(Path(folder).resolve())
    for cache_key in [key for key in _VISUAL_FILE_CACHE if key[0] == folder_key]:
        _VISUAL_FILE_CACHE.pop(cache_key, None)


def discover_visual_files(
    folder: Path | str,
    *,
    use_cache: bool = True,
    index_db_path: Path | str | None = None,
) -> list[Path]:
    root = Path(folder).resolve()
    normalized_index_path = str(Path(index_db_path).resolve()) if index_db_path else ""
    cache_key = (str(root), normalized_index_path)
    if use_cache and cache_key in _VISUAL_FILE_CACHE:
        return list(_VISUAL_FILE_CACHE[cache_key])

    if normalized_index_path:
        files = _discover_visual_files_from_index(root, Path(normalized_index_path))
    else:
        files = _scan_visual_files_from_disk(root)

    _VISUAL_FILE_CACHE[cache_key] = files
    return list(files)


def _scan_visual_files_from_disk(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file() and is_visual_path(path))


def _discover_visual_files_from_index(root: Path, index_db_path: Path) -> list[Path]:
    try:
        _sync_visual_index(root, index_db_path)
        files = _read_indexed_visual_files(root, index_db_path)
        if files:
            return files
    except (OSError, sqlite3.Error):
        pass
    return _scan_visual_files_from_disk(root)


def _connect_index_db(index_db_path: Path) -> sqlite3.Connection:
    index_db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(index_db_path)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=NORMAL")
    return connection


def _ensure_media_index_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS visual_media (
            file_path TEXT PRIMARY KEY,
            folder_path TEXT NOT NULL,
            relative_path TEXT NOT NULL,
            file_name TEXT NOT NULL,
            extension TEXT NOT NULL,
            is_image INTEGER NOT NULL,
            size_bytes INTEGER NOT NULL,
            modified_ns INTEGER NOT NULL,
            duration REAL NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            rotation INTEGER NOT NULL,
            indexed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_visual_media_folder
        ON visual_media(folder_path, relative_path)
        """
    )


def _sync_visual_index(root: Path, index_db_path: Path) -> None:
    current_files = _scan_visual_files_from_disk(root)
    current_lookup = {
        path: (
            int(getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000))),
            int(stat.st_size),
        )
        for path in current_files
        for stat in [path.stat()]
    }

    with _connect_index_db(index_db_path) as connection:
        _ensure_media_index_schema(connection)
        folder_path = str(root)
        rows = connection.execute(
            "SELECT file_path, modified_ns, size_bytes FROM visual_media WHERE folder_path = ?",
            (folder_path,),
        ).fetchall()
        existing = {
            Path(str(file_path)).resolve(): (int(modified_ns), int(size_bytes))
            for file_path, modified_ns, size_bytes in rows
        }

        current_paths = {str(path) for path in current_files}
        existing_paths = {str(path) for path in existing}
        removed_paths = sorted(existing_paths - current_paths)
        if removed_paths:
            connection.executemany(
                "DELETE FROM visual_media WHERE file_path = ?",
                [(path,) for path in removed_paths],
            )

        for path in current_files:
            modified_ns, size_bytes = current_lookup[path]
            if existing.get(path) == (modified_ns, size_bytes):
                continue

            duration = 0.0
            width = 0
            height = 0
            rotation = 0
            try:
                media_info = probe_visual_info(path)
                width = media_info.width
                height = media_info.height
                rotation = media_info.rotation
            except Exception:
                pass
            if not is_image_path(path):
                try:
                    duration = probe_duration(path)
                except Exception:
                    duration = 0.0

            try:
                relative_path = path.relative_to(root).as_posix()
            except ValueError:
                relative_path = path.name

            connection.execute(
                """
                INSERT INTO visual_media (
                    file_path, folder_path, relative_path, file_name, extension, is_image,
                    size_bytes, modified_ns, duration, width, height, rotation, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(file_path) DO UPDATE SET
                    folder_path = excluded.folder_path,
                    relative_path = excluded.relative_path,
                    file_name = excluded.file_name,
                    extension = excluded.extension,
                    is_image = excluded.is_image,
                    size_bytes = excluded.size_bytes,
                    modified_ns = excluded.modified_ns,
                    duration = excluded.duration,
                    width = excluded.width,
                    height = excluded.height,
                    rotation = excluded.rotation,
                    indexed_at = CURRENT_TIMESTAMP
                """,
                (
                    str(path),
                    folder_path,
                    relative_path,
                    path.name,
                    path.suffix.lower(),
                    1 if is_image_path(path) else 0,
                    size_bytes,
                    modified_ns,
                    float(duration),
                    int(width),
                    int(height),
                    int(rotation),
                ),
            )


def _read_indexed_visual_files(root: Path, index_db_path: Path) -> list[Path]:
    with _connect_index_db(index_db_path) as connection:
        _ensure_media_index_schema(connection)
        rows = connection.execute(
            "SELECT file_path FROM visual_media WHERE folder_path = ? ORDER BY relative_path COLLATE NOCASE",
            (str(root),),
        ).fetchall()
    files: list[Path] = []
    for (file_path,) in rows:
        path = Path(str(file_path)).resolve()
        if path.exists() and path.is_file():
            files.append(path)
    return files


def ensure_media_tools() -> None:
    for tool in ["ffmpeg", "ffprobe"]:
        tool_path = get_media_tool_path(tool)
        subprocess.run([tool_path, "-version"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe_duration(path: Path | str) -> float:
    media_path = Path(path).resolve()
    if is_image_path(media_path):
        return 0.0

    result = subprocess.run(
        [
            get_media_tool_path("ffprobe"),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(media_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    payload = json.loads(result.stdout)
    duration = payload.get("format", {}).get("duration")
    return float(duration or 0.0)


def probe_visual_info(path: Path | str) -> VisualMediaInfo:
    media_path = Path(path).resolve()
    result = subprocess.run(
        [
            get_media_tool_path("ffprobe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height:stream_tags=rotate:stream_side_data=rotation",
            "-of",
            "json",
            str(media_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    payload = json.loads(result.stdout)
    streams = payload.get("streams", [])
    if not streams:
        raise ValueError(f"无法读取素材尺寸信息：{media_path}")
    stream = streams[0]
    width = int(stream.get("width") or 0)
    height = int(stream.get("height") or 0)
    if width <= 0 or height <= 0:
        raise ValueError(f"素材尺寸信息无效：{media_path}")

    rotation = 0
    tags = stream.get("tags", {})
    if isinstance(tags, dict):
        try:
            rotation = int(float(tags.get("rotate", 0)))
        except (TypeError, ValueError):
            rotation = 0

    if rotation == 0:
        for side_data in stream.get("side_data_list", []):
            try:
                rotation = int(float(side_data.get("rotation", 0)))
                if rotation:
                    break
            except (AttributeError, TypeError, ValueError):
                continue

    return VisualMediaInfo(width=width, height=height, rotation=rotation)


def prepare_preview_image(
    source_path: Path | str,
    output_path: Path | str,
    timestamp: float = DEFAULT_PREVIEW_TIMESTAMP,
) -> Path:
    source = Path(source_path).resolve()
    if is_image_path(source):
        return source

    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_timestamp = max(0.0, float(timestamp))

    commands = [
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-ss",
            f"{safe_timestamp:.3f}",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(target),
        ],
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(target),
        ],
    ]
    last_error: Exception | None = None
    for command in commands:
        try:
            run_ffmpeg_command(command, description=f"无法为素材生成预览图：{source.name}")
            if target.exists():
                return target
        except Exception as exc:
            last_error = exc

    if last_error is not None:
        raise last_error
    raise ValueError(f"无法为素材生成预览图：{source}")
