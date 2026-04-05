from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from storyboard_mix_lite.constants import (
    DEFAULT_DURATION_MODE,
    DEFAULT_MIX_COUNT,
    DEFAULT_PREVIEW_TIMESTAMP,
    DEFAULT_SEGMENT_DURATION,
    DEFAULT_SEGMENT_DURATION_MAX,
    DEFAULT_SEGMENT_DURATION_MIN,
    DEFAULT_STICKER_ANIMATION,
    DEFAULT_STICKER_END,
    DEFAULT_STICKER_OPACITY,
    DEFAULT_STICKER_SCALE,
    DEFAULT_STICKER_START,
    DEFAULT_STICKER_X,
    DEFAULT_STICKER_Y,
    DEFAULT_STORYBOARD_COUNT,
    DEFAULT_SUBTITLE_BACKGROUND_COLOR,
    DEFAULT_SUBTITLE_BACKGROUND_ENABLED,
    DEFAULT_SUBTITLE_BACKGROUND_OPACITY,
    DEFAULT_SUBTITLE_BOLD,
    DEFAULT_SUBTITLE_CUSTOM_X,
    DEFAULT_SUBTITLE_CUSTOM_Y,
    DEFAULT_SUBTITLE_FONT_SIZE,
    DEFAULT_SUBTITLE_LETTER_SPACING,
    DEFAULT_SUBTITLE_MODE,
    DEFAULT_SUBTITLE_OUTLINE_COLOR,
    DEFAULT_SUBTITLE_OUTLINE_WIDTH,
    DEFAULT_SUBTITLE_POSITION,
    DEFAULT_SUBTITLE_REGION_LOCK,
    DEFAULT_SUBTITLE_SAFE_MARGIN,
    DEFAULT_SUBTITLE_SHADOW_COLOR,
    DEFAULT_SUBTITLE_SHADOW_ENABLED,
    DEFAULT_SUBTITLE_SHADOW_OFFSET,
    DEFAULT_SUBTITLE_SHADOW_OPACITY,
    DEFAULT_SUBTITLE_SHOW_SAFE_ZONE,
    DEFAULT_SUBTITLE_TEMPLATE_ID,
    DEFAULT_SUBTITLE_TEXT_COLOR,
    DEFAULT_TRANSITION_DURATION,
    DEFAULT_TRANSITION_EFFECT,
    RECENT_SUBTITLE_TEMPLATE_LIMIT,
    SUBTITLE_TEMPLATE_CATEGORY_ID_BY_LABEL,
    SUBTITLE_TEMPLATE_MAP,
    SUBTITLE_REGION_LOCK_OPTIONS,
    SUBTITLE_TEMPLATE_STRENGTH_OPTIONS,
)
from storyboard_mix_lite.models import AppState, StickerItem, StoryboardFolder

APP_STATE_SCHEMA_VERSION = 7


class WorkspacePaths:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()

    @property
    def config_dir(self) -> Path:
        return self.root / "config"

    @property
    def exports_dir(self) -> Path:
        return self.root / "exports"

    @property
    def temp_dir(self) -> Path:
        return self.root / "temp"

    @property
    def storyboards_dir(self) -> Path:
        return self.root / "storyboards"

    @property
    def app_state_path(self) -> Path:
        return self.config_dir / "app_state.json"

    @property
    def folders_path(self) -> Path:
        return self.config_dir / "folders.json"

    @property
    def media_index_path(self) -> Path:
        return self.config_dir / "media_index.db"

    def ensure(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.storyboards_dir.mkdir(parents=True, exist_ok=True)


def load_storyboard_folders(paths: WorkspacePaths) -> list[StoryboardFolder]:
    paths.ensure()
    if not paths.folders_path.exists():
        return []
    try:
        payload = json.loads(paths.folders_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    folders: list[StoryboardFolder] = []
    for item in payload.get("storyboard_folders", []):
        if not isinstance(item, dict):
            continue
        path_value = str(item.get("path", "")).strip()
        name_value = str(item.get("name", "")).strip()
        if not path_value or not name_value:
            continue
        folder_path = Path(path_value).resolve()
        if folder_path.exists():
            folders.append(StoryboardFolder(name=name_value, path=folder_path))
    return folders


def save_storyboard_folders(paths: WorkspacePaths, folders: list[StoryboardFolder]) -> None:
    paths.ensure()
    payload = {
        "storyboard_folders": [
            {
                "name": folder.name,
                "path": str(folder.path),
            }
            for folder in folders
        ]
    }
    paths.folders_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _default_app_state(paths: WorkspacePaths) -> AppState:
    return AppState(
        storyboard_count=DEFAULT_STORYBOARD_COUNT,
        mix_count=DEFAULT_MIX_COUNT,
        preview_target="auto",
        duration_mode=DEFAULT_DURATION_MODE,
        segment_duration=DEFAULT_SEGMENT_DURATION,
        segment_duration_min=DEFAULT_SEGMENT_DURATION_MIN,
        segment_duration_max=DEFAULT_SEGMENT_DURATION_MAX,
        transition_effect=DEFAULT_TRANSITION_EFFECT,
        transition_duration=DEFAULT_TRANSITION_DURATION,
        subtitle_mode=DEFAULT_SUBTITLE_MODE,
        subtitle_position=DEFAULT_SUBTITLE_POSITION,
        subtitle_custom_x=DEFAULT_SUBTITLE_CUSTOM_X,
        subtitle_custom_y=DEFAULT_SUBTITLE_CUSTOM_Y,
        subtitle_safe_margin=DEFAULT_SUBTITLE_SAFE_MARGIN,
        subtitle_region_lock=DEFAULT_SUBTITLE_REGION_LOCK,
        subtitle_show_safe_zone=DEFAULT_SUBTITLE_SHOW_SAFE_ZONE,
        subtitle_font_size=DEFAULT_SUBTITLE_FONT_SIZE,
        subtitle_template_category="all",
        subtitle_template_strength="all",
        subtitle_template_id=DEFAULT_SUBTITLE_TEMPLATE_ID,
        subtitle_last_template_id=DEFAULT_SUBTITLE_TEMPLATE_ID,
        subtitle_recent_template_ids=[],
        subtitle_favorite_template_ids=[],
        subtitle_bold=DEFAULT_SUBTITLE_BOLD,
        subtitle_letter_spacing=DEFAULT_SUBTITLE_LETTER_SPACING,
        subtitle_text_color=DEFAULT_SUBTITLE_TEXT_COLOR,
        subtitle_outline_color=DEFAULT_SUBTITLE_OUTLINE_COLOR,
        subtitle_outline_width=DEFAULT_SUBTITLE_OUTLINE_WIDTH,
        subtitle_background_enabled=DEFAULT_SUBTITLE_BACKGROUND_ENABLED,
        subtitle_background_color=DEFAULT_SUBTITLE_BACKGROUND_COLOR,
        subtitle_background_opacity=DEFAULT_SUBTITLE_BACKGROUND_OPACITY,
        subtitle_shadow_enabled=DEFAULT_SUBTITLE_SHADOW_ENABLED,
        subtitle_shadow_color=DEFAULT_SUBTITLE_SHADOW_COLOR,
        subtitle_shadow_opacity=DEFAULT_SUBTITLE_SHADOW_OPACITY,
        subtitle_shadow_offset=DEFAULT_SUBTITLE_SHADOW_OFFSET,
        subtitle_script_text="",
        subtitle_cues=[],
        stickers=[],
        preview_timestamp=DEFAULT_PREVIEW_TIMESTAMP,
        output_dir=str(paths.exports_dir),
    )


def _safe_int(value: object, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value: object, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_str(value: object, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _safe_bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _clamp_percent(value: object, default: float) -> float:
    return max(0.0, min(100.0, _safe_float(value, default)))


def _clamp_safe_margin(value: object, default: float) -> float:
    return max(0.0, min(20.0, _safe_float(value, default)))


def _normalize_app_state_payload(payload: object) -> dict[str, object]:
    if not isinstance(payload, dict):
        return {}
    normalized = dict(payload.get("data", payload)) if isinstance(payload.get("data", payload), dict) else dict(payload)
    normalized["schema_version"] = max(1, _safe_int(normalized.get("schema_version"), _safe_int(payload.get("schema_version"), 1)))
    return normalized


def _load_stickers(payload: object) -> list[StickerItem]:
    if not isinstance(payload, list):
        return []
    stickers: list[StickerItem] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        path_value = _safe_str(item.get("path", "")).strip()
        if not path_value:
            continue
        stickers.append(
            StickerItem(
                path=path_value,
                x=_safe_float(item.get("x"), DEFAULT_STICKER_X),
                y=_safe_float(item.get("y"), DEFAULT_STICKER_Y),
                scale=_safe_float(item.get("scale"), DEFAULT_STICKER_SCALE),
                opacity=_safe_int(item.get("opacity"), DEFAULT_STICKER_OPACITY),
                start_time=_safe_float(item.get("start_time"), DEFAULT_STICKER_START),
                end_time=_safe_float(item.get("end_time"), DEFAULT_STICKER_END),
                animation=_safe_str(item.get("animation"), DEFAULT_STICKER_ANIMATION),
                name=_safe_str(item.get("name", "")),
            )
        )
    return stickers


def _load_subtitle_cues(payload: object) -> list[tuple[float, float, str]]:
    if not isinstance(payload, list):
        return []
    cues: list[tuple[float, float, str]] = []
    for item in payload:
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            continue
        start = _safe_float(item[0], 0.0)
        end = _safe_float(item[1], start + 0.2)
        text = _safe_str(item[2]).strip()
        if not text:
            continue
        cues.append((start, max(end, start + 0.2), text))
    return cues


def load_app_state(paths: WorkspacePaths) -> AppState:
    paths.ensure()
    if not paths.app_state_path.exists():
        return _default_app_state(paths)
    try:
        payload = json.loads(paths.app_state_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return _default_app_state(paths)
    payload = _normalize_app_state_payload(payload)
    stickers_payload = list(payload.get("stickers", []))
    if not stickers_payload and payload.get("sticker_path"):
        stickers_payload = [
            {
                "path": str(payload.get("sticker_path", "")),
                "x": float(payload.get("sticker_x", DEFAULT_STICKER_X)),
                "y": float(payload.get("sticker_y", DEFAULT_STICKER_Y)),
                "scale": float(payload.get("sticker_scale", DEFAULT_STICKER_SCALE)),
                "opacity": int(payload.get("sticker_opacity", DEFAULT_STICKER_OPACITY)),
                "start_time": float(payload.get("sticker_start_time", DEFAULT_STICKER_START)),
                "end_time": float(payload.get("sticker_end_time", DEFAULT_STICKER_END)),
                "animation": str(payload.get("sticker_animation", DEFAULT_STICKER_ANIMATION)),
                "name": "",
            }
        ]
    selected_folder_names = payload.get("selected_folder_names", [])
    if not isinstance(selected_folder_names, list):
        selected_folder_names = []
    subtitle_script_text = _safe_str(payload.get("subtitle_script_text", ""))
    subtitle_cues = _load_subtitle_cues(payload.get("subtitle_cues", []))
    subtitle_mode = _safe_str(payload.get("subtitle_mode"), DEFAULT_SUBTITLE_MODE)
    if subtitle_mode == "auto":
        subtitle_mode = "script" if subtitle_script_text.strip() or subtitle_cues else DEFAULT_SUBTITLE_MODE
    raw_template_category = _safe_str(payload.get("subtitle_template_category"), "all")
    subtitle_template_category = SUBTITLE_TEMPLATE_CATEGORY_ID_BY_LABEL.get(raw_template_category, raw_template_category)
    valid_strength_values = {value for _label, value in SUBTITLE_TEMPLATE_STRENGTH_OPTIONS}
    subtitle_template_strength = _safe_str(payload.get("subtitle_template_strength"), "all")
    if subtitle_template_strength not in valid_strength_values:
        subtitle_template_strength = "all"
    valid_region_lock_values = {value for _label, value in SUBTITLE_REGION_LOCK_OPTIONS}
    subtitle_region_lock = _safe_str(payload.get("subtitle_region_lock"), DEFAULT_SUBTITLE_REGION_LOCK)
    if subtitle_region_lock not in valid_region_lock_values:
        subtitle_region_lock = DEFAULT_SUBTITLE_REGION_LOCK
    raw_recent_template_ids = payload.get("subtitle_recent_template_ids", [])
    recent_template_ids: list[str] = []
    if isinstance(raw_recent_template_ids, list):
        for item in raw_recent_template_ids:
            template_id = _safe_str(item).strip()
            if (
                template_id
                and template_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and template_id in SUBTITLE_TEMPLATE_MAP
                and template_id not in recent_template_ids
            ):
                recent_template_ids.append(template_id)
            if len(recent_template_ids) >= RECENT_SUBTITLE_TEMPLATE_LIMIT:
                break
    raw_favorite_template_ids = payload.get("subtitle_favorite_template_ids", [])
    favorite_template_ids: list[str] = []
    if isinstance(raw_favorite_template_ids, list):
        for item in raw_favorite_template_ids:
            template_id = _safe_str(item).strip()
            if (
                template_id
                and template_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and template_id in SUBTITLE_TEMPLATE_MAP
                and template_id not in favorite_template_ids
            ):
                favorite_template_ids.append(template_id)
    return AppState(
        storyboard_count=max(1, _safe_int(payload.get("storyboard_count"), DEFAULT_STORYBOARD_COUNT)),
        selected_folder_names=[_safe_str(item).strip() for item in selected_folder_names if _safe_str(item).strip()],
        preview_target=_safe_str(payload.get("preview_target"), "auto"),
        audio_path=_safe_str(payload.get("audio_path", "")),
        mix_count=max(1, _safe_int(payload.get("mix_count"), DEFAULT_MIX_COUNT)),
        duration_mode=_safe_str(payload.get("duration_mode"), DEFAULT_DURATION_MODE),
        segment_duration=_safe_float(payload.get("segment_duration"), DEFAULT_SEGMENT_DURATION),
        segment_duration_min=_safe_float(payload.get("segment_duration_min"), DEFAULT_SEGMENT_DURATION_MIN),
        segment_duration_max=_safe_float(payload.get("segment_duration_max"), DEFAULT_SEGMENT_DURATION_MAX),
        transition_effect=_safe_str(payload.get("transition_effect"), DEFAULT_TRANSITION_EFFECT),
        transition_duration=_safe_float(payload.get("transition_duration"), DEFAULT_TRANSITION_DURATION),
        subtitle_mode=subtitle_mode,
        subtitle_position=_safe_str(payload.get("subtitle_position"), DEFAULT_SUBTITLE_POSITION),
        subtitle_custom_x=_clamp_percent(payload.get("subtitle_custom_x"), DEFAULT_SUBTITLE_CUSTOM_X),
        subtitle_custom_y=_clamp_percent(payload.get("subtitle_custom_y"), DEFAULT_SUBTITLE_CUSTOM_Y),
        subtitle_safe_margin=_clamp_safe_margin(payload.get("subtitle_safe_margin"), DEFAULT_SUBTITLE_SAFE_MARGIN),
        subtitle_region_lock=subtitle_region_lock,
        subtitle_show_safe_zone=_safe_bool(payload.get("subtitle_show_safe_zone"), DEFAULT_SUBTITLE_SHOW_SAFE_ZONE),
        subtitle_font_size=max(1, _safe_int(payload.get("subtitle_font_size"), DEFAULT_SUBTITLE_FONT_SIZE)),
        subtitle_template_category=subtitle_template_category,
        subtitle_template_strength=subtitle_template_strength,
        subtitle_template_id=_safe_str(payload.get("subtitle_template_id"), DEFAULT_SUBTITLE_TEMPLATE_ID),
        subtitle_last_template_id=_safe_str(
            payload.get("subtitle_last_template_id"),
            _safe_str(payload.get("subtitle_template_id"), DEFAULT_SUBTITLE_TEMPLATE_ID),
        ),
        subtitle_recent_template_ids=recent_template_ids,
        subtitle_favorite_template_ids=favorite_template_ids,
        subtitle_bold=_safe_bool(payload.get("subtitle_bold"), DEFAULT_SUBTITLE_BOLD),
        subtitle_letter_spacing=_safe_float(payload.get("subtitle_letter_spacing"), DEFAULT_SUBTITLE_LETTER_SPACING),
        subtitle_text_color=_safe_str(payload.get("subtitle_text_color"), DEFAULT_SUBTITLE_TEXT_COLOR),
        subtitle_outline_color=_safe_str(payload.get("subtitle_outline_color"), DEFAULT_SUBTITLE_OUTLINE_COLOR),
        subtitle_outline_width=max(1, _safe_int(payload.get("subtitle_outline_width"), DEFAULT_SUBTITLE_OUTLINE_WIDTH)),
        subtitle_background_enabled=_safe_bool(
            payload.get("subtitle_background_enabled"), DEFAULT_SUBTITLE_BACKGROUND_ENABLED
        ),
        subtitle_background_color=_safe_str(payload.get("subtitle_background_color"), DEFAULT_SUBTITLE_BACKGROUND_COLOR),
        subtitle_background_opacity=_safe_int(
            payload.get("subtitle_background_opacity"), DEFAULT_SUBTITLE_BACKGROUND_OPACITY
        ),
        subtitle_shadow_enabled=_safe_bool(payload.get("subtitle_shadow_enabled"), DEFAULT_SUBTITLE_SHADOW_ENABLED),
        subtitle_shadow_color=_safe_str(payload.get("subtitle_shadow_color"), DEFAULT_SUBTITLE_SHADOW_COLOR),
        subtitle_shadow_opacity=_safe_int(payload.get("subtitle_shadow_opacity"), DEFAULT_SUBTITLE_SHADOW_OPACITY),
        subtitle_shadow_offset=_safe_int(payload.get("subtitle_shadow_offset"), DEFAULT_SUBTITLE_SHADOW_OFFSET),
        subtitle_script_text=subtitle_script_text,
        subtitle_cues=subtitle_cues,
        stickers=_load_stickers(stickers_payload),
        preview_timestamp=_safe_float(payload.get("preview_timestamp"), DEFAULT_PREVIEW_TIMESTAMP),
        output_dir=_safe_str(payload.get("output_dir"), str(paths.exports_dir)),
    )


def save_app_state(paths: WorkspacePaths, state: AppState) -> None:
    paths.ensure()
    payload = asdict(state)
    payload["schema_version"] = APP_STATE_SCHEMA_VERSION
    paths.app_state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def media_index_file_count(paths: WorkspacePaths, folder: Path | str) -> int:
    index_path = paths.media_index_path
    if not index_path.exists():
        return 0
    folder_path = str(Path(folder).resolve())
    try:
        with sqlite3.connect(index_path) as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM visual_media WHERE folder_path = ?",
                (folder_path,),
            ).fetchone()
    except sqlite3.Error:
        return 0
    return int(row[0]) if row else 0
