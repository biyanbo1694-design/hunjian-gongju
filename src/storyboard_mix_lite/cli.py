from __future__ import annotations

import json
from pathlib import Path

from storyboard_mix_lite.constants import (
    DEFAULT_DURATION_MODE,
    DEFAULT_MIX_COUNT,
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
    DEFAULT_SUBTITLE_TEMPLATE_ID,
    DEFAULT_SUBTITLE_TEXT_COLOR,
    DEFAULT_TRANSITION_DURATION,
    DEFAULT_TRANSITION_EFFECT,
    SUBTITLE_BACKGROUND_COLOR_OPTIONS,
    SUBTITLE_OUTLINE_COLOR_OPTIONS,
    SUBTITLE_SHADOW_COLOR_OPTIONS,
    SUBTITLE_STYLE_TEMPLATES,
    SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID,
    SUBTITLE_TEXT_COLOR_OPTIONS,
)
from storyboard_mix_lite.engine import render_storyboard_mix, render_transition_preview
from storyboard_mix_lite.models import MixRequest, StickerItem, StoryboardFolder
from storyboard_mix_lite.runtime import get_media_tool_path, run_ffmpeg_command
from storyboard_mix_lite.storage import WorkspacePaths, media_index_file_count
from storyboard_mix_lite.subtitle import SubtitleCue, write_ass_file
from storyboard_mix_lite.ui_smoke import run_layout_smoke


def run_cli_mix(config_path: Path, workspace_root: Path) -> int:
    workspace = WorkspacePaths(workspace_root)
    workspace.ensure()
    payload = json.loads(config_path.read_text(encoding="utf-8-sig"))
    request = _build_request_from_payload(payload, workspace)

    def _progress(message: str, current: int, total: int) -> None:
        total_safe = max(total, 1)
        print(f"[{current}/{total_safe}] {message}")

    summary = render_storyboard_mix(request, workspace, progress_callback=_progress)
    print(f"导出完成：{summary.export_dir}")
    print(f"清单文件：{summary.manifest_path}")
    return 0


def run_cli_self_check(workspace_root: Path) -> int:
    workspace = WorkspacePaths(workspace_root)
    workspace.ensure()
    _validate_subtitle_template_consistency()
    check_root = workspace.root / "self_check"
    storyboards_root = check_root / "storyboards"
    audio_root = check_root / "audio"
    output_root = check_root / "outputs"
    storyboards_root.mkdir(parents=True, exist_ok=True)
    audio_root.mkdir(parents=True, exist_ok=True)
    output_root.mkdir(parents=True, exist_ok=True)

    folder_a = storyboards_root / "A"
    folder_b = storyboards_root / "B"
    folder_a.mkdir(parents=True, exist_ok=True)
    folder_b.mkdir(parents=True, exist_ok=True)
    clip_a = folder_a / "a.mp4"
    clip_b = folder_b / "b.mp4"
    audio = audio_root / "voice.wav"

    _generate_color_clip(clip_a, "0x1F6FEB", 2.2)
    _generate_color_clip(clip_b, "0x1E9E58", 2.2)
    _generate_sine_audio(audio, 6.0)

    request = MixRequest(
        task_name="self_check",
        storyboard_folders=[
            StoryboardFolder(name="A", path=folder_a),
            StoryboardFolder(name="B", path=folder_b),
        ],
        audio_path=audio,
        mix_count=1,
        output_dir=output_root,
        duration_mode="fixed",
        segment_duration=1.8,
        transition_effect="fade",
        transition_duration=0.35,
        subtitle_mode="script",
        subtitle_script_text="第一句测试字幕。第二句测试字幕。第三句测试字幕。",
    )
    preview_summary = render_transition_preview(request, workspace)
    if not preview_summary.output_path.exists():
        raise RuntimeError("转场预览自检失败：未生成预览视频。")
    summary = render_storyboard_mix(request, workspace)
    if not summary.manifest_path.exists():
        raise RuntimeError("导出自检失败：manifest.json 未生成。")
    if not summary.outputs or not summary.outputs[0].output_path.exists():
        raise RuntimeError("导出自检失败：未生成成片。")
    indexed_count = media_index_file_count(workspace, folder_a) + media_index_file_count(workspace, folder_b)
    if indexed_count < 2:
        raise RuntimeError("素材索引自检失败：SQLite 索引记录数量异常。")
    custom_ass = check_root / "custom_position.ass"
    write_ass_file(
        output_path=custom_ass,
        cues=[SubtitleCue(start=0.0, end=1.2, text="自定义位置测试")],
        font_size=48,
        position="custom",
        custom_x=2.0,
        custom_y=96.0,
        safe_margin_percent=10.0,
        region_lock="bottom",
    )
    custom_ass_text = custom_ass.read_text(encoding="utf-8-sig")
    if r"\an5\pos(108,1728)" not in custom_ass_text:
        raise RuntimeError("自定义字幕位置自检失败：ASS 文件未写入精确坐标。")
    run_layout_smoke(workspace.root / "self_check_ui")
    print("自检通过")
    print(f"自检导出目录：{summary.export_dir}")
    return 0


def _normalize_color_code(value: object) -> str:
    text = str(value or "").strip().upper()
    if len(text) != 7 or not text.startswith("#"):
        return ""
    if not all(char in "0123456789ABCDEF" for char in text[1:]):
        return ""
    return text


def _option_color_set(options: list[tuple[str, str]]) -> set[str]:
    return {
        color
        for _label, value in options
        for color in [_normalize_color_code(value)]
        if color
    }


def _validate_subtitle_template_consistency() -> None:
    color_sets = {
        "text_color": _option_color_set(SUBTITLE_TEXT_COLOR_OPTIONS),
        "outline_color": _option_color_set(SUBTITLE_OUTLINE_COLOR_OPTIONS),
        "background_color": _option_color_set(SUBTITLE_BACKGROUND_COLOR_OPTIONS),
        "shadow_color": _option_color_set(SUBTITLE_SHADOW_COLOR_OPTIONS),
    }
    missing: list[tuple[str, str, str]] = []
    for template in SUBTITLE_STYLE_TEMPLATES:
        template_id = str(template.get("id", ""))
        for field, allowed in color_sets.items():
            color = _normalize_color_code(template.get(field))
            if color and color not in allowed:
                missing.append((template_id, field, color))

    expected_strength_labels = {
        "light": "轻量",
        "balanced": "标准",
        "strong": "强烈",
        "title": "标题",
    }
    bad_strength_labels = [
        (strength_id, SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID.get(strength_id, ""))
        for strength_id, expected in expected_strength_labels.items()
        if SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID.get(strength_id) != expected
    ]

    if not missing and not bad_strength_labels:
        return

    details: list[str] = []
    if missing:
        details.append("模板颜色未被对应色板覆盖：")
        details.extend([f"- {template_id}.{field} = {color}" for template_id, field, color in missing[:50]])
        if len(missing) > 50:
            details.append(f"- 其余 {len(missing) - 50} 条省略")
    if bad_strength_labels:
        details.append("强度标签文案异常：")
        details.extend([f"- {strength_id} => {label}" for strength_id, label in bad_strength_labels])
    raise RuntimeError("花字模板一致性自检失败\n" + "\n".join(details))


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


def _build_request_from_payload(payload: dict[str, object], workspace: WorkspacePaths) -> MixRequest:
    if not isinstance(payload, dict):
        raise ValueError("配置文件格式错误：根节点必须是 JSON 对象。")

    task_name = str(payload.get("task_name", "cli_mix")).strip() or "cli_mix"
    storyboard_folders = _parse_storyboard_folders(payload.get("storyboards"))
    if not storyboard_folders:
        raise ValueError("配置文件缺少 storyboards。")

    audio_raw = str(payload.get("audio_path", "")).strip()
    audio_path = Path(audio_raw).resolve() if audio_raw else None
    if audio_path is not None and not audio_path.exists():
        raise ValueError(f"音频文件不存在：{audio_path}")

    output_raw = str(payload.get("output_dir", "")).strip()
    output_dir = Path(output_raw).resolve() if output_raw else workspace.exports_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    subtitle_cues: list[tuple[float, float, str]] = []
    for item in payload.get("subtitle_cues", []):  # type: ignore[arg-type]
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            continue
        start = float(item[0])
        end = float(item[1])
        text = str(item[2]).strip()
        if not text:
            continue
        subtitle_cues.append((start, max(end, start + 0.2), text))

    return MixRequest(
        task_name=task_name,
        storyboard_folders=storyboard_folders,
        audio_path=audio_path,
        mix_count=max(1, int(payload.get("mix_count", DEFAULT_MIX_COUNT))),
        output_dir=output_dir,
        duration_mode=str(payload.get("duration_mode", DEFAULT_DURATION_MODE)),
        segment_duration=float(payload.get("segment_duration", DEFAULT_SEGMENT_DURATION)),
        segment_duration_min=float(payload.get("segment_duration_min", DEFAULT_SEGMENT_DURATION_MIN)),
        segment_duration_max=float(payload.get("segment_duration_max", DEFAULT_SEGMENT_DURATION_MAX)),
        transition_effect=str(payload.get("transition_effect", DEFAULT_TRANSITION_EFFECT)),
        transition_duration=float(payload.get("transition_duration", DEFAULT_TRANSITION_DURATION)),
        subtitle_mode=str(payload.get("subtitle_mode", DEFAULT_SUBTITLE_MODE)),
        subtitle_position=str(payload.get("subtitle_position", DEFAULT_SUBTITLE_POSITION)),
        subtitle_custom_x=max(0.0, min(100.0, float(payload.get("subtitle_custom_x", DEFAULT_SUBTITLE_CUSTOM_X)))),
        subtitle_custom_y=max(0.0, min(100.0, float(payload.get("subtitle_custom_y", DEFAULT_SUBTITLE_CUSTOM_Y)))),
        subtitle_safe_margin=max(0.0, min(20.0, float(payload.get("subtitle_safe_margin", DEFAULT_SUBTITLE_SAFE_MARGIN)))),
        subtitle_region_lock=str(payload.get("subtitle_region_lock", DEFAULT_SUBTITLE_REGION_LOCK)),
        subtitle_font_size=max(1, int(payload.get("subtitle_font_size", DEFAULT_SUBTITLE_FONT_SIZE))),
        subtitle_template_id=str(payload.get("subtitle_template_id", DEFAULT_SUBTITLE_TEMPLATE_ID)),
        subtitle_bold=_safe_bool(payload.get("subtitle_bold"), DEFAULT_SUBTITLE_BOLD),
        subtitle_letter_spacing=float(payload.get("subtitle_letter_spacing", DEFAULT_SUBTITLE_LETTER_SPACING)),
        subtitle_text_color=str(payload.get("subtitle_text_color", DEFAULT_SUBTITLE_TEXT_COLOR)),
        subtitle_outline_color=str(payload.get("subtitle_outline_color", DEFAULT_SUBTITLE_OUTLINE_COLOR)),
        subtitle_outline_width=max(1, int(payload.get("subtitle_outline_width", DEFAULT_SUBTITLE_OUTLINE_WIDTH))),
        subtitle_background_enabled=_safe_bool(
            payload.get("subtitle_background_enabled"), DEFAULT_SUBTITLE_BACKGROUND_ENABLED
        ),
        subtitle_background_color=str(payload.get("subtitle_background_color", DEFAULT_SUBTITLE_BACKGROUND_COLOR)),
        subtitle_background_opacity=int(payload.get("subtitle_background_opacity", DEFAULT_SUBTITLE_BACKGROUND_OPACITY)),
        subtitle_shadow_enabled=_safe_bool(payload.get("subtitle_shadow_enabled"), DEFAULT_SUBTITLE_SHADOW_ENABLED),
        subtitle_shadow_color=str(payload.get("subtitle_shadow_color", DEFAULT_SUBTITLE_SHADOW_COLOR)),
        subtitle_shadow_opacity=int(payload.get("subtitle_shadow_opacity", DEFAULT_SUBTITLE_SHADOW_OPACITY)),
        subtitle_shadow_offset=int(payload.get("subtitle_shadow_offset", DEFAULT_SUBTITLE_SHADOW_OFFSET)),
        subtitle_script_text=str(payload.get("subtitle_script_text", "")),
        subtitle_cues=subtitle_cues,
        stickers=_parse_stickers(payload.get("stickers")),
        preview_timestamp=float(payload.get("preview_timestamp", 1.0)),
    )


def _parse_storyboard_folders(raw: object) -> list[StoryboardFolder]:
    if not isinstance(raw, list):
        return []
    folders: list[StoryboardFolder] = []
    for index, item in enumerate(raw, start=1):
        if isinstance(item, dict):
            path_value = str(item.get("path", "")).strip()
            name_value = str(item.get("name", "")).strip() or f"分镜{index}"
        else:
            path_value = str(item).strip()
            name_value = f"分镜{index}"
        if not path_value:
            continue
        path = Path(path_value).resolve()
        if not path.exists() or not path.is_dir():
            raise ValueError(f"分镜目录不存在：{path}")
        folders.append(StoryboardFolder(name=name_value, path=path))
    return folders


def _parse_stickers(raw: object) -> list[StickerItem]:
    if not isinstance(raw, list):
        return []
    stickers: list[StickerItem] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        path_value = str(item.get("path", "")).strip()
        if not path_value:
            continue
        stickers.append(
            StickerItem(
                path=path_value,
                x=float(item.get("x", DEFAULT_STICKER_X)),
                y=float(item.get("y", DEFAULT_STICKER_Y)),
                scale=float(item.get("scale", DEFAULT_STICKER_SCALE)),
                opacity=int(item.get("opacity", DEFAULT_STICKER_OPACITY)),
                start_time=float(item.get("start_time", DEFAULT_STICKER_START)),
                end_time=float(item.get("end_time", DEFAULT_STICKER_END)),
                animation=str(item.get("animation", DEFAULT_STICKER_ANIMATION)),
                name=str(item.get("name", "")),
            )
        )
    return stickers


def _generate_color_clip(target: Path, color_hex: str, duration: float) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg_command(
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={color_hex}:s=1080x1920:d={duration:.2f}",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(target),
        ],
        description=f"生成自检色视频失败：{target.name}",
    )


def _generate_sine_audio(target: Path, duration: float) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg_command(
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=880:duration={duration:.2f}",
            "-c:a",
            "pcm_s16le",
            str(target),
        ],
        description=f"生成自检音频失败：{target.name}",
    )
