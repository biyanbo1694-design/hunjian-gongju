from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from storyboard_mix_lite.constants import (
    DEFAULT_DURATION_MODE,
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
)


@dataclass(slots=True)
class StoryboardFolder:
    name: str
    path: Path


@dataclass(slots=True)
class StickerItem:
    path: str
    x: float = DEFAULT_STICKER_X
    y: float = DEFAULT_STICKER_Y
    scale: float = DEFAULT_STICKER_SCALE
    opacity: int = DEFAULT_STICKER_OPACITY
    start_time: float = DEFAULT_STICKER_START
    end_time: float = DEFAULT_STICKER_END
    animation: str = DEFAULT_STICKER_ANIMATION
    name: str = ""


@dataclass(slots=True)
class AppState:
    storyboard_count: int = 3
    selected_folder_names: list[str] = field(default_factory=list)
    preview_target: str = "auto"
    audio_path: str = ""
    mix_count: int = 3
    duration_mode: str = DEFAULT_DURATION_MODE
    segment_duration: float = DEFAULT_SEGMENT_DURATION
    segment_duration_min: float = DEFAULT_SEGMENT_DURATION_MIN
    segment_duration_max: float = DEFAULT_SEGMENT_DURATION_MAX
    transition_effect: str = DEFAULT_TRANSITION_EFFECT
    transition_duration: float = DEFAULT_TRANSITION_DURATION
    subtitle_mode: str = DEFAULT_SUBTITLE_MODE
    subtitle_position: str = DEFAULT_SUBTITLE_POSITION
    subtitle_custom_x: float = DEFAULT_SUBTITLE_CUSTOM_X
    subtitle_custom_y: float = DEFAULT_SUBTITLE_CUSTOM_Y
    subtitle_safe_margin: float = DEFAULT_SUBTITLE_SAFE_MARGIN
    subtitle_region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK
    subtitle_show_safe_zone: bool = DEFAULT_SUBTITLE_SHOW_SAFE_ZONE
    subtitle_font_size: int = DEFAULT_SUBTITLE_FONT_SIZE
    subtitle_template_category: str = "all"
    subtitle_template_strength: str = "all"
    subtitle_template_id: str = DEFAULT_SUBTITLE_TEMPLATE_ID
    subtitle_last_template_id: str = DEFAULT_SUBTITLE_TEMPLATE_ID
    subtitle_recent_template_ids: list[str] = field(default_factory=list)
    subtitle_favorite_template_ids: list[str] = field(default_factory=list)
    subtitle_bold: bool = DEFAULT_SUBTITLE_BOLD
    subtitle_letter_spacing: float = DEFAULT_SUBTITLE_LETTER_SPACING
    subtitle_text_color: str = DEFAULT_SUBTITLE_TEXT_COLOR
    subtitle_outline_color: str = DEFAULT_SUBTITLE_OUTLINE_COLOR
    subtitle_outline_width: int = DEFAULT_SUBTITLE_OUTLINE_WIDTH
    subtitle_background_enabled: bool = DEFAULT_SUBTITLE_BACKGROUND_ENABLED
    subtitle_background_color: str = DEFAULT_SUBTITLE_BACKGROUND_COLOR
    subtitle_background_opacity: int = DEFAULT_SUBTITLE_BACKGROUND_OPACITY
    subtitle_shadow_enabled: bool = DEFAULT_SUBTITLE_SHADOW_ENABLED
    subtitle_shadow_color: str = DEFAULT_SUBTITLE_SHADOW_COLOR
    subtitle_shadow_opacity: int = DEFAULT_SUBTITLE_SHADOW_OPACITY
    subtitle_shadow_offset: int = DEFAULT_SUBTITLE_SHADOW_OFFSET
    subtitle_script_text: str = ""
    subtitle_cues: list[tuple[float, float, str]] = field(default_factory=list)
    stickers: list[StickerItem] = field(default_factory=list)
    preview_timestamp: float = DEFAULT_PREVIEW_TIMESTAMP
    output_dir: str = ""


@dataclass(slots=True)
class MixRequest:
    task_name: str
    storyboard_folders: list[StoryboardFolder]
    audio_path: Path | None
    mix_count: int
    output_dir: Path
    duration_mode: str = DEFAULT_DURATION_MODE
    segment_duration: float = DEFAULT_SEGMENT_DURATION
    segment_duration_min: float = DEFAULT_SEGMENT_DURATION_MIN
    segment_duration_max: float = DEFAULT_SEGMENT_DURATION_MAX
    transition_effect: str = DEFAULT_TRANSITION_EFFECT
    transition_duration: float = DEFAULT_TRANSITION_DURATION
    subtitle_mode: str = DEFAULT_SUBTITLE_MODE
    subtitle_position: str = DEFAULT_SUBTITLE_POSITION
    subtitle_custom_x: float = DEFAULT_SUBTITLE_CUSTOM_X
    subtitle_custom_y: float = DEFAULT_SUBTITLE_CUSTOM_Y
    subtitle_safe_margin: float = DEFAULT_SUBTITLE_SAFE_MARGIN
    subtitle_region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK
    subtitle_font_size: int = DEFAULT_SUBTITLE_FONT_SIZE
    subtitle_template_id: str = DEFAULT_SUBTITLE_TEMPLATE_ID
    subtitle_bold: bool = DEFAULT_SUBTITLE_BOLD
    subtitle_letter_spacing: float = DEFAULT_SUBTITLE_LETTER_SPACING
    subtitle_text_color: str = DEFAULT_SUBTITLE_TEXT_COLOR
    subtitle_outline_color: str = DEFAULT_SUBTITLE_OUTLINE_COLOR
    subtitle_outline_width: int = DEFAULT_SUBTITLE_OUTLINE_WIDTH
    subtitle_background_enabled: bool = DEFAULT_SUBTITLE_BACKGROUND_ENABLED
    subtitle_background_color: str = DEFAULT_SUBTITLE_BACKGROUND_COLOR
    subtitle_background_opacity: int = DEFAULT_SUBTITLE_BACKGROUND_OPACITY
    subtitle_shadow_enabled: bool = DEFAULT_SUBTITLE_SHADOW_ENABLED
    subtitle_shadow_color: str = DEFAULT_SUBTITLE_SHADOW_COLOR
    subtitle_shadow_opacity: int = DEFAULT_SUBTITLE_SHADOW_OPACITY
    subtitle_shadow_offset: int = DEFAULT_SUBTITLE_SHADOW_OFFSET
    subtitle_script_text: str = ""
    subtitle_cues: list[tuple[float, float, str]] = field(default_factory=list)
    stickers: list[StickerItem] = field(default_factory=list)
    preview_timestamp: float = DEFAULT_PREVIEW_TIMESTAMP


@dataclass(slots=True)
class SegmentResult:
    storyboard_name: str
    source_path: Path
    target_duration: float
    actual_duration: float
    is_image: bool
    start_time: float


@dataclass(slots=True)
class OutputResult:
    index: int
    output_path: Path
    segments: list[SegmentResult]
    transition_effect_used: str
    transition_duration_used: float
    subtitle_file: Path | None
    preview_image: Path | None


@dataclass(slots=True)
class RenderSummary:
    task_name: str
    export_dir: Path
    manifest_path: Path
    outputs: list[OutputResult]


@dataclass(slots=True)
class TransitionPreviewSummary:
    output_path: Path
    source_storyboards: list[str]
    transition_effect_used: str
    transition_duration_used: float
