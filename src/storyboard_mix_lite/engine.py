from __future__ import annotations

import json
import random
import re
import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable

from storyboard_mix_lite.constants import (
    DEFAULT_AUDIO_BITRATE,
    DEFAULT_AUDIO_CODEC,
    DEFAULT_FPS,
    DEFAULT_HEIGHT,
    DEFAULT_PREVIEW_TIMESTAMP,
    DEFAULT_STICKER_ANIMATION,
    DEFAULT_STICKER_SCALE,
    DEFAULT_TRANSITION_DURATION,
    DEFAULT_VIDEO_CODEC,
    DEFAULT_WIDTH,
    SUPPORTED_TRANSITION_EFFECTS,
)
from storyboard_mix_lite.media import (
    clear_visual_file_cache,
    discover_visual_files,
    ensure_media_tools,
    is_image_path,
    prepare_preview_image,
    probe_duration,
)
from storyboard_mix_lite.models import (
    MixRequest,
    OutputResult,
    RenderSummary,
    SegmentResult,
    StickerItem,
    TransitionPreviewSummary,
)
from storyboard_mix_lite.runtime import get_media_tool_path, run_ffmpeg_command
from storyboard_mix_lite.storage import WorkspacePaths
from storyboard_mix_lite.subtitle import (
    SubtitleCue,
    build_script_cues,
    build_looped_cues,
    burn_ass_subtitles,
    is_valid_color,
    write_ass_file,
)


ProgressCallback = Callable[[str, int, int], None]
STICKER_ANIMATIONS = {"none", "fade", "slideup"}


def slugify(value: str) -> str:
    normalized = re.sub(r"[^\w.\-]+", "_", value.strip(), flags=re.UNICODE)
    return normalized.strip("._") or "mix_task"


def render_storyboard_mix(
    request: MixRequest,
    workspace: WorkspacePaths,
    progress_callback: ProgressCallback | None = None,
) -> RenderSummary:
    ensure_media_tools()
    workspace.ensure()
    _validate_request(request)
    clear_visual_file_cache()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    task_slug = slugify(request.task_name)
    export_dir = request.output_dir / f"{task_slug}_{timestamp}"
    temp_dir = workspace.temp_dir / f"{task_slug}_{timestamp}"
    export_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    media_pool = {
        folder.name: discover_visual_files(folder.path, index_db_path=workspace.media_index_path)
        for folder in request.storyboard_folders
    }
    for folder_name, files in media_pool.items():
        if not files:
            raise ValueError(f"分镜文件夹中没有可用的视频或图片素材：{folder_name}")

    rng = random.Random()
    usage_count: dict[Path, int] = defaultdict(int)
    output_results: list[OutputResult] = []
    subtitle_base_cues: list | None = None
    subtitle_audio_duration = 0.0

    if request.subtitle_mode == "script":
        if progress_callback is not None:
            progress_callback("正在识别音频字幕", 0, max(request.mix_count, 1))
        subtitle_audio_duration = probe_duration(request.audio_path)
        if request.subtitle_cues:
            subtitle_base_cues = _payload_to_cues(request.subtitle_cues)
        else:
            subtitle_base_cues = build_script_cues(
                request.subtitle_script_text,
                subtitle_audio_duration,
                font_size=request.subtitle_font_size,
            )

    try:
        for output_index in range(1, request.mix_count + 1):
            if progress_callback is not None:
                progress_callback(f"正在生成第 {output_index} / {request.mix_count} 条视频", output_index - 1, request.mix_count)

            selection_paths = _pick_storyboard_files(request, media_pool, usage_count, rng)
            segment_paths: list[Path] = []
            segments: list[SegmentResult] = []
            output_temp_dir = temp_dir / f"mix_{output_index:03d}"
            output_temp_dir.mkdir(parents=True, exist_ok=True)

            for segment_index, (folder_name, source_path) in enumerate(selection_paths, start=1):
                segment_path = output_temp_dir / f"segment_{segment_index:03d}.mp4"
                target_duration = _resolve_segment_duration(request, rng)
                segment_result = _render_segment(
                    storyboard_name=folder_name,
                    source_path=source_path,
                    segment_path=segment_path,
                    duration=target_duration,
                    rng=rng,
                )
                segment_paths.append(segment_path)
                segments.append(segment_result)

            silent_video_path = output_temp_dir / "silent_output.mp4"
            transition_effect_used, transition_duration_used = _merge_segments(
                segment_paths=segment_paths,
                segments=segments,
                request=request,
                output_path=silent_video_path,
            )

            muxed_output = output_temp_dir / "muxed_output.mp4"
            if request.audio_path is not None:
                _attach_bgm(silent_video_path, request.audio_path, muxed_output)
            else:
                shutil.copy2(silent_video_path, muxed_output)

            composited_output = output_temp_dir / "composited_output.mp4"
            if request.stickers:
                _apply_sticker_overlays(
                    input_video=muxed_output,
                    stickers=request.stickers,
                    output_video=composited_output,
                )
            else:
                shutil.copy2(muxed_output, composited_output)

            final_output = export_dir / f"mix_{output_index:03d}.mp4"
            subtitle_file: Path | None = None
            if request.subtitle_mode == "script":
                if progress_callback is not None:
                    progress_callback(f"正在烧录第 {output_index} 条字幕", output_index - 1, request.mix_count)
                video_duration = probe_duration(composited_output)
                subtitle_cues = build_looped_cues(
                    base_cues=subtitle_base_cues or [],
                    audio_duration=subtitle_audio_duration,
                    target_duration=video_duration,
                )
                subtitle_file = export_dir / f"mix_{output_index:03d}.ass"
                write_ass_file(
                    output_path=subtitle_file,
                    cues=subtitle_cues,
                    font_size=request.subtitle_font_size,
                    position=request.subtitle_position,
                    custom_x=request.subtitle_custom_x,
                    custom_y=request.subtitle_custom_y,
                    safe_margin_percent=request.subtitle_safe_margin,
                    region_lock=request.subtitle_region_lock,
                    bold=request.subtitle_bold,
                    letter_spacing=request.subtitle_letter_spacing,
                    text_color=request.subtitle_text_color,
                    outline_color=request.subtitle_outline_color,
                    outline_width=request.subtitle_outline_width,
                    background_enabled=request.subtitle_background_enabled,
                    background_color=request.subtitle_background_color,
                    background_opacity=request.subtitle_background_opacity,
                    shadow_enabled=request.subtitle_shadow_enabled,
                    shadow_color=request.subtitle_shadow_color,
                    shadow_opacity=request.subtitle_shadow_opacity,
                    shadow_offset=request.subtitle_shadow_offset,
                )
                burn_ass_subtitles(composited_output, subtitle_file, final_output)
            else:
                shutil.copy2(composited_output, final_output)

            preview_image = export_dir / f"mix_{output_index:03d}_preview.jpg"
            _export_preview_image(
                video_path=final_output,
                output_path=preview_image,
                timestamp=request.preview_timestamp,
            )

            output_results.append(
                OutputResult(
                    index=output_index,
                    output_path=final_output,
                    segments=segments,
                    transition_effect_used=transition_effect_used,
                    transition_duration_used=transition_duration_used,
                    subtitle_file=subtitle_file,
                    preview_image=preview_image,
                )
            )

        manifest_path = export_dir / "manifest.json"
        manifest_payload = _build_manifest_payload(request, export_dir, output_results)
        manifest_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        if progress_callback is not None:
            progress_callback("导出完成", request.mix_count, request.mix_count)
        return RenderSummary(
            task_name=request.task_name,
            export_dir=export_dir,
            manifest_path=manifest_path,
            outputs=output_results,
        )
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def render_transition_preview(request: MixRequest, workspace: WorkspacePaths) -> TransitionPreviewSummary:
    ensure_media_tools()
    workspace.ensure()
    _validate_request(request)
    clear_visual_file_cache()

    if len(request.storyboard_folders) < 2:
        raise ValueError("至少需要选择两个分镜文件夹，才能预览转场效果。")

    preview_root = workspace.temp_dir / "transition_preview"
    if preview_root.exists():
        shutil.rmtree(preview_root, ignore_errors=True)
    preview_root.mkdir(parents=True, exist_ok=True)

    media_pool = {
        folder.name: discover_visual_files(folder.path, index_db_path=workspace.media_index_path)
        for folder in request.storyboard_folders[:2]
    }
    for folder_name, files in media_pool.items():
        if not files:
            raise ValueError(f"分镜文件夹中没有可用的视频或图片素材：{folder_name}")

    rng = random.Random(7)
    segment_paths: list[Path] = []
    segments: list[SegmentResult] = []
    selection_paths = _pick_transition_preview_files(request, media_pool)
    for index, (storyboard_name, source_path) in enumerate(selection_paths, start=1):
        duration = _resolve_segment_duration(request, rng)
        segment_path = preview_root / f"preview_segment_{index:02d}.mp4"
        segment_result = _render_segment(storyboard_name, source_path, segment_path, duration, rng)
        segment_paths.append(segment_path)
        segments.append(segment_result)

    output_path = preview_root / "transition_preview.mp4"
    transition_effect_used, transition_duration_used = _merge_segments(
        segment_paths=segment_paths,
        segments=segments,
        request=request,
        output_path=output_path,
    )
    return TransitionPreviewSummary(
        output_path=output_path,
        source_storyboards=[name for name, _path in selection_paths],
        transition_effect_used=transition_effect_used,
        transition_duration_used=transition_duration_used,
    )


def _pick_storyboard_files(
    request: MixRequest,
    media_pool: dict[str, list[Path]],
    usage_count: dict[Path, int],
    rng: random.Random,
) -> list[tuple[str, Path]]:
    chosen: list[tuple[str, Path]] = []
    used_in_output: set[Path] = set()
    for folder in request.storyboard_folders:
        candidates = [path for path in media_pool[folder.name] if path not in used_in_output]
        if not candidates:
            candidates = list(media_pool[folder.name])
        minimum = min(usage_count[path] for path in candidates)
        least_used = [path for path in candidates if usage_count[path] == minimum]
        selected = rng.choice(least_used)
        usage_count[selected] += 1
        used_in_output.add(selected)
        chosen.append((folder.name, selected))
    return chosen


def _pick_transition_preview_files(
    request: MixRequest,
    media_pool: dict[str, list[Path]],
) -> list[tuple[str, Path]]:
    chosen: list[tuple[str, Path]] = []
    used_paths: set[Path] = set()
    for folder in request.storyboard_folders[:2]:
        candidates = list(media_pool[folder.name])
        preferred = [path for path in candidates if path not in used_paths]
        selected = (preferred or candidates)[0]
        used_paths.add(selected)
        chosen.append((folder.name, selected))
    return chosen


def _render_segment(
    storyboard_name: str,
    source_path: Path,
    segment_path: Path,
    duration: float,
    rng: random.Random,
) -> SegmentResult:
    filter_chain = (
        f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},fps={DEFAULT_FPS},format=yuv420p"
    )
    is_image = is_image_path(source_path)
    if is_image:
        command = [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-loop",
            "1",
            "-t",
            f"{duration:.3f}",
            "-i",
            str(source_path),
            "-vf",
            filter_chain,
            "-c:v",
            DEFAULT_VIDEO_CODEC,
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(segment_path),
        ]
        start_time = 0.0
        actual_duration = duration
    else:
        full_duration = probe_duration(source_path)
        if full_duration <= 0:
            raise ValueError(f"无法读取视频时长：{source_path}")
        start_time = 0.0
        if full_duration > duration:
            start_time = round(rng.uniform(0, max(0.0, full_duration - duration)), 3)
        actual_duration = min(duration, full_duration)
        command = [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-ss",
            f"{start_time:.3f}",
            "-t",
            f"{actual_duration:.3f}",
            "-i",
            str(source_path),
            "-vf",
            filter_chain,
            "-c:v",
            DEFAULT_VIDEO_CODEC,
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(segment_path),
        ]

    run_ffmpeg_command(command, description=f"生成分镜片段失败：{source_path.name}")
    return SegmentResult(
        storyboard_name=storyboard_name,
        source_path=source_path,
        target_duration=round(duration, 3),
        actual_duration=round(actual_duration, 3),
        is_image=is_image,
        start_time=start_time,
    )


def _resolve_segment_duration(request: MixRequest, rng: random.Random) -> float:
    if request.duration_mode == "random_range":
        return round(rng.uniform(request.segment_duration_min, request.segment_duration_max), 3)
    return round(request.segment_duration, 3)


def _validate_request(request: MixRequest) -> None:
    if request.mix_count <= 0:
        raise ValueError("混剪数量必须大于 0。")
    if request.subtitle_mode not in {"off", "script"}:
        raise ValueError(f"不支持的字幕模式：{request.subtitle_mode}")
    if request.transition_effect not in SUPPORTED_TRANSITION_EFFECTS:
        raise ValueError(f"不支持的转场效果：{request.transition_effect}")
    if request.transition_duration <= 0:
        raise ValueError("转场时长必须大于 0。")
    if request.preview_timestamp < 0:
        raise ValueError("预览时间点不能小于 0。")
    for index, sticker in enumerate(request.stickers, start=1):
        sticker_path = Path(sticker.path).resolve()
        if not sticker_path.exists():
            raise ValueError(f"第 {index} 个贴纸文件不存在，请重新选择。")
        if sticker.scale <= 0:
            raise ValueError(f"第 {index} 个贴纸缩放必须大于 0。")
        if not 0 <= sticker.opacity <= 100:
            raise ValueError(f"第 {index} 个贴纸透明度必须在 0 到 100 之间。")
        if not 0 <= sticker.x <= 100 or not 0 <= sticker.y <= 100:
            raise ValueError(f"第 {index} 个贴纸位置必须在 0 到 100 之间。")
        if sticker.start_time < 0 or sticker.end_time < 0:
            raise ValueError(f"第 {index} 个贴纸的显示时段不能小于 0。")
        if sticker.end_time > 0 and sticker.end_time <= sticker.start_time:
            raise ValueError(f"第 {index} 个贴纸的结束秒数必须大于开始秒数。")
        if sticker.animation not in STICKER_ANIMATIONS:
            raise ValueError(f"第 {index} 个贴纸的入场效果不受支持：{sticker.animation}")
    if request.subtitle_mode == "script":
        if request.audio_path is None:
            raise ValueError("开启字幕时，必须先选择一个带语音的音频文件。")
        if request.subtitle_font_size <= 0:
            raise ValueError("字幕字号必须大于 0。")
        if request.subtitle_outline_width <= 0:
            raise ValueError("字幕描边宽度必须大于 0。")
        if not 0 <= request.subtitle_background_opacity <= 100:
            raise ValueError("字幕背景透明度必须在 0 到 100 之间。")
        if not 0 <= request.subtitle_shadow_opacity <= 100:
            raise ValueError("字幕阴影透明度必须在 0 到 100 之间。")
        if request.subtitle_shadow_offset < 0:
            raise ValueError("字幕阴影偏移不能小于 0。")
        if request.subtitle_position not in {"top", "middle", "bottom", "custom"}:
            raise ValueError(f"不支持的字幕位置：{request.subtitle_position}")
        if request.subtitle_position == "custom":
            if not 0 <= request.subtitle_custom_x <= 100:
                raise ValueError("自定义字幕横向位置必须在 0 到 100 之间。")
            if not 0 <= request.subtitle_custom_y <= 100:
                raise ValueError("自定义字幕纵向位置必须在 0 到 100 之间。")
            if not 0 <= request.subtitle_safe_margin <= 20:
                raise ValueError("字幕安全边距必须在 0 到 20 之间。")
            if request.subtitle_region_lock not in {"free", "top", "middle", "bottom"}:
                raise ValueError(f"不支持的字幕区域锁定：{request.subtitle_region_lock}")
        if not is_valid_color(request.subtitle_text_color):
            raise ValueError(f"无效的字幕文字颜色：{request.subtitle_text_color}")
        if not is_valid_color(request.subtitle_outline_color):
            raise ValueError(f"无效的字幕描边颜色：{request.subtitle_outline_color}")
        if not is_valid_color(request.subtitle_background_color):
            raise ValueError(f"无效的字幕背景颜色：{request.subtitle_background_color}")
        if not is_valid_color(request.subtitle_shadow_color):
            raise ValueError(f"无效的字幕阴影颜色：{request.subtitle_shadow_color}")
        if not request.subtitle_script_text.strip() and not request.subtitle_cues:
            raise ValueError("文案对齐模式下，请先输入文案或生成字幕草稿。")
    if request.duration_mode == "random_range":
        if request.segment_duration_min <= 0 or request.segment_duration_max <= 0:
            raise ValueError("随机时长的最小值和最大值都必须大于 0。")
        if request.segment_duration_min > request.segment_duration_max:
            raise ValueError("随机时长的最小值不能大于最大值。")
        return
    if request.segment_duration <= 0:
        raise ValueError("单个分镜时长必须大于 0。")


def _merge_segments(
    segment_paths: list[Path],
    segments: list[SegmentResult],
    request: MixRequest,
    output_path: Path,
) -> tuple[str, float]:
    if not segment_paths:
        raise ValueError("没有可用于导出的分镜片段。")
    if len(segment_paths) == 1:
        shutil.copy2(segment_paths[0], output_path)
        return "none", 0.0
    if request.transition_effect == "none":
        _concat_segments(segment_paths, output_path)
        return "none", 0.0

    transition_duration = _resolve_transition_duration(request, segments)
    if transition_duration <= 0:
        _concat_segments(segment_paths, output_path)
        return "none", 0.0

    _crossfade_segments(
        segment_paths=segment_paths,
        segments=segments,
        transition_effect=request.transition_effect,
        transition_duration=transition_duration,
        output_path=output_path,
    )
    return request.transition_effect, transition_duration


def _resolve_transition_duration(request: MixRequest, segments: list[SegmentResult]) -> float:
    shortest_segment = min(segment.actual_duration for segment in segments)
    max_safe_duration = shortest_segment / 2
    effective_duration = round(min(request.transition_duration, max_safe_duration), 3)
    if effective_duration < 0.1:
        return 0.0
    return effective_duration


def _concat_segments(segment_paths: list[Path], output_path: Path) -> None:
    concat_list = output_path.parent / "concat.txt"
    concat_list.write_text("\n".join(f"file '{_escape_concat_path(path)}'" for path in segment_paths), encoding="utf-8")
    run_ffmpeg_command(
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c:v",
            DEFAULT_VIDEO_CODEC,
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(DEFAULT_FPS),
            "-an",
            str(output_path),
        ],
        description="拼接分镜片段失败",
    )


def _crossfade_segments(
    segment_paths: list[Path],
    segments: list[SegmentResult],
    transition_effect: str,
    transition_duration: float,
    output_path: Path,
) -> None:
    command: list[str] = [get_media_tool_path("ffmpeg"), "-y"]
    for path in segment_paths:
        command.extend(["-i", str(path)])

    filter_steps: list[str] = []
    previous_label = "[0:v]"
    cumulative_duration = segments[0].actual_duration

    for index in range(1, len(segment_paths)):
        input_label = f"[{index}:v]"
        output_label = f"[v{index}]"
        offset = max(0.0, round(cumulative_duration - transition_duration * index, 3))
        filter_steps.append(
            f"{previous_label}{input_label}"
            f"xfade=transition={transition_effect}:duration={transition_duration:.3f}:offset={offset:.3f}"
            f"{output_label}"
        )
        cumulative_duration += segments[index].actual_duration
        previous_label = output_label

    command.extend(
        [
            "-filter_complex",
            ";".join(filter_steps),
            "-map",
            previous_label,
            "-c:v",
            DEFAULT_VIDEO_CODEC,
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(DEFAULT_FPS),
            "-an",
            str(output_path),
        ]
    )
    run_ffmpeg_command(command, description="生成转场视频失败")


def _attach_bgm(video_path: Path, audio_path: Path, output_path: Path) -> None:
    run_ffmpeg_command(
        [
            get_media_tool_path("ffmpeg"),
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(audio_path),
            "-i",
            str(video_path),
            "-map",
            "1:v:0",
            "-map",
            "0:a:0",
            "-c:v",
            "copy",
            "-c:a",
            DEFAULT_AUDIO_CODEC,
            "-b:a",
            DEFAULT_AUDIO_BITRATE,
            "-shortest",
            str(output_path),
        ],
        description=f"合成背景音失败：{audio_path.name}",
    )


def _apply_sticker_overlays(
    input_video: Path,
    stickers: list[StickerItem],
    output_video: Path,
) -> None:
    video_duration = probe_duration(input_video)
    command: list[str] = [get_media_tool_path("ffmpeg"), "-y", "-i", str(input_video)]
    filter_steps: list[str] = []
    previous_label = "[0:v]"

    for index, sticker in enumerate(stickers, start=1):
        sticker_path = Path(sticker.path).resolve()
        command.extend(["-loop", "1", "-i", str(sticker_path)])
        alpha = max(0.0, min(1.0, sticker.opacity / 100))
        target_width = max(32, int(round(DEFAULT_WIDTH * max(0.05, sticker.scale))))
        x_ratio = max(0.0, min(100.0, sticker.x)) / 100
        y_ratio = max(0.0, min(100.0, sticker.y)) / 100
        x_expr = f"(main_w-overlay_w)*{x_ratio:.4f}"
        final_y_expr = f"(main_h-overlay_h)*{y_ratio:.4f}"
        show_start = max(0.0, round(sticker.start_time, 3))
        show_end = round(sticker.end_time, 3) if sticker.end_time > 0 else round(max(video_duration, show_start + 0.2), 3)
        animation = sticker.animation or DEFAULT_STICKER_ANIMATION
        entry_duration = min(0.35, max(0.1, show_end - show_start))
        sticker_filter = f"[{index}:v]format=rgba,colorchannelmixer=aa={alpha:.3f},scale={target_width}:-1"
        y_expr = final_y_expr
        if animation == "fade":
            sticker_filter += f",fade=t=in:st={show_start:.3f}:d={entry_duration:.3f}:alpha=1"
        elif animation == "slideup":
            start_y_ratio = min(1.0, y_ratio + 0.08)
            start_y_expr = f"(main_h-overlay_h)*{start_y_ratio:.4f}"
            progress_expr = f"clip((t-{show_start:.3f})/{entry_duration:.3f},0,1)"
            y_expr = (
                f"if(lt(t,{show_start + entry_duration:.3f}),"
                f"{start_y_expr}+({final_y_expr}-({start_y_expr}))*{progress_expr},"
                f"{final_y_expr})"
            )
        sticker_label = f"[st{index}]"
        output_label = f"[v{index}]"
        enable_expr = f"between(t,{show_start:.3f},{show_end:.3f})"
        filter_steps.append(f"{sticker_filter}{sticker_label}")
        filter_steps.append(
            f"{previous_label}{sticker_label}"
            f"overlay=x='{x_expr}':y='{y_expr}':enable='{enable_expr}':eof_action=repeat:shortest=1{output_label}"
        )
        previous_label = output_label

    command.extend(
        [
            "-filter_complex",
            ";".join(filter_steps),
            "-map",
            previous_label,
            "-map",
            "0:a?",
            "-c:v",
            DEFAULT_VIDEO_CODEC,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            str(output_video),
        ]
    )
    run_ffmpeg_command(command, description="贴纸叠加失败")


def _export_preview_image(video_path: Path, output_path: Path, timestamp: float = DEFAULT_PREVIEW_TIMESTAMP) -> None:
    prepare_preview_image(video_path, output_path, timestamp=max(0.0, float(timestamp)))


def _payload_to_cues(payload: list[tuple[float, float, str]]) -> list[SubtitleCue]:
    cues: list[SubtitleCue] = []
    for start, end, text in payload:
        clean_text = str(text).strip()
        if not clean_text:
            continue
        cues.append(
            SubtitleCue(
                start=round(float(start), 3),
                end=round(max(float(end), float(start) + 0.2), 3),
                text=clean_text,
            )
        )
    return cues


def _escape_concat_path(path: Path) -> str:
    return path.as_posix().replace("'", r"'\''")


def _build_manifest_payload(request: MixRequest, export_dir: Path, outputs: list[OutputResult]) -> dict[str, object]:
    return {
        "task_name": request.task_name,
        "storyboards": [{"name": folder.name, "path": str(folder.path)} for folder in request.storyboard_folders],
        "audio_path": str(request.audio_path) if request.audio_path is not None else None,
        "mix_count": request.mix_count,
        "duration_mode": request.duration_mode,
        "segment_duration": request.segment_duration,
        "segment_duration_min": request.segment_duration_min,
        "segment_duration_max": request.segment_duration_max,
        "transition_effect": request.transition_effect,
        "transition_duration": request.transition_duration,
        "subtitle_mode": request.subtitle_mode,
        "subtitle_position": request.subtitle_position,
        "subtitle_custom_x": request.subtitle_custom_x,
        "subtitle_custom_y": request.subtitle_custom_y,
        "subtitle_safe_margin": request.subtitle_safe_margin,
        "subtitle_region_lock": request.subtitle_region_lock,
        "subtitle_font_size": request.subtitle_font_size,
        "subtitle_template_id": request.subtitle_template_id,
        "subtitle_bold": request.subtitle_bold,
        "subtitle_letter_spacing": request.subtitle_letter_spacing,
        "subtitle_text_color": request.subtitle_text_color,
        "subtitle_outline_color": request.subtitle_outline_color,
        "subtitle_outline_width": request.subtitle_outline_width,
        "subtitle_background_enabled": request.subtitle_background_enabled,
        "subtitle_background_color": request.subtitle_background_color,
        "subtitle_background_opacity": request.subtitle_background_opacity,
        "subtitle_shadow_enabled": request.subtitle_shadow_enabled,
        "subtitle_shadow_color": request.subtitle_shadow_color,
        "subtitle_shadow_opacity": request.subtitle_shadow_opacity,
        "subtitle_shadow_offset": request.subtitle_shadow_offset,
        "subtitle_script_text": request.subtitle_script_text,
        "subtitle_cues_count": len(request.subtitle_cues),
        "stickers": [
            {
                "name": sticker.name,
                "path": sticker.path,
                "x": sticker.x,
                "y": sticker.y,
                "scale": sticker.scale,
                "opacity": sticker.opacity,
                "start_time": sticker.start_time,
                "end_time": sticker.end_time,
                "animation": sticker.animation,
            }
            for sticker in request.stickers
        ],
        "preview_timestamp": request.preview_timestamp,
        "export_dir": str(export_dir),
        "outputs": [
            {
                "index": output.index,
                "output_path": str(output.output_path),
                "transition_effect_used": output.transition_effect_used,
                "transition_duration_used": output.transition_duration_used,
                "subtitle_file": str(output.subtitle_file) if output.subtitle_file is not None else None,
                "preview_image": str(output.preview_image) if output.preview_image is not None else None,
                "segments": [
                    {
                        "storyboard_name": segment.storyboard_name,
                        "source_path": str(segment.source_path),
                        "target_duration": segment.target_duration,
                        "actual_duration": segment.actual_duration,
                        "is_image": segment.is_image,
                        "start_time": segment.start_time,
                    }
                    for segment in output.segments
                ],
            }
            for output in outputs
        ],
    }
