from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from storyboard_mix_lite.constants import (
    DEFAULT_HEIGHT,
    DEFAULT_SUBTITLE_BACKGROUND_COLOR,
    DEFAULT_SUBTITLE_BACKGROUND_ENABLED,
    DEFAULT_SUBTITLE_BACKGROUND_OPACITY,
    DEFAULT_SUBTITLE_BOLD,
    DEFAULT_SUBTITLE_CUSTOM_X,
    DEFAULT_SUBTITLE_CUSTOM_Y,
    DEFAULT_SUBTITLE_FONT_SIZE,
    DEFAULT_SUBTITLE_LETTER_SPACING,
    DEFAULT_SUBTITLE_MAX_LINES,
    DEFAULT_SUBTITLE_OUTLINE_COLOR,
    DEFAULT_SUBTITLE_OUTLINE_WIDTH,
    DEFAULT_SUBTITLE_REGION_LOCK,
    DEFAULT_SUBTITLE_SAFE_MARGIN,
    DEFAULT_SUBTITLE_SHADOW_COLOR,
    DEFAULT_SUBTITLE_SHADOW_ENABLED,
    DEFAULT_SUBTITLE_SHADOW_OFFSET,
    DEFAULT_SUBTITLE_SHADOW_OPACITY,
    DEFAULT_SUBTITLE_TEXT_COLOR,
    DEFAULT_WIDTH,
)
from storyboard_mix_lite.runtime import get_media_tool_path, run_ffmpeg_command


@dataclass(slots=True)
class SubtitleCue:
    start: float
    end: float
    text: str


def build_looped_cues(base_cues: list[SubtitleCue], audio_duration: float, target_duration: float) -> list[SubtitleCue]:
    if target_duration <= 0 or not base_cues:
        return []

    effective_cycle = max(audio_duration, max(cue.end for cue in base_cues))
    if effective_cycle <= 0:
        return []

    expanded: list[SubtitleCue] = []
    loop_index = 0
    while loop_index * effective_cycle < target_duration:
        offset = loop_index * effective_cycle
        for cue in base_cues:
            start = cue.start + offset
            end = cue.end + offset
            if start >= target_duration:
                break
            clipped_end = min(end, target_duration)
            if clipped_end - start < 0.1:
                continue
            expanded.append(
                SubtitleCue(
                    start=round(start, 3),
                    end=round(clipped_end, 3),
                    text=cue.text,
                )
            )
        loop_index += 1
    return expanded


def build_script_cues(
    script_text: str,
    audio_duration: float,
    *,
    font_size: int = DEFAULT_SUBTITLE_FONT_SIZE,
) -> list[SubtitleCue]:
    parts = _split_script_text(script_text)
    if not parts:
        raise ValueError("文案内容为空，无法生成字幕。")

    blocks: list[str] = []
    for part in parts:
        blocks.extend(split_subtitle_blocks(part, font_size=font_size))
    if not blocks:
        raise ValueError("文案内容为空，无法生成字幕。")

    estimated_durations = [_estimate_part_duration(block.replace("\n", "")) for block in blocks]
    estimated_total = sum(estimated_durations)
    total_duration = audio_duration if audio_duration > 0 else estimated_total
    if total_duration <= 0:
        total_duration = max(estimated_total, len(blocks) * 1.0)

    # 关键修复：在“长文案 + 短音频”时，始终把所有字幕压缩进总时长。
    min_duration = min(0.35, total_duration / max(len(blocks), 1))
    scaled_durations = _distribute_durations(
        total_duration=total_duration,
        weights=estimated_durations,
        min_duration=min_duration,
    )

    cues: list[SubtitleCue] = []
    cursor = 0.0
    for index, block in enumerate(blocks):
        if index == len(blocks) - 1:
            end = total_duration
        else:
            end = cursor + scaled_durations[index]
            remaining_blocks = len(blocks) - index - 1
            if remaining_blocks > 0:
                latest_safe_end = total_duration - remaining_blocks * min_duration
                end = min(end, latest_safe_end)
            end = min(total_duration, max(cursor, end))
        cues.append(
            SubtitleCue(
                start=round(cursor, 3),
                end=round(end, 3),
                text=block,
            )
        )
        cursor = end

    if cues:
        cues[-1].end = round(total_duration, 3)
    return cues


def _distribute_durations(total_duration: float, weights: list[float], min_duration: float) -> list[float]:
    count = len(weights)
    if count == 0:
        return []
    if total_duration <= 0:
        return [0.0 for _ in weights]
    if min_duration * count >= total_duration:
        even = total_duration / count
        return [even for _ in weights]

    normalized_weights = [max(0.01, float(weight)) for weight in weights]
    allocated = [0.0 for _ in normalized_weights]
    remaining_indices = list(range(count))
    remaining_duration = total_duration

    # Water-filling：先锁定过短片段到最小时长，再把剩余时长按权重分配。
    while remaining_indices:
        weight_sum = sum(normalized_weights[index] for index in remaining_indices)
        if weight_sum <= 0:
            break
        locked_any = False
        for index in list(remaining_indices):
            estimated = remaining_duration * normalized_weights[index] / weight_sum
            if estimated < min_duration:
                allocated[index] = min_duration
                remaining_duration -= min_duration
                remaining_indices.remove(index)
                locked_any = True
        if not locked_any:
            break

    if remaining_indices:
        weight_sum = sum(normalized_weights[index] for index in remaining_indices)
        for index in remaining_indices:
            allocated[index] = remaining_duration * normalized_weights[index] / weight_sum

    drift = total_duration - sum(allocated)
    allocated[-1] += drift
    return [max(0.0, value) for value in allocated]


def format_subtitle_text(
    text: str,
    *,
    font_size: int = DEFAULT_SUBTITLE_FONT_SIZE,
    max_chars_per_line: int | None = None,
) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return ""

    effective_max_chars = max_chars_per_line or estimate_max_chars_per_line(font_size)
    chunks = _split_display_chunks(clean, effective_max_chars)
    if not chunks:
        return clean
    return "\n".join(chunks)


def split_subtitle_blocks(
    text: str,
    *,
    font_size: int = DEFAULT_SUBTITLE_FONT_SIZE,
    max_chars_per_line: int | None = None,
    max_lines: int = DEFAULT_SUBTITLE_MAX_LINES,
) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []

    effective_max_chars = max_chars_per_line or estimate_max_chars_per_line(font_size)
    lines = _split_display_chunks(clean, effective_max_chars)
    if not lines:
        return [clean]

    blocks: list[str] = []
    for index in range(0, len(lines), max_lines):
        block_lines = lines[index : index + max_lines]
        block = "\n".join(line.strip() for line in block_lines if line.strip()).strip()
        if block:
            blocks.append(block)
    return blocks


def write_ass_file(
    output_path: Path | str,
    cues: list[SubtitleCue],
    font_size: int,
    position: str,
    custom_x: float = DEFAULT_SUBTITLE_CUSTOM_X,
    custom_y: float = DEFAULT_SUBTITLE_CUSTOM_Y,
    safe_margin_percent: float = DEFAULT_SUBTITLE_SAFE_MARGIN,
    region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK,
    resolution: tuple[int, int] = (DEFAULT_WIDTH, DEFAULT_HEIGHT),
    font_name: str = "Microsoft YaHei",
    text_color: str = DEFAULT_SUBTITLE_TEXT_COLOR,
    outline_color: str = DEFAULT_SUBTITLE_OUTLINE_COLOR,
    outline_width: int = DEFAULT_SUBTITLE_OUTLINE_WIDTH,
    background_enabled: bool = DEFAULT_SUBTITLE_BACKGROUND_ENABLED,
    background_color: str = DEFAULT_SUBTITLE_BACKGROUND_COLOR,
    background_opacity: int = DEFAULT_SUBTITLE_BACKGROUND_OPACITY,
    bold: bool = DEFAULT_SUBTITLE_BOLD,
    letter_spacing: float = DEFAULT_SUBTITLE_LETTER_SPACING,
    shadow_enabled: bool = DEFAULT_SUBTITLE_SHADOW_ENABLED,
    shadow_color: str = DEFAULT_SUBTITLE_SHADOW_COLOR,
    shadow_opacity: int = DEFAULT_SUBTITLE_SHADOW_OPACITY,
    shadow_offset: int = DEFAULT_SUBTITLE_SHADOW_OFFSET,
) -> Path:
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    play_res_x, play_res_y = resolution
    alignment, margin_v = _resolve_alignment(position)
    custom_override = _resolve_custom_override_tag(
        position,
        custom_x,
        custom_y,
        resolution,
        safe_margin_percent=safe_margin_percent,
        region_lock=region_lock,
    )
    primary_color = to_ass_color(text_color)
    stroke_color = to_ass_color(outline_color)
    back_color = to_ass_color(
        background_color if background_enabled else shadow_color,
        opacity_percent=background_opacity if background_enabled else shadow_opacity,
    )
    safe_outline_width = max(1, int(outline_width))
    border_style = 3 if background_enabled else 1
    effective_outline_width = 0 if background_enabled else safe_outline_width
    ass_bold = -1 if bold else 0
    ass_shadow = max(0, int(shadow_offset)) if shadow_enabled else 0
    ass_spacing = float(letter_spacing)

    header = "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            "WrapStyle: 2",
            f"PlayResX: {play_res_x}",
            f"PlayResY: {play_res_y}",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
            "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
            "Alignment,MarginL,MarginR,MarginV,Encoding",
            f"Style: Default,{font_name},{font_size},{primary_color},{primary_color},{stroke_color},{back_color},"
            f"{ass_bold},0,0,0,100,100,{ass_spacing:.2f},0,{border_style},{effective_outline_width},{ass_shadow},"
            f"{alignment},70,70,{margin_v},1",
            "",
            "[Events]",
            "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
        ]
    )

    lines = [header]
    for cue in cues:
        lines.append(
            "Dialogue: 0,"
            f"{_format_ass_time(cue.start)},{_format_ass_time(cue.end)},Default,,0,0,0,,"
            f"{custom_override}{_escape_ass_text(cue.text)}"
        )
    target.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return target


def burn_ass_subtitles(input_video: Path | str, ass_path: Path | str, output_video: Path | str) -> None:
    input_path = Path(input_video).resolve()
    subtitle_path = Path(ass_path).resolve()
    output_path = Path(output_video).resolve()
    filter_path = _escape_filter_path(subtitle_path)
    run_ffmpeg_command(
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"ass='{filter_path}'",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            str(output_path),
        ],
        description=f"烧录字幕失败：{input_path.name}",
    )


def is_valid_color(value: str) -> bool:
    return bool(re.fullmatch(r"#[0-9A-Fa-f]{6}", value.strip()))


def to_ass_color(value: str, opacity_percent: int | None = None) -> str:
    color = value.strip()
    if not is_valid_color(color):
        raise ValueError(f"无效的颜色值：{value}")
    red = color[1:3]
    green = color[3:5]
    blue = color[5:7]
    alpha = "00"
    if opacity_percent is not None:
        opacity = max(0, min(100, int(opacity_percent)))
        alpha = f"{round((100 - opacity) * 255 / 100):02X}"
    return f"&H{alpha}{blue}{green}{red}".upper()


def _resolve_alignment(position: str) -> tuple[int, int]:
    mapping = {
        "top": (8, 120),
        "middle": (5, 0),
        "bottom": (2, 160),
        "custom": (5, 0),
    }
    return mapping.get(position, mapping["bottom"])


def _resolve_custom_override_tag(
    position: str,
    custom_x: float,
    custom_y: float,
    resolution: tuple[int, int],
    *,
    safe_margin_percent: float = DEFAULT_SUBTITLE_SAFE_MARGIN,
    region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK,
) -> str:
    if position != "custom":
        return ""
    custom_x, custom_y = normalize_custom_subtitle_position(
        custom_x,
        custom_y,
        safe_margin_percent=safe_margin_percent,
        region_lock=region_lock,
    )
    play_res_x, play_res_y = resolution
    x = max(0, min(int(round(play_res_x * _clamp_percent(custom_x) / 100)), play_res_x))
    y = max(0, min(int(round(play_res_y * _clamp_percent(custom_y) / 100)), play_res_y))
    return rf"{{\an5\pos({x},{y})}}"


def resolve_custom_subtitle_constraints(
    *,
    safe_margin_percent: float = DEFAULT_SUBTITLE_SAFE_MARGIN,
    region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK,
) -> tuple[float, float, float, float]:
    margin = max(0.0, min(20.0, float(safe_margin_percent)))
    x_min = margin
    x_max = max(margin, 100.0 - margin)
    y_min = margin
    y_max = max(margin, 100.0 - margin)
    if region_lock == "top":
        y_max = min(y_max, 38.0)
    elif region_lock == "middle":
        y_min = max(y_min, 32.0)
        y_max = min(y_max, 68.0)
    elif region_lock == "bottom":
        y_min = max(y_min, 62.0)
    if x_min > x_max:
        x_mid = (x_min + x_max) / 2
        x_min = x_mid
        x_max = x_mid
    if y_min > y_max:
        y_mid = (y_min + y_max) / 2
        y_min = y_mid
        y_max = y_mid
    return x_min, x_max, y_min, y_max


def normalize_custom_subtitle_position(
    custom_x: float,
    custom_y: float,
    *,
    safe_margin_percent: float = DEFAULT_SUBTITLE_SAFE_MARGIN,
    region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK,
) -> tuple[float, float]:
    x_min, x_max, y_min, y_max = resolve_custom_subtitle_constraints(
        safe_margin_percent=safe_margin_percent,
        region_lock=region_lock,
    )
    x = max(x_min, min(x_max, _clamp_percent(custom_x)))
    y = max(y_min, min(y_max, _clamp_percent(custom_y)))
    return round(x, 1), round(y, 1)


def _clamp_percent(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def _format_ass_time(seconds: float) -> str:
    total_centiseconds = max(0, int(round(seconds * 100)))
    hours = total_centiseconds // 360000
    minutes = (total_centiseconds % 360000) // 6000
    secs = (total_centiseconds % 6000) // 100
    centiseconds = total_centiseconds % 100
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def _escape_ass_text(text: str) -> str:
    value = text.replace("\\", r"\\")
    value = value.replace("{", r"\{").replace("}", r"\}")
    return value.replace("\n", r"\N").strip()


def _escape_filter_path(path: Path) -> str:
    value = path.as_posix()
    value = value.replace(":", r"\:")
    value = value.replace("'", r"\'")
    return value


def _split_script_text(script_text: str) -> list[str]:
    raw_parts = re.split(r"[\r\n]+|(?<=[。！？!?])", script_text)
    parts: list[str] = []
    for raw_part in raw_parts:
        stripped = raw_part.strip()
        if not stripped:
            continue
        parts.extend(_split_long_part(stripped))
    if parts:
        return parts
    compact = script_text.strip()
    return [compact] if compact else []


def _split_long_part(text: str) -> list[str]:
    clean = text.strip()
    if len(clean) <= 24:
        return [clean]

    comma_split = re.split(r"(?<=[，、；;：:])", clean)
    parts = [part.strip() for part in comma_split if part.strip()]
    return parts or [clean]


def _estimate_part_duration(text: str) -> float:
    clean = text.strip()
    if not clean:
        return 0.45

    visible_chars = len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", clean))
    comma_pause_count = len(re.findall(r"[，、；;：:]", clean))
    stop_pause_count = len(re.findall(r"[。！？!?…]", clean))
    quote_pause_count = len(re.findall(r"[“”\"'（）()]", clean))

    duration = (
        visible_chars * 0.22
        + comma_pause_count * 0.18
        + stop_pause_count * 0.32
        + quote_pause_count * 0.08
        + _extra_pause_duration(clean, visible_chars)
    )
    return max(0.55, round(duration, 3))


def _extra_pause_duration(text: str, visible_chars: int) -> float:
    extra = 0.0
    ending = text[-1:] if text else ""
    tail = text[-3:]

    if re.search(r"[啊呀呢啦嘛吧哈哇哟哦嗯哎]$", tail):
        extra += 0.18
    if re.search(r"[，、；;：:]$", text):
        extra += 0.12
    if visible_chars <= 6:
        extra += 0.16
    elif visible_chars <= 10:
        extra += 0.08
    if ending in {"。", "！", "!", "？", "?"}:
        extra += 0.08
    return extra


def estimate_max_chars_per_line(font_size: int) -> int:
    size = max(18, int(font_size))
    if size <= 28:
        return 22
    if size <= 36:
        return 20
    if size <= 42:
        return 18
    if size <= 48:
        return 16
    if size <= 56:
        return 14
    return 12


def _split_display_chunks(text: str, max_chars_per_line: int) -> list[str]:
    tokens = _tokenize_for_display(text)
    if not tokens:
        return []

    lines: list[str] = []
    current = ""
    for token in tokens:
        candidate = f"{current}{token}"
        if not current:
            if _display_length(token) <= max_chars_per_line:
                current = token
                continue
            hard_chunks = _hard_wrap_token(token, max_chars_per_line)
            lines.extend(hard_chunks[:-1])
            current = hard_chunks[-1] if hard_chunks else ""
            continue

        if _display_length(candidate) <= max_chars_per_line:
            current = candidate
            continue

        lines.append(current.strip())
        if _display_length(token) <= max_chars_per_line:
            current = token
        else:
            hard_chunks = _hard_wrap_token(token, max_chars_per_line)
            lines.extend(hard_chunks[:-1])
            current = hard_chunks[-1] if hard_chunks else ""

    if current.strip():
        lines.append(current.strip())
    return [line for line in lines if line]


def _tokenize_for_display(text: str) -> list[str]:
    parts = re.split(r"(?<=[，、；;：:。！？!?])", text)
    tokens: list[str] = []
    for part in parts:
        stripped = part.strip()
        if stripped:
            tokens.append(stripped)
    return tokens


def _hard_wrap_token(token: str, max_chars_per_line: int) -> list[str]:
    chunks: list[str] = []
    current = ""
    current_length = 0
    for char in token:
        char_length = _char_display_length(char)
        if current and current_length + char_length > max_chars_per_line:
            chunks.append(current.strip())
            current = char
            current_length = char_length
        else:
            current += char
            current_length += char_length
    if current.strip():
        chunks.append(current.strip())
    return chunks


def _display_length(text: str) -> int:
    return sum(_char_display_length(char) for char in text if not char.isspace())


def _char_display_length(char: str) -> int:
    if re.match(r"[\u4e00-\u9fffA-Za-z0-9]", char):
        return 1
    if re.match(r"[，、；;：:。！？!?“”\"'（）()…]", char):
        return 1
    return 1
