from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from storyboard_mix_lite.constants import (
    APP_NAME,
    APP_SUBTITLE,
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
    TRANSITION_GROUP_LABELS,
    TRANSITION_GROUP_OPTIONS,
    TRANSITION_LABELS,
    SUBTITLE_BACKGROUND_COLOR_OPTIONS,
    SUBTITLE_BACKGROUND_OPTIONS,
    SUBTITLE_BOLD_OPTIONS,
    SUBTITLE_MODE_OPTIONS,
    SUBTITLE_OUTLINE_COLOR_OPTIONS,
    SUBTITLE_POSITION_OPTIONS,
    SUBTITLE_REGION_LOCK_OPTIONS,
    SUBTITLE_SHADOW_COLOR_OPTIONS,
    SUBTITLE_SHADOW_OPTIONS,
    SUBTITLE_TEMPLATE_CATEGORY_OPTIONS,
    SUBTITLE_TEMPLATE_STRENGTH_OPTIONS,
    SUBTITLE_TEMPLATE_MAP,
    SUBTITLE_TEXT_COLOR_OPTIONS,
    STICKER_ANIMATION_OPTIONS,
    TRANSITION_OPTIONS,
)
from storyboard_mix_lite.engine import render_storyboard_mix, render_transition_preview
from storyboard_mix_lite.media import (
    VisualMediaInfo,
    clear_visual_file_cache,
    discover_visual_files,
    is_audio_path,
    prepare_preview_image,
    probe_duration,
    probe_visual_info,
)
from storyboard_mix_lite.models import AppState, MixRequest, StickerItem, StoryboardFolder, TransitionPreviewSummary
from storyboard_mix_lite.storage import (
    WorkspacePaths,
    load_app_state,
    load_storyboard_folders,
    save_app_state,
    save_storyboard_folders,
)
from storyboard_mix_lite.subtitle import (
    SubtitleCue,
    build_script_cues,
    format_subtitle_text,
    normalize_custom_subtitle_position,
    resolve_custom_subtitle_constraints,
    split_subtitle_blocks,
)
from storyboard_mix_lite.runtime import get_asset_path


class SubtitlePreviewWidget(QWidget):
    stickerMoved = Signal(int, float, float)
    stickerSelected = Signal(int)
    stickerMoveFinished = Signal()
    subtitleMoved = Signal(float, float)
    subtitleMoveFinished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(240)
        self.setMinimumHeight(180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.enabled_mode = False
        self.sample_text = "文案字幕草稿预览"
        self.preview_pixmap: QPixmap | None = None
        self.sticker_pixmaps: list[QPixmap | None] = []
        self.stickers: list[StickerItem] = []
        self.selected_sticker_index: int | None = None
        self.media_width = 16
        self.media_height = 9
        self.video_rect = QRectF()
        self.position = DEFAULT_SUBTITLE_POSITION
        self.font_size = DEFAULT_SUBTITLE_FONT_SIZE
        self.bold = DEFAULT_SUBTITLE_BOLD
        self.letter_spacing = DEFAULT_SUBTITLE_LETTER_SPACING
        self.text_color = DEFAULT_SUBTITLE_TEXT_COLOR
        self.outline_color = DEFAULT_SUBTITLE_OUTLINE_COLOR
        self.outline_width = DEFAULT_SUBTITLE_OUTLINE_WIDTH
        self.background_enabled = DEFAULT_SUBTITLE_BACKGROUND_ENABLED
        self.background_color = DEFAULT_SUBTITLE_BACKGROUND_COLOR
        self.background_opacity = DEFAULT_SUBTITLE_BACKGROUND_OPACITY
        self.shadow_enabled = DEFAULT_SUBTITLE_SHADOW_ENABLED
        self.shadow_color = DEFAULT_SUBTITLE_SHADOW_COLOR
        self.shadow_opacity = DEFAULT_SUBTITLE_SHADOW_OPACITY
        self.shadow_offset = DEFAULT_SUBTITLE_SHADOW_OFFSET
        self.preview_timestamp = DEFAULT_PREVIEW_TIMESTAMP
        self._dragging_sticker_index: int | None = None
        self._drag_offset = QPointF()
        self.custom_x = DEFAULT_SUBTITLE_CUSTOM_X
        self.custom_y = DEFAULT_SUBTITLE_CUSTOM_Y
        self.safe_margin_percent = DEFAULT_SUBTITLE_SAFE_MARGIN
        self.region_lock = DEFAULT_SUBTITLE_REGION_LOCK
        self.show_subtitle_safe_zone = DEFAULT_SUBTITLE_SHOW_SAFE_ZONE
        self.allow_subtitle_drag = False
        self.subtitle_rect = QRectF()
        self._dragging_subtitle = False
        self._subtitle_drag_offset = QPointF()
        self._subtitle_snap_x_percent: float | None = None
        self._subtitle_snap_y_percent: float | None = None
        self._compact_mode = False

    def hasHeightForWidth(self) -> bool:  # type: ignore[override]
        return not self._compact_mode

    def heightForWidth(self, width: int) -> int:  # type: ignore[override]
        if self._compact_mode:
            return max(150, self.minimumHeight())
        ratio = self._aspect_ratio()
        return max(150, int(round(max(180, width) / max(ratio, 0.1))))

    def sizeHint(self) -> QSize:  # type: ignore[override]
        width = 360
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:  # type: ignore[override]
        width = 240
        return QSize(width, self.heightForWidth(width))

    def set_compact_mode(self, compact: bool) -> None:
        compact = bool(compact)
        if self._compact_mode == compact:
            return
        self._compact_mode = compact
        self.updateGeometry()
        self.update()

    def set_preview(
        self,
        *,
        enabled_mode: bool,
        position: str,
        font_size: int,
        bold: bool,
        letter_spacing: float,
        text_color: str,
        outline_color: str,
        outline_width: int,
        background_enabled: bool,
        background_color: str,
        background_opacity: int,
        shadow_enabled: bool,
        shadow_color: str,
        shadow_opacity: int,
        shadow_offset: int,
        custom_x: float = DEFAULT_SUBTITLE_CUSTOM_X,
        custom_y: float = DEFAULT_SUBTITLE_CUSTOM_Y,
        safe_margin_percent: float = DEFAULT_SUBTITLE_SAFE_MARGIN,
        region_lock: str = DEFAULT_SUBTITLE_REGION_LOCK,
        show_subtitle_safe_zone: bool = DEFAULT_SUBTITLE_SHOW_SAFE_ZONE,
        allow_subtitle_drag: bool = False,
    ) -> None:
        self.enabled_mode = enabled_mode
        self.position = position
        self.safe_margin_percent = max(0.0, min(20.0, float(safe_margin_percent)))
        self.region_lock = str(region_lock or DEFAULT_SUBTITLE_REGION_LOCK)
        normalized_x, normalized_y = normalize_custom_subtitle_position(
            custom_x,
            custom_y,
            safe_margin_percent=self.safe_margin_percent,
            region_lock=self.region_lock,
        )
        self.custom_x = normalized_x
        self.custom_y = normalized_y
        self.show_subtitle_safe_zone = bool(show_subtitle_safe_zone)
        self.allow_subtitle_drag = bool(allow_subtitle_drag)
        self.font_size = font_size
        self.bold = bold
        self.letter_spacing = letter_spacing
        self.text_color = text_color
        self.outline_color = outline_color
        self.outline_width = outline_width
        self.background_enabled = background_enabled
        self.background_color = background_color
        self.background_opacity = background_opacity
        self.shadow_enabled = shadow_enabled
        self.shadow_color = shadow_color
        self.shadow_opacity = shadow_opacity
        self.shadow_offset = shadow_offset
        self.update()

    def set_media_geometry(self, width: int, height: int) -> None:
        self.media_width = max(1, int(width))
        self.media_height = max(1, int(height))
        self.updateGeometry()
        self.update()

    def reset_media_geometry(self) -> None:
        self.set_media_geometry(16, 9)

    def set_background_image(self, image_path: Path | str | None) -> None:
        self.preview_pixmap = None
        if image_path is not None:
            path = Path(image_path)
            if path.exists():
                pixmap = QPixmap(str(path))
                if not pixmap.isNull():
                    self.preview_pixmap = pixmap
        self.update()

    def set_preview_timestamp(self, timestamp: float) -> None:
        self.preview_timestamp = max(0.0, float(timestamp))
        self.update()

    def set_stickers(self, stickers: list[StickerItem], selected_index: int | None) -> None:
        self.stickers = [
            StickerItem(
                path=item.path,
                x=item.x,
                y=item.y,
                scale=item.scale,
                opacity=item.opacity,
                start_time=item.start_time,
                end_time=item.end_time,
                animation=item.animation,
                name=item.name,
            )
            for item in stickers
        ]
        self.sticker_pixmaps = []
        for sticker in self.stickers:
            pixmap: QPixmap | None = None
            sticker_path = Path(sticker.path)
            if sticker_path.exists():
                loaded = QPixmap(str(sticker_path))
                if not loaded.isNull():
                    pixmap = loaded
            self.sticker_pixmaps.append(pixmap)
        self.selected_sticker_index = selected_index if selected_index is not None and 0 <= selected_index < len(self.stickers) else None
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#111111"))
        self.video_rect = self._resolve_video_rect()
        self.subtitle_rect = QRectF()

        if self.preview_pixmap is not None:
            scaled = self.preview_pixmap.scaled(
                self.video_rect.size().toSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            offset_x = int(self.video_rect.x() + (self.video_rect.width() - scaled.width()) / 2)
            offset_y = int(self.video_rect.y() + (self.video_rect.height() - scaled.height()) / 2)
            painter.drawPixmap(offset_x, offset_y, scaled)
            painter.fillRect(self.video_rect, QColor(0, 0, 0, 8))

        if not self.video_rect.isEmpty():
            border_pen = QPen(QColor("#2F2F2F"), 1.0)
            painter.setPen(border_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.video_rect, 8, 8)

        self._draw_stickers(painter)

        base_rect = self.video_rect if not self.video_rect.isEmpty() else QRectF(self.rect()).adjusted(10, 10, -10, -10)

        if not self.enabled_mode:
            painter.setPen(QColor("#BBBBBB"))
            painter.setFont(QFont("Microsoft YaHei", 18))
            painter.drawText(base_rect, Qt.AlignmentFlag.AlignCenter, "当前未启用字幕")
            return

        layout = self._build_subtitle_layout(painter, base_rect)
        if layout is None:
            return

        self.subtitle_rect = layout["visual_rect"]  # type: ignore[assignment]
        if self.position == "custom" and (self.show_subtitle_safe_zone or self._subtitle_drag_enabled()):
            painter.save()
            self._draw_subtitle_constraint_overlay(painter, base_rect)
            painter.restore()
        if self.background_enabled:
            rect = layout["background_rect"]  # type: ignore[assignment]
            bar_color = QColor(self.background_color)
            bar_color.setAlphaF(max(0.0, min(1.0, self.background_opacity / 100)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bar_color)
            painter.drawRoundedRect(rect, 12, 12)

        pen = QPen(QColor(self.outline_color), float(max(1, self.outline_width)))
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setFont(layout["font"])  # type: ignore[arg-type]
        metrics = layout["metrics"]  # type: ignore[assignment]
        widths = layout["widths"]  # type: ignore[assignment]
        line_spacing = float(layout["line_spacing"])
        font = layout["font"]  # type: ignore[assignment]
        text_left = float(layout["text_left"])
        block_top = float(layout["block_top"])
        for index, line in enumerate(layout["lines"]):  # type: ignore[index]
            line_width = widths[index] if index < len(widths) else metrics.boundingRect(line).width()
            x = text_left + (float(layout["max_width"]) - line_width) / 2
            y = block_top + metrics.ascent() + index * (float(layout["line_height"]) + line_spacing)
            path = QPainterPath()
            path.addText(x, y, font, line)
            if self.shadow_enabled and self.shadow_offset > 0:
                shadow_path = QPainterPath()
                shadow_path.addText(x + self.shadow_offset, y + self.shadow_offset, font, line)
                shadow_color = QColor(self.shadow_color)
                shadow_color.setAlphaF(max(0.0, min(1.0, self.shadow_opacity / 100)))
                painter.fillPath(shadow_path, shadow_color)
            painter.strokePath(path, pen)
            painter.fillPath(path, QColor(self.text_color))

        if self._subtitle_drag_enabled():
            painter.save()
            drag_pen = QPen(QColor("#0A84FF"), 1.4, Qt.PenStyle.DashLine)
            drag_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(drag_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.subtitle_rect.adjusted(-4, -4, 4, 4), 10, 10)
            self._draw_subtitle_snap_guides(painter)
            painter.restore()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        hit_index = self._hit_test_sticker(event.position())
        if hit_index is None and self._subtitle_drag_enabled() and self.subtitle_rect.contains(event.position()):
            self._dragging_sticker_index = None
            self._dragging_subtitle = True
            self._subtitle_drag_offset = event.position() - self.subtitle_rect.topLeft()
            self._subtitle_snap_x_percent = None
            self._subtitle_snap_y_percent = None
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if hit_index is None:
            self._dragging_sticker_index = None
            self._dragging_subtitle = False
            return super().mousePressEvent(event)
        self.selected_sticker_index = hit_index
        self.stickerSelected.emit(hit_index)
        sticker_rect = self._sticker_rect(hit_index)
        self._dragging_sticker_index = hit_index
        self._dragging_subtitle = False
        self._drag_offset = event.position() - sticker_rect.topLeft()
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._dragging_subtitle and not self.video_rect.isEmpty() and not self.subtitle_rect.isEmpty():
            safe_rect = self._subtitle_constraint_rect(self.video_rect)
            available_width = max(0.0, safe_rect.width() - self.subtitle_rect.width())
            available_height = max(0.0, safe_rect.height() - self.subtitle_rect.height())
            left = min(
                max(event.position().x() - self._subtitle_drag_offset.x(), safe_rect.left()),
                safe_rect.left() + available_width,
            )
            top = min(
                max(event.position().y() - self._subtitle_drag_offset.y(), safe_rect.top()),
                safe_rect.top() + available_height,
            )
            center_x = left + self.subtitle_rect.width() / 2
            center_y = top + self.subtitle_rect.height() / 2
            raw_x = max(0.0, min(100.0, round(((center_x - self.video_rect.left()) / max(self.video_rect.width(), 1.0)) * 100, 1)))
            raw_y = max(0.0, min(100.0, round(((center_y - self.video_rect.top()) / max(self.video_rect.height(), 1.0)) * 100, 1)))
            self.custom_x, self.custom_y = self._apply_subtitle_snap(raw_x, raw_y)
            self.subtitleMoved.emit(self.custom_x, self.custom_y)
            self.update()
            return
        if self._dragging_sticker_index is None or self.video_rect.isEmpty():
            if self._hit_test_sticker(event.position()) is not None:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            elif self._subtitle_drag_enabled() and self.subtitle_rect.contains(event.position()):
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
            return super().mouseMoveEvent(event)

        index = self._dragging_sticker_index
        sticker_rect = self._sticker_rect(index)
        available_width = max(1.0, self.video_rect.width() - sticker_rect.width())
        available_height = max(1.0, self.video_rect.height() - sticker_rect.height())
        left = min(max(event.position().x() - self._drag_offset.x(), self.video_rect.left()), self.video_rect.left() + available_width)
        top = min(max(event.position().y() - self._drag_offset.y(), self.video_rect.top()), self.video_rect.top() + available_height)
        x_percent = ((left - self.video_rect.left()) / available_width) * 100 if available_width > 0 else 0.0
        y_percent = ((top - self.video_rect.top()) / available_height) * 100 if available_height > 0 else 0.0
        self.stickers[index].x = max(0.0, min(100.0, round(x_percent, 1)))
        self.stickers[index].y = max(0.0, min(100.0, round(y_percent, 1)))
        self.stickerMoved.emit(index, self.stickers[index].x, self.stickers[index].y)
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            had_subtitle_dragging = self._dragging_subtitle
            self._dragging_subtitle = False
            had_dragging = self._dragging_sticker_index is not None
            self._dragging_sticker_index = None
            if self._hit_test_sticker(event.position()) is not None:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            elif self._subtitle_drag_enabled() and self.subtitle_rect.contains(event.position()):
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
            if had_dragging:
                self.stickerMoveFinished.emit()
            if had_subtitle_dragging:
                self._subtitle_snap_x_percent = None
                self._subtitle_snap_y_percent = None
                self.update()
                self.subtitleMoveFinished.emit()
        super().mouseReleaseEvent(event)

    def _subtitle_drag_enabled(self) -> bool:
        return (
            self.allow_subtitle_drag
            and self.enabled_mode
            and self.position == "custom"
            and not self.subtitle_rect.isEmpty()
        )

    def _build_subtitle_layout(self, painter: QPainter, base_rect: QRectF) -> dict[str, object] | None:
        font = QFont("Microsoft YaHei", self.font_size)
        font.setBold(self.bold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, float(self.letter_spacing))
        painter.setFont(font)

        lines = [line.strip() for line in str(self.sample_text).splitlines() if line.strip()]
        if not lines:
            lines = [str(self.sample_text).strip() or "文案字幕草稿预览"]

        available_width = max(40.0, base_rect.width() - 48)
        line_spacing = 8.0

        def measure_block(active_font: QFont):
            painter.setFont(active_font)
            metrics = painter.fontMetrics()
            widths = [metrics.boundingRect(line).width() for line in lines]
            max_width = max(widths) if widths else 0
            line_height = metrics.height()
            total_height = line_height * len(lines) + line_spacing * max(0, len(lines) - 1)
            return metrics, widths, max_width, line_height, total_height

        metrics, widths, max_width, line_height, total_height = measure_block(font)
        if max_width > available_width and max_width > 0:
            scaled_size = max(12.0, self.font_size * available_width / max_width)
            font.setPointSizeF(scaled_size)
            metrics, widths, max_width, line_height, total_height = measure_block(font)

        if max_width <= 0 or total_height <= 0:
            return None

        text_left = base_rect.center().x() - max_width / 2
        if self.position == "top":
            block_top = base_rect.top() + max(34.0, base_rect.height() * 0.1)
        elif self.position == "middle":
            block_top = base_rect.center().y() - total_height / 2
        elif self.position == "custom":
            center_x = base_rect.left() + base_rect.width() * max(0.0, min(100.0, self.custom_x)) / 100
            center_y = base_rect.top() + base_rect.height() * max(0.0, min(100.0, self.custom_y)) / 100
            text_left = center_x - max_width / 2
            block_top = center_y - total_height / 2
        else:
            block_top = base_rect.bottom() - max(24.0, base_rect.height() * 0.07) - total_height

        text_rect = QRectF(text_left, block_top, max_width, total_height)
        if self.background_enabled:
            background_rect = QRectF(
                text_rect.left() - 20,
                text_rect.top() - 12,
                text_rect.width() + 40,
                text_rect.height() + 24,
            )
            visual_rect = QRectF(background_rect)
        else:
            outline_pad = max(10.0, float(max(1, self.outline_width) + max(0, self.shadow_offset) + 6))
            background_rect = QRectF(
                text_rect.left() - outline_pad,
                text_rect.top() - outline_pad,
                text_rect.width() + outline_pad * 2,
                text_rect.height() + outline_pad * 2,
            )
            visual_rect = QRectF(background_rect)

        safe_rect = self._subtitle_constraint_rect(base_rect) if self.position == "custom" else base_rect.adjusted(8, 8, -8, -8)
        shift_x = 0.0
        shift_y = 0.0
        if visual_rect.left() < safe_rect.left():
            shift_x = safe_rect.left() - visual_rect.left()
        elif visual_rect.right() > safe_rect.right():
            shift_x = safe_rect.right() - visual_rect.right()
        if visual_rect.top() < safe_rect.top():
            shift_y = safe_rect.top() - visual_rect.top()
        elif visual_rect.bottom() > safe_rect.bottom():
            shift_y = safe_rect.bottom() - visual_rect.bottom()
        if shift_x or shift_y:
            text_rect.translate(shift_x, shift_y)
            background_rect.translate(shift_x, shift_y)
            visual_rect.translate(shift_x, shift_y)

        return {
            "font": font,
            "metrics": metrics,
            "widths": widths,
            "lines": lines,
            "line_spacing": line_spacing,
            "line_height": line_height,
            "max_width": max_width,
            "block_top": text_rect.top(),
            "text_left": text_rect.left(),
            "background_rect": background_rect,
            "visual_rect": visual_rect,
        }

    def _apply_subtitle_snap(self, x_percent: float, y_percent: float) -> tuple[float, float]:
        snap_points_x = [18.0, 50.0, 82.0]
        snap_points_y = [16.0, 50.0, 84.0]
        snapped_x = self._snap_percent_value(x_percent, snap_points_x)
        snapped_y = self._snap_percent_value(y_percent, snap_points_y)
        snapped_x, snapped_y = normalize_custom_subtitle_position(
            snapped_x,
            snapped_y,
            safe_margin_percent=self.safe_margin_percent,
            region_lock=self.region_lock,
        )
        self._subtitle_snap_x_percent = snapped_x if abs(snapped_x - x_percent) <= 2.8 else None
        self._subtitle_snap_y_percent = snapped_y if abs(snapped_y - y_percent) <= 2.8 else None
        return snapped_x, snapped_y

    def _snap_percent_value(self, value: float, snap_points: list[float]) -> float:
        if not snap_points:
            return value
        nearest = min(snap_points, key=lambda point: abs(point - value))
        return nearest if abs(nearest - value) <= 2.8 else value

    def _draw_subtitle_snap_guides(self, painter: QPainter) -> None:
        if self.video_rect.isEmpty():
            return
        guide_pen = QPen(QColor(10, 132, 255, 110), 1.2, Qt.PenStyle.DashLine)
        guide_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(guide_pen)
        if self._subtitle_snap_x_percent is not None:
            x = self.video_rect.left() + self.video_rect.width() * self._subtitle_snap_x_percent / 100
            painter.drawLine(QPointF(x, self.video_rect.top()), QPointF(x, self.video_rect.bottom()))
        if self._subtitle_snap_y_percent is not None:
            y = self.video_rect.top() + self.video_rect.height() * self._subtitle_snap_y_percent / 100
            painter.drawLine(QPointF(self.video_rect.left(), y), QPointF(self.video_rect.right(), y))

    def _draw_subtitle_constraint_overlay(self, painter: QPainter, base_rect: QRectF) -> None:
        constraint_rect = self._subtitle_constraint_rect(base_rect)
        if constraint_rect.isEmpty():
            return
        fill_color = QColor(10, 132, 255, 16)
        border_pen = QPen(QColor(10, 132, 255, 96), 1.0, Qt.PenStyle.DashLine)
        border_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(border_pen)
        painter.setBrush(fill_color)
        painter.drawRoundedRect(constraint_rect, 10, 10)

    def _subtitle_constraint_rect(self, base_rect: QRectF) -> QRectF:
        if base_rect.isEmpty():
            return QRectF()
        x_min, x_max, y_min, y_max = resolve_custom_subtitle_constraints(
            safe_margin_percent=self.safe_margin_percent,
            region_lock=self.region_lock,
        )
        left = base_rect.left() + base_rect.width() * x_min / 100
        right = base_rect.left() + base_rect.width() * x_max / 100
        top = base_rect.top() + base_rect.height() * y_min / 100
        bottom = base_rect.top() + base_rect.height() * y_max / 100
        return QRectF(left, top, max(0.0, right - left), max(0.0, bottom - top))

    def _aspect_ratio(self) -> float:
        if self.media_height <= 0:
            return 16 / 9
        return self.media_width / self.media_height

    def _resolve_video_rect(self) -> QRectF:
        bounds = QRectF(self.rect()).adjusted(10, 10, -10, -10)
        if bounds.width() <= 0 or bounds.height() <= 0:
            return QRectF()

        ratio = max(self._aspect_ratio(), 0.1)
        target_width = bounds.width()
        target_height = target_width / ratio
        if target_height > bounds.height():
            target_height = bounds.height()
            target_width = target_height * ratio

        x = bounds.x() + (bounds.width() - target_width) / 2
        y = bounds.y() + (bounds.height() - target_height) / 2
        return QRectF(x, y, target_width, target_height)

    def _hit_test_sticker(self, position: QPointF) -> int | None:
        for index in reversed(range(len(self.stickers))):
            if self._sticker_rect(index).contains(position):
                return index
        return None

    def _draw_stickers(self, painter: QPainter) -> None:
        if self.video_rect.isEmpty():
            return
        for index, _sticker in enumerate(self.stickers):
            pixmap = self.sticker_pixmaps[index] if index < len(self.sticker_pixmaps) else None
            if pixmap is None:
                continue
            sticker_rect = self._sticker_rect(index)
            if sticker_rect.isEmpty():
                continue
            painter.save()
            painter.setOpacity(self._sticker_opacity_factor(index))
            painter.drawPixmap(sticker_rect.toRect(), pixmap)
            painter.restore()
            if index == self.selected_sticker_index:
                painter.save()
                outline_pen = QPen(QColor("#0A84FF"), 2.0)
                outline_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                painter.setPen(outline_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(sticker_rect, 10, 10)
                painter.restore()

    def _sticker_rect(self, index: int) -> QRectF:
        if self.video_rect.isEmpty() or index < 0 or index >= len(self.stickers):
            return QRectF()
        pixmap = self.sticker_pixmaps[index] if index < len(self.sticker_pixmaps) else None
        if pixmap is None or pixmap.width() <= 0 or pixmap.height() <= 0:
            return QRectF()
        sticker = self.stickers[index]
        if not self._sticker_visible(sticker):
            return QRectF()
        target_width = max(28.0, self.video_rect.width() * max(0.05, sticker.scale))
        target_height = target_width * (pixmap.height() / pixmap.width())
        available_width = max(0.0, self.video_rect.width() - target_width)
        available_height = max(0.0, self.video_rect.height() - target_height)
        x = self.video_rect.x() + available_width * max(0.0, min(100.0, sticker.x)) / 100
        y_percent = self._sticker_y_percent(sticker)
        y = self.video_rect.y() + available_height * y_percent / 100
        return QRectF(x, y, target_width, target_height)

    def _sticker_visible(self, sticker: StickerItem) -> bool:
        if self.preview_timestamp < max(0.0, sticker.start_time):
            return False
        if sticker.end_time > 0 and self.preview_timestamp > sticker.end_time:
            return False
        return True

    def _sticker_y_percent(self, sticker: StickerItem) -> float:
        final_y = max(0.0, min(100.0, sticker.y))
        if sticker.animation != "slideup":
            return final_y
        entry_duration = 0.35
        if self.preview_timestamp <= sticker.start_time:
            return min(100.0, final_y + 8.0)
        if self.preview_timestamp >= sticker.start_time + entry_duration:
            return final_y
        progress = max(0.0, min(1.0, (self.preview_timestamp - sticker.start_time) / entry_duration))
        start_y = min(100.0, final_y + 8.0)
        return start_y + (final_y - start_y) * progress

    def _sticker_opacity_factor(self, index: int) -> float:
        sticker = self.stickers[index]
        base = max(0.0, min(1.0, sticker.opacity / 100))
        if sticker.animation != "fade":
            return base
        entry_duration = 0.35
        if self.preview_timestamp <= sticker.start_time:
            return 0.0
        if self.preview_timestamp >= sticker.start_time + entry_duration:
            return base
        progress = max(0.0, min(1.0, (self.preview_timestamp - sticker.start_time) / entry_duration))
        return base * progress


class SubtitleTemplateListItemWidget(QWidget):
    def __init__(self, template_id: str, title: str, meta: str, template: dict[str, object] | None) -> None:
        super().__init__()
        self.template_id = template_id
        self.title = title
        self.meta = meta
        self.template = template
        self.selected = False
        self.setMinimumHeight(72)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # type: ignore[override]
        return QSize(280, 76)

    def set_selected(self, selected: bool) -> None:
        if self.selected == selected:
            return
        self.selected = selected
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        outer_rect = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        fill_color = QColor("#EAF3FF") if self.selected else QColor("#FFFFFF")
        border_color = QColor("#0A84FF") if self.selected else QColor("#D7DCE3")
        painter.setPen(QPen(border_color, 1.2 if self.selected else 1.0))
        painter.setBrush(fill_color)
        painter.drawRoundedRect(outer_rect, 10, 10)

        title_rect = QRectF(outer_rect.left() + 12, outer_rect.top() + 8, outer_rect.width() - 24, outer_rect.height() - 28)
        meta_rect = QRectF(outer_rect.left() + 12, outer_rect.bottom() - 22, outer_rect.width() - 24, 16)

        if self.template is None:
            font = QFont("Microsoft YaHei", 13)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor("#222222"))
            painter.drawText(title_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)
        else:
            font = QFont("Microsoft YaHei", max(12, min(24, int(int(self.template["font_size"]) * 0.42))))
            font.setBold(bool(self.template["bold"]))
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, float(self.template["letter_spacing"]) * 0.5)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            display_text = metrics.elidedText(self.title, Qt.TextElideMode.ElideRight, int(title_rect.width()))
            line_height = metrics.height()
            text_width = metrics.horizontalAdvance(display_text)
            text_x = title_rect.left()
            text_y = title_rect.top() + metrics.ascent() + max(0.0, (title_rect.height() - line_height) / 2)

            if bool(self.template["background_enabled"]):
                bar_color = QColor(str(self.template["background_color"]))
                bar_color.setAlphaF(max(0.0, min(1.0, int(self.template["background_opacity"]) / 100)))
                bar_rect = QRectF(text_x - 8, title_rect.top() + 1, min(title_rect.width(), text_width + 18), title_rect.height() - 2)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(bar_color)
                painter.drawRoundedRect(bar_rect, 8, 8)

            if bool(self.template["shadow_enabled"]) and int(self.template["shadow_offset"]) > 0:
                shadow_path = QPainterPath()
                shadow_path.addText(
                    text_x + int(self.template["shadow_offset"]),
                    text_y + int(self.template["shadow_offset"]),
                    font,
                    display_text,
                )
                shadow_color = QColor(str(self.template["shadow_color"]))
                shadow_color.setAlphaF(max(0.0, min(1.0, int(self.template["shadow_opacity"]) / 100)))
                painter.fillPath(shadow_path, shadow_color)

            path = QPainterPath()
            path.addText(text_x, text_y, font, display_text)
            outline_pen = QPen(QColor(str(self.template["outline_color"])), max(1.0, float(int(self.template["outline_width"]) * 0.55)))
            outline_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.strokePath(path, outline_pen)
            painter.fillPath(path, QColor(str(self.template["text_color"])))

        meta_font = QFont("Microsoft YaHei", 9)
        painter.setFont(meta_font)
        painter.setPen(QColor("#667085"))
        painter.drawText(meta_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.meta)


class SectionCard(QFrame):
    toggled = Signal(bool)

    def __init__(self, title: str, *, collapsible: bool = True, expanded: bool = True) -> None:
        super().__init__()
        self.setObjectName("sectionCard")
        self._title = title
        self._collapsible = collapsible
        self._collapsed = False

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        self.title_label = QPushButton()
        self.title_label.setObjectName("sectionTitle")
        self.title_label.setFlat(True)
        self.title_label.setCheckable(collapsible)
        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor if collapsible else Qt.CursorShape.ArrowCursor)
        if collapsible:
            self.title_label.clicked.connect(self._handle_title_clicked)
        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionSummary")
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.summary_label.setVisible(False)

        header_layout.addWidget(self.title_label, 1)
        header_layout.addWidget(self.summary_label, 0)
        root_layout.addWidget(header)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(10)
        root_layout.addWidget(self.body)

        self._refresh_header()
        self.set_collapsed(not expanded)

    def _refresh_header(self) -> None:
        if self._collapsible:
            prefix = "▸" if self._collapsed else "▾"
            self.title_label.setText(f"{prefix} {self._title}")
            self.title_label.setChecked(not self._collapsed)
        else:
            self.title_label.setText(self._title)

    def _handle_title_clicked(self, checked: bool) -> None:
        self.set_collapsed(not checked)

    def set_summary(self, text: str) -> None:
        self.summary_label.setText(str(text or ""))
        self.summary_label.setVisible(bool(str(text or "").strip()))

    def set_collapsed(self, collapsed: bool) -> None:
        collapsed = bool(collapsed) if self._collapsible else False
        if self._collapsed == collapsed:
            self._refresh_header()
            self.body.setVisible(not self._collapsed)
            return
        self._collapsed = collapsed
        self.body.setVisible(not self._collapsed)
        self._refresh_header()
        self.toggled.emit(not self._collapsed)

    def is_collapsed(self) -> bool:
        return self._collapsed


class StableSpinBox(QSpinBox):
    def __init__(self) -> None:
        super().__init__()
        self.valueChanged.connect(self._queue_clear_selection)

    def stepBy(self, steps: int) -> None:  # type: ignore[override]
        super().stepBy(steps)
        self._queue_clear_selection()

    def wheelEvent(self, event) -> None:  # type: ignore[override]
        super().wheelEvent(event)
        self._queue_clear_selection()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        super().mousePressEvent(event)
        self._queue_clear_selection()

    def focusInEvent(self, event) -> None:  # type: ignore[override]
        super().focusInEvent(event)
        self._queue_clear_selection()

    def _queue_clear_selection(self, *_args) -> None:
        QTimer.singleShot(0, self._clear_selection)

    def _clear_selection(self) -> None:
        editor = self.lineEdit()
        if editor is None:
            return
        editor.deselect()
        editor.setCursorPosition(len(editor.text()))


class StableDoubleSpinBox(QDoubleSpinBox):
    def __init__(self) -> None:
        super().__init__()
        self.valueChanged.connect(self._queue_clear_selection)

    def stepBy(self, steps: int) -> None:  # type: ignore[override]
        super().stepBy(steps)
        self._queue_clear_selection()

    def wheelEvent(self, event) -> None:  # type: ignore[override]
        super().wheelEvent(event)
        self._queue_clear_selection()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        super().mousePressEvent(event)
        self._queue_clear_selection()

    def focusInEvent(self, event) -> None:  # type: ignore[override]
        super().focusInEvent(event)
        self._queue_clear_selection()

    def _queue_clear_selection(self, *_args) -> None:
        QTimer.singleShot(0, self._clear_selection)

    def _clear_selection(self) -> None:
        editor = self.lineEdit()
        if editor is None:
            return
        editor.deselect()
        editor.setCursorPosition(len(editor.text()))


class TransitionPickerDialog(QDialog):
    def __init__(self, selected_effect: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("选择转场效果")
        self.resize(540, 620)
        self.selected_effect = selected_effect or DEFAULT_TRANSITION_EFFECT

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        top_row = QWidget()
        top_layout = QHBoxLayout(top_row)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(8)

        top_layout.addWidget(QLabel("转场分组"))
        self.group_filter_input = QComboBox()
        self.group_filter_input.addItem("全部", "__all__")
        self.group_filter_input.addItem("基础", "__basic__")
        for index, (group_name, _items) in enumerate(TRANSITION_GROUP_OPTIONS, start=1):
            self.group_filter_input.addItem(group_name, f"group:{index}")
        self.group_filter_input.currentIndexChanged.connect(self._reload_items)
        top_layout.addWidget(self.group_filter_input)

        self.count_label = QLabel()
        self.count_label.setStyleSheet("color: #666666;")
        top_layout.addStretch(1)
        top_layout.addWidget(self.count_label)
        root_layout.addWidget(top_row)

        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListWidget.ViewMode.ListMode)
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setSpacing(2)
        self.list_widget.itemDoubleClicked.connect(lambda _item: self.accept())
        self.list_widget.currentItemChanged.connect(self._refresh_selection_tip)
        root_layout.addWidget(self.list_widget, 1)

        self.selection_tip = QLabel("未选择转场")
        self.selection_tip.setStyleSheet("color: #666666;")
        root_layout.addWidget(self.selection_tip)

        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        root_layout.addWidget(button_box)

        self._reload_items()

    def _reload_items(self) -> None:
        current_group = str(self.group_filter_input.currentData() or "__all__")
        group_name_filter: str | None = None
        if current_group.startswith("group:"):
            try:
                group_index = int(current_group.split(":", 1)[1]) - 1
                group_name_filter = TRANSITION_GROUP_OPTIONS[group_index][0]
            except (ValueError, IndexError):
                group_name_filter = None
        current_effect = self.selected_effect
        self.list_widget.clear()

        items: list[tuple[str, str, str]] = [(TRANSITION_GROUP_LABELS["none"], TRANSITION_LABELS["none"], "none")]
        for group_name, group_items in TRANSITION_GROUP_OPTIONS:
            for label, value in group_items:
                items.append((group_name, label, value))

        visible_count = 0
        for group_name, label, value in items:
            if current_group == "__basic__":
                if value != "none":
                    continue
            elif group_name_filter is not None and group_name != group_name_filter:
                continue
            item = QListWidgetItem(f"{label}    [{group_name}]")
            item.setData(Qt.ItemDataRole.UserRole, value)
            item.setToolTip(f"{group_name} · {label}")
            self.list_widget.addItem(item)
            visible_count += 1
            if value == current_effect:
                self.list_widget.setCurrentItem(item)

        if self.list_widget.currentItem() is None and self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
        self.count_label.setText(f"共 {visible_count} 个可选转场")
        self._refresh_selection_tip()

    def _refresh_selection_tip(self) -> None:
        current = self.list_widget.currentItem()
        if current is None:
            self.selection_tip.setText("未选择转场")
            return
        effect = str(current.data(Qt.ItemDataRole.UserRole) or DEFAULT_TRANSITION_EFFECT)
        group_name = TRANSITION_GROUP_LABELS.get(effect, "常用")
        self.selection_tip.setText(f"当前选择：{TRANSITION_LABELS.get(effect, effect)} · {group_name}")

    def selected_transition_effect(self) -> str:
        current = self.list_widget.currentItem()
        if current is None:
            return self.selected_effect
        return str(current.data(Qt.ItemDataRole.UserRole) or self.selected_effect)

    def accept(self) -> None:  # type: ignore[override]
        self.selected_effect = self.selected_transition_effect()
        super().accept()


class RenderWorker(QObject):
    progress = Signal(str, int, int)
    succeeded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, request: MixRequest, workspace: WorkspacePaths) -> None:
        super().__init__()
        self.request = request
        self.workspace = workspace

    def run(self) -> None:
        try:
            summary = render_storyboard_mix(
                self.request,
                self.workspace,
                progress_callback=lambda message, current, total: self.progress.emit(message, current, total),
            )
            self.succeeded.emit(summary)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()


class SubtitleDraftWorker(QObject):
    succeeded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(
        self,
        *,
        audio_path: Path,
        script_text: str,
        font_size: int,
    ) -> None:
        super().__init__()
        self.audio_path = audio_path
        self.script_text = script_text
        self.font_size = font_size

    def run(self) -> None:
        try:
            cues = build_script_cues(
                self.script_text,
                probe_duration(self.audio_path),
                font_size=self.font_size,
            )
            self.succeeded.emit(cues)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()


class TransitionPreviewWorker(QObject):
    succeeded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, request: MixRequest, workspace: WorkspacePaths) -> None:
        super().__init__()
        self.request = request
        self.workspace = workspace

    def run(self) -> None:
        try:
            summary = render_transition_preview(self.request, self.workspace)
            self.succeeded.emit(summary)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self, workspace_root: Path) -> None:
        super().__init__()
        self.workspace = WorkspacePaths(workspace_root)
        self.workspace.ensure()
        self.storyboard_folders: list[StoryboardFolder] = []
        self.storyboard_selectors: list[QComboBox] = []
        self.sticker_items: list[StickerItem] = []
        self.last_export_dir: Path | None = None
        self._restoring_state = True
        self._sticker_form_loading = False
        self.content_layout: QBoxLayout | None = None
        self.left_scroll: QScrollArea | None = None
        self.left_content_widget: QWidget | None = None
        self.preview_group: QWidget | None = None
        self.execute_group: QWidget | None = None
        self.storyboard_group_card: SectionCard | None = None
        self.timing_group_card: SectionCard | None = None
        self.subtitle_style_group_card: SectionCard | None = None
        self.subtitle_editor_group: SectionCard | None = None
        self.subtitle_advanced_group: SectionCard | None = None
        self.sticker_group_card: SectionCard | None = None
        self.workflow_button_map: dict[str, QPushButton] = {}
        self.workflow_card_map: dict[str, SectionCard] = {}
        self.workflow_step_cards: dict[str, list[SectionCard]] = {}
        self._current_workflow_step = "storyboard"
        self._syncing_workflow_cards = False
        self._render_thread: QThread | None = None
        self._render_worker: RenderWorker | None = None
        self._subtitle_thread: QThread | None = None
        self._subtitle_worker: SubtitleDraftWorker | None = None
        self._transition_preview_thread: QThread | None = None
        self._transition_preview_worker: TransitionPreviewWorker | None = None
        self._current_render_mode_label = ""
        self._last_transition_preview_path: Path | None = None
        self._applying_subtitle_template = False
        self._current_subtitle_template_id = DEFAULT_SUBTITLE_TEMPLATE_ID
        self._last_subtitle_template_id = DEFAULT_SUBTITLE_TEMPLATE_ID
        self._subtitle_recent_template_ids: list[str] = []
        self._subtitle_favorite_template_ids: list[str] = []
        self._subtitle_template_scope = "recommended"
        self._subtitle_scope_button_map: dict[str, QPushButton] = {}
        self._subtitle_scene_button_map: dict[str, QPushButton] = {}
        self._subtitle_scope_empty_message = ""
        self._subtitle_current_template_visible_in_filter = True
        self._pending_window_size: QSize | None = None
        self._pending_state_save = False
        self._state_save_timer = QTimer(self)
        self._state_save_timer.setSingleShot(True)
        self._state_save_timer.setInterval(350)
        self._state_save_timer.timeout.connect(self._flush_state_save)

        self.setWindowTitle(APP_NAME)
        self.resize(1320, 920)
        self._build_ui()
        self._apply_responsive_layout()
        self.refresh_storyboard_folders()
        self._load_state()

    def _build_ui(self) -> None:
        wrapper = QWidget(self)
        root_layout = QVBoxLayout(wrapper)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)
        root_layout.addWidget(self._build_header())

        storyboard_group = self._build_storyboard_group()
        self.storyboard_group_card = storyboard_group
        timing_group, subtitle_style_group, sticker_group = self._build_parameter_group()
        self.timing_group_card = timing_group
        self.subtitle_style_group_card = subtitle_style_group
        self.sticker_group_card = sticker_group
        execute_group = self._build_execute_group()
        self.execute_group = execute_group
        preview_group = self._build_preview_group()
        self.preview_group = preview_group

        self.workflow_card_map = {
            "storyboard": storyboard_group,
            "timing": timing_group,
            "subtitle": subtitle_style_group,
            "sticker": sticker_group,
        }
        self.workflow_step_cards = {
            "storyboard": [storyboard_group],
            "timing": [timing_group],
            "subtitle": [subtitle_style_group],
            "sticker": [sticker_group],
            "export": [],
        }
        for step_key, cards in self.workflow_step_cards.items():
            for card in cards:
                card.toggled.connect(lambda expanded, key=step_key: self._handle_workflow_card_toggled(key, expanded))

        root_layout.addWidget(self._build_workflow_bar())

        content_panel = QWidget()
        content_layout = QHBoxLayout(content_panel)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(14)
        self.content_layout = content_layout

        left_content = QWidget()
        left_layout = QVBoxLayout(left_content)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        left_layout.addWidget(storyboard_group)
        left_layout.addWidget(timing_group)
        left_layout.addWidget(subtitle_style_group)
        left_layout.addWidget(sticker_group)
        left_layout.addStretch(1)
        self.left_content_widget = left_content

        left_scroll = self._wrap_scroll(left_content)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.left_scroll = left_scroll

        content_layout.addWidget(left_scroll, 5)
        content_layout.addWidget(preview_group, 4)

        root_layout.addWidget(content_panel, 1)
        root_layout.addWidget(execute_group, 0)

        self.setCentralWidget(wrapper)
        self._activate_workflow_step("storyboard", scroll=False)
        self._update_section_summaries()
        self.statusBar().showMessage("准备就绪")

    def _build_workflow_bar(self) -> QWidget:
        panel = SectionCard("工作流程", collapsible=False)
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(8)

        self.workflow_button_map = {}
        steps = [
            ("storyboard", "1. 选素材"),
            ("timing", "2. 设时长"),
            ("subtitle", "3. 花字与字幕"),
            ("sticker", "4. 设贴纸"),
            ("export", "5. 导出"),
        ]
        for step_key, title in steps:
            button = QPushButton(title)
            button.setProperty("workflowStep", True)
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, key=step_key: self._activate_workflow_step(key))
            toolbar_layout.addWidget(button)
            self.workflow_button_map[step_key] = button
        toolbar_layout.addStretch(1)
        panel.body_layout.addWidget(toolbar)
        return panel

    def _activate_workflow_step(self, step_key: str, *, scroll: bool = True) -> None:
        target_card = self.workflow_card_map.get(step_key)
        target_cards = self.workflow_step_cards.get(step_key, [])
        managed_cards: list[SectionCard] = []
        for cards in self.workflow_step_cards.values():
            for card in cards:
                if card not in managed_cards:
                    managed_cards.append(card)

        self._syncing_workflow_cards = True
        try:
            for card in managed_cards:
                should_expand = card in target_cards and card.isVisible()
                card.set_collapsed(not should_expand)
            for key, button in self.workflow_button_map.items():
                button.setChecked(key == step_key)
        finally:
            self._syncing_workflow_cards = False

        self._current_workflow_step = step_key
        if step_key == "export":
            if self.execute_group is not None:
                self.execute_group.setFocus(Qt.FocusReason.OtherFocusReason)
                self.statusBar().showMessage("已切换到导出步骤")
            return
        if target_card is not None and scroll:
            self._scroll_to_workflow_card(target_card)

    def _handle_workflow_card_toggled(self, step_key: str, expanded: bool) -> None:
        if self._syncing_workflow_cards:
            return
        step_cards = [card for card in self.workflow_step_cards.get(step_key, []) if card.isVisible()]
        if not expanded:
            if step_cards and all(card.is_collapsed() for card in step_cards):
                button = self.workflow_button_map.get(step_key)
                if button is not None:
                    button.setChecked(False)
                if self._current_workflow_step == step_key:
                    self._current_workflow_step = ""
                    self.statusBar().showMessage("当前步骤已折叠")
            return
        self._activate_workflow_step(step_key, scroll=False)

    def _scroll_to_workflow_card(self, card: QWidget) -> None:
        if self.left_scroll is None or self.left_content_widget is None:
            return
        scroll_bar = self.left_scroll.verticalScrollBar()
        scroll_bar.setValue(max(0, card.y() - 8))

    def _build_header(self) -> QWidget:
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel(APP_NAME)
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        subtitle = QLabel(APP_SUBTITLE)
        subtitle.setStyleSheet("color: #666666;")

        title_box = QWidget()
        title_layout = QVBoxLayout(title_box)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(2)
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        workspace_label = QLabel(f"工作区：{self.workspace.root.name}")
        workspace_label.setToolTip(str(self.workspace.root))
        workspace_label.setStyleSheet("color: #666666;")
        open_workspace_button = QPushButton("打开工作目录")
        open_workspace_button.clicked.connect(lambda: self._open_path(self.workspace.root, "工作目录"))
        open_storyboards_button = QPushButton("打开分镜目录")
        open_storyboards_button.clicked.connect(lambda: self._open_path(self.workspace.storyboards_dir, "分镜目录"))

        layout.addWidget(title_box)
        layout.addStretch(1)
        layout.addWidget(workspace_label)
        layout.addWidget(open_workspace_button)
        layout.addWidget(open_storyboards_button)
        return panel

    def _build_storyboard_group(self) -> QWidget:
        card = SectionCard("素材", expanded=True)
        layout = card.body_layout
        layout.setSpacing(10)

        primary_toolbar = QWidget()
        primary_toolbar_layout = QHBoxLayout(primary_toolbar)
        primary_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        primary_toolbar_layout.setSpacing(8)

        add_folder_button = QPushButton("添加现有文件夹")
        add_folder_button.clicked.connect(self.add_existing_storyboard_folder)
        create_folder_button = QPushButton("新建文件夹")
        create_folder_button.clicked.connect(self.create_storyboard_folder)
        primary_toolbar_layout.addWidget(add_folder_button)
        primary_toolbar_layout.addWidget(create_folder_button)
        primary_toolbar_layout.addStretch(1)

        secondary_toolbar = QWidget()
        secondary_toolbar_layout = QHBoxLayout(secondary_toolbar)
        secondary_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        secondary_toolbar_layout.setSpacing(8)
        delete_selected_button = QPushButton("删除选中")
        delete_selected_button.clicked.connect(self.delete_selected_storyboard_folders)
        clear_all_button = QPushButton("全部清空")
        clear_all_button.clicked.connect(self.clear_all_storyboard_folders)
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(self.refresh_storyboard_folders)
        secondary_toolbar_layout.addWidget(delete_selected_button)
        secondary_toolbar_layout.addWidget(clear_all_button)
        secondary_toolbar_layout.addWidget(refresh_button)
        secondary_toolbar_layout.addStretch(1)

        self.storyboard_table = QTableWidget(0, 2)
        self.storyboard_table.setHorizontalHeaderLabels(["分镜名称", "文件夹路径"])
        self.storyboard_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.storyboard_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.storyboard_table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.storyboard_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.storyboard_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.storyboard_table.setMinimumHeight(150)

        selector_header = QWidget()
        selector_header_layout = QHBoxLayout(selector_header)
        selector_header_layout.setContentsMargins(0, 0, 0, 0)
        selector_header_layout.setSpacing(8)
        selector_header_layout.addWidget(self._make_section_label("本次任务"))
        selector_header_layout.addStretch(1)
        selector_header_layout.addWidget(QLabel("本次分镜数量"))
        self.storyboard_count_input = StableSpinBox()
        self.storyboard_count_input.setRange(1, 20)
        self.storyboard_count_input.setValue(DEFAULT_STORYBOARD_COUNT)
        self.storyboard_count_input.valueChanged.connect(self._refresh_storyboard_selectors)
        self.storyboard_count_input.valueChanged.connect(self._save_state)
        selector_header_layout.addWidget(self.storyboard_count_input)

        self.storyboard_selector_panel = QWidget()
        self.storyboard_selector_layout = QFormLayout(self.storyboard_selector_panel)
        self.storyboard_selector_layout.setContentsMargins(0, 0, 0, 0)
        self.storyboard_selector_layout.setSpacing(8)

        audio_row = QWidget()
        audio_layout = QHBoxLayout(audio_row)
        audio_layout.setContentsMargins(0, 0, 0, 0)
        audio_layout.setSpacing(8)

        self.audio_input = QLineEdit()
        self.audio_input.setPlaceholderText("选择背景音频；留空则导出无音频视频")
        self.audio_input.textChanged.connect(self._save_state)
        pick_audio_button = QPushButton("选择音频")
        pick_audio_button.clicked.connect(self.pick_audio_file)
        clear_audio_button = QPushButton("清空")
        clear_audio_button.clicked.connect(self.clear_audio_file)
        audio_layout.addWidget(self.audio_input, 1)
        audio_layout.addWidget(pick_audio_button)
        audio_layout.addWidget(clear_audio_button)

        audio_form = QFormLayout()
        audio_form.setContentsMargins(0, 0, 0, 0)
        audio_form.setSpacing(8)
        self._add_form_row(audio_form, "背景音频", audio_row)

        layout.addWidget(primary_toolbar)
        layout.addWidget(secondary_toolbar)
        layout.addWidget(self._make_section_label("已登记分镜"))
        layout.addWidget(self.storyboard_table)
        layout.addWidget(selector_header)
        layout.addWidget(self.storyboard_selector_panel)
        layout.addLayout(audio_form)
        return card

    def _build_parameter_group(self) -> tuple[SectionCard, SectionCard, SectionCard]:

        self.mix_count_input = StableSpinBox()
        self.mix_count_input.setRange(1, 100)
        self.mix_count_input.setValue(DEFAULT_MIX_COUNT)
        self.mix_count_input.valueChanged.connect(self._save_state)

        self.duration_mode_input = QComboBox()
        self.duration_mode_input.addItem("固定时长", "fixed")
        self.duration_mode_input.addItem("随机时长", "random_range")
        self.duration_mode_input.currentIndexChanged.connect(self._sync_duration_mode)
        self.duration_mode_input.currentIndexChanged.connect(self._save_state)
        self.duration_mode_input.currentIndexChanged.connect(self._mark_transition_preview_stale)

        self.segment_duration_input = StableDoubleSpinBox()
        self.segment_duration_input.setRange(0.5, 30.0)
        self.segment_duration_input.setSingleStep(0.5)
        self.segment_duration_input.setDecimals(1)
        self.segment_duration_input.setValue(DEFAULT_SEGMENT_DURATION)
        self.segment_duration_input.valueChanged.connect(self._save_state)
        self.segment_duration_input.valueChanged.connect(self._mark_transition_preview_stale)

        self.segment_duration_min_input = StableDoubleSpinBox()
        self.segment_duration_min_input.setRange(0.5, 30.0)
        self.segment_duration_min_input.setSingleStep(0.5)
        self.segment_duration_min_input.setDecimals(1)
        self.segment_duration_min_input.setValue(DEFAULT_SEGMENT_DURATION_MIN)
        self.segment_duration_min_input.valueChanged.connect(self._save_state)
        self.segment_duration_min_input.valueChanged.connect(self._mark_transition_preview_stale)

        self.segment_duration_max_input = StableDoubleSpinBox()
        self.segment_duration_max_input.setRange(0.5, 30.0)
        self.segment_duration_max_input.setSingleStep(0.5)
        self.segment_duration_max_input.setDecimals(1)
        self.segment_duration_max_input.setValue(DEFAULT_SEGMENT_DURATION_MAX)
        self.segment_duration_max_input.valueChanged.connect(self._save_state)
        self.segment_duration_max_input.valueChanged.connect(self._mark_transition_preview_stale)

        self.transition_effect_input = QComboBox()
        for label, value in TRANSITION_OPTIONS:
            self.transition_effect_input.addItem(label, value)
        self.transition_effect_input.currentIndexChanged.connect(self._refresh_transition_selector_display)
        self.transition_effect_input.currentIndexChanged.connect(self._save_state)
        self.transition_effect_input.currentIndexChanged.connect(self._mark_transition_preview_stale)

        self.transition_duration_input = StableDoubleSpinBox()
        self.transition_duration_input.setRange(0.1, 3.0)
        self.transition_duration_input.setSingleStep(0.1)
        self.transition_duration_input.setDecimals(1)
        self.transition_duration_input.setValue(DEFAULT_TRANSITION_DURATION)
        self.transition_duration_input.valueChanged.connect(self._save_state)
        self.transition_duration_input.valueChanged.connect(self._mark_transition_preview_stale)

        self.transition_effect_display_label = QLabel("无转场")
        self.transition_effect_display_label.setStyleSheet("font-weight: 600;")
        self.transition_group_display_label = QLabel("基础")
        self.transition_group_display_label.setStyleSheet("color: #666666;")
        self.transition_picker_button = QPushButton("选择转场")
        self.transition_picker_button.clicked.connect(self.open_transition_picker)

        transition_text_box = QWidget()
        transition_text_layout = QVBoxLayout(transition_text_box)
        transition_text_layout.setContentsMargins(0, 0, 0, 0)
        transition_text_layout.setSpacing(4)
        transition_text_layout.addWidget(self.transition_effect_display_label)
        transition_text_layout.addWidget(self.transition_group_display_label)
        transition_text_layout.addStretch(1)

        transition_row = QWidget()
        transition_row_layout = QHBoxLayout(transition_row)
        transition_row_layout.setContentsMargins(0, 0, 0, 0)
        transition_row_layout.setSpacing(10)
        transition_row_layout.addWidget(transition_text_box, 1)
        transition_row_layout.addWidget(self.transition_picker_button)

        self.output_dir_input = QLineEdit(str(self.workspace.exports_dir))
        self.output_dir_input.textChanged.connect(self._save_state)
        output_row = QWidget()
        output_layout = QHBoxLayout(output_row)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(8)
        output_browse_button = QPushButton("选择导出目录")
        output_browse_button.clicked.connect(self.pick_output_dir)
        output_layout.addWidget(self.output_dir_input, 1)
        output_layout.addWidget(output_browse_button)

        self.subtitle_mode_input = QComboBox()
        for label, value in SUBTITLE_MODE_OPTIONS:
            self.subtitle_mode_input.addItem(label, value)
        self.subtitle_mode_input.currentIndexChanged.connect(self._sync_subtitle_mode)
        self.subtitle_mode_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_template_category_input = QComboBox()
        for label, value in SUBTITLE_TEMPLATE_CATEGORY_OPTIONS:
            self.subtitle_template_category_input.addItem(label, value)
        self.subtitle_template_category_input.currentIndexChanged.connect(self._handle_subtitle_template_category_changed)
        self.subtitle_template_category_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_template_strength_input = QComboBox()
        for label, value in SUBTITLE_TEMPLATE_STRENGTH_OPTIONS:
            self.subtitle_template_strength_input.addItem(label, value)
        self.subtitle_template_strength_input.currentIndexChanged.connect(self._handle_subtitle_template_strength_changed)
        self.subtitle_template_strength_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_template_search_input = QLineEdit()
        self.subtitle_template_search_input.setPlaceholderText("输入模板名或场景关键词")
        self.subtitle_template_search_input.textChanged.connect(self._handle_subtitle_template_search_changed)

        self.subtitle_template_list = QListWidget()
        self.subtitle_template_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.subtitle_template_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.subtitle_template_list.setSpacing(6)
        self.subtitle_template_list.setMinimumHeight(210)
        self.subtitle_template_list.currentItemChanged.connect(self._handle_subtitle_template_list_changed)
        self._subtitle_template_item_widgets: dict[str, SubtitleTemplateListItemWidget] = {}
        self.reapply_subtitle_template_button = QPushButton("恢复模板原样")
        self.reapply_subtitle_template_button.clicked.connect(self._reapply_last_subtitle_template)
        self.reapply_subtitle_template_button.setEnabled(False)
        self.subtitle_template_description_label = QLabel("先选一个花字模板，下面会自动带出当前风格和适合场景。")
        self.subtitle_template_description_label.setWordWrap(True)
        self.subtitle_template_description_label.setStyleSheet("color: #666666;")
        self.subtitle_template_summary_label = QLabel("样式摘要：当前还没有套用花字模板。")
        self.subtitle_template_summary_label.setWordWrap(True)
        self.subtitle_template_summary_label.setStyleSheet("color: #8A8A8A;")
        self.subtitle_template_preview_widget = SubtitlePreviewWidget()
        self.subtitle_template_preview_widget.setMinimumHeight(170)
        self.subtitle_template_preview_widget.setMaximumHeight(210)
        self.subtitle_template_preview_widget.set_media_geometry(16, 9)
        self.subtitle_template_preview_widget.sample_text = "爆款推荐\n现在下单更划算"
        self._refresh_subtitle_template_options(DEFAULT_SUBTITLE_TEMPLATE_ID)
        self.subtitle_recent_templates_bar = QWidget()
        self.subtitle_recent_templates_layout = QHBoxLayout(self.subtitle_recent_templates_bar)
        self.subtitle_recent_templates_layout.setContentsMargins(0, 0, 0, 0)
        self.subtitle_recent_templates_layout.setSpacing(6)
        self._refresh_subtitle_recent_templates()

        self.subtitle_position_input = QComboBox()
        for label, value in SUBTITLE_POSITION_OPTIONS:
            self.subtitle_position_input.addItem(label, value)
        self.subtitle_position_input.currentIndexChanged.connect(self._sync_subtitle_position_mode)
        self.subtitle_position_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_position_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_custom_x_input = StableDoubleSpinBox()
        self.subtitle_custom_x_input.setRange(0.0, 100.0)
        self.subtitle_custom_x_input.setSingleStep(1.0)
        self.subtitle_custom_x_input.setDecimals(1)
        self.subtitle_custom_x_input.setValue(DEFAULT_SUBTITLE_CUSTOM_X)
        self.subtitle_custom_x_input.valueChanged.connect(self._handle_subtitle_custom_position_input_changed)

        self.subtitle_custom_y_input = StableDoubleSpinBox()
        self.subtitle_custom_y_input.setRange(0.0, 100.0)
        self.subtitle_custom_y_input.setSingleStep(1.0)
        self.subtitle_custom_y_input.setDecimals(1)
        self.subtitle_custom_y_input.setValue(DEFAULT_SUBTITLE_CUSTOM_Y)
        self.subtitle_custom_y_input.valueChanged.connect(self._handle_subtitle_custom_position_input_changed)

        self.subtitle_safe_margin_input = StableDoubleSpinBox()
        self.subtitle_safe_margin_input.setRange(0.0, 20.0)
        self.subtitle_safe_margin_input.setSingleStep(0.5)
        self.subtitle_safe_margin_input.setDecimals(1)
        self.subtitle_safe_margin_input.setValue(DEFAULT_SUBTITLE_SAFE_MARGIN)
        self.subtitle_safe_margin_input.valueChanged.connect(self._handle_subtitle_custom_position_input_changed)

        self.subtitle_region_lock_input = QComboBox()
        for label, value in SUBTITLE_REGION_LOCK_OPTIONS:
            self.subtitle_region_lock_input.addItem(label, value)
        self.subtitle_region_lock_input.currentIndexChanged.connect(self._handle_subtitle_custom_position_input_changed)

        self.subtitle_position_reset_button = QPushButton("只恢复位置")
        self.subtitle_position_reset_button.clicked.connect(self._reset_subtitle_custom_position)
        self.subtitle_recommended_layout_button = QPushButton("恢复推荐布局")
        self.subtitle_recommended_layout_button.clicked.connect(self._apply_recommended_subtitle_layout)
        self.subtitle_show_safe_zone_button = QPushButton("隐藏安全区")
        self.subtitle_show_safe_zone_button.setCheckable(True)
        self.subtitle_show_safe_zone_button.setChecked(DEFAULT_SUBTITLE_SHOW_SAFE_ZONE)
        self.subtitle_show_safe_zone_button.toggled.connect(self._handle_subtitle_safe_zone_toggled)

        self._subtitle_anchor_button_map: dict[str, QPushButton] = {}

        self.subtitle_custom_position_panel = QWidget()
        subtitle_custom_position_layout = QVBoxLayout(self.subtitle_custom_position_panel)
        subtitle_custom_position_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_custom_position_layout.setSpacing(6)
        subtitle_custom_row = QWidget()
        subtitle_custom_row_layout = QHBoxLayout(subtitle_custom_row)
        subtitle_custom_row_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_custom_row_layout.setSpacing(8)
        subtitle_custom_row_layout.addWidget(QLabel("横向"))
        subtitle_custom_row_layout.addWidget(self.subtitle_custom_x_input)
        subtitle_custom_row_layout.addWidget(QLabel("纵向"))
        subtitle_custom_row_layout.addWidget(self.subtitle_custom_y_input)
        subtitle_custom_row_layout.addWidget(self.subtitle_position_reset_button)
        subtitle_custom_row_layout.addStretch(1)
        subtitle_guard_row = QWidget()
        subtitle_guard_row_layout = QHBoxLayout(subtitle_guard_row)
        subtitle_guard_row_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_guard_row_layout.setSpacing(8)
        subtitle_guard_row_layout.addWidget(QLabel("安全边距"))
        subtitle_guard_row_layout.addWidget(self.subtitle_safe_margin_input)
        subtitle_guard_row_layout.addWidget(QLabel("区域锁定"))
        subtitle_guard_row_layout.addWidget(self.subtitle_region_lock_input)
        subtitle_guard_row_layout.addWidget(self.subtitle_show_safe_zone_button)
        subtitle_guard_row_layout.addWidget(self.subtitle_recommended_layout_button)
        subtitle_guard_row_layout.addStretch(1)
        self.subtitle_custom_position_hint_label = QLabel("切到自定义后，可以在右侧预览画面里直接拖动字幕框定位。")
        self.subtitle_custom_position_hint_label.setWordWrap(True)
        self.subtitle_custom_position_hint_label.setStyleSheet("color: #667085;")
        subtitle_anchor_grid = QGridLayout()
        subtitle_anchor_grid.setContentsMargins(0, 0, 0, 0)
        subtitle_anchor_grid.setHorizontalSpacing(6)
        subtitle_anchor_grid.setVerticalSpacing(6)
        anchor_specs = [
            ("top_left", "左上", 0, 0),
            ("top_center", "上方", 0, 1),
            ("top_right", "右上", 0, 2),
            ("middle_left", "左侧", 1, 0),
            ("middle_center", "居中", 1, 1),
            ("middle_right", "右侧", 1, 2),
            ("bottom_left", "左下", 2, 0),
            ("bottom_center", "下方", 2, 1),
            ("bottom_right", "右下", 2, 2),
        ]
        for anchor_id, label, row, column in anchor_specs:
            button = QPushButton(label)
            button.setProperty("subtitleAnchor", True)
            button.clicked.connect(lambda _checked=False, value=anchor_id: self._apply_subtitle_anchor_preset(value))
            self._subtitle_anchor_button_map[anchor_id] = button
            subtitle_anchor_grid.addWidget(button, row, column)
        subtitle_custom_position_layout.addWidget(subtitle_custom_row)
        subtitle_custom_position_layout.addWidget(subtitle_guard_row)
        subtitle_custom_position_layout.addWidget(self._make_section_label("九宫格快捷定位"))
        subtitle_custom_position_layout.addLayout(subtitle_anchor_grid)
        subtitle_custom_position_layout.addWidget(self.subtitle_custom_position_hint_label)
        self.subtitle_custom_position_panel.setVisible(False)

        self.subtitle_font_size_input = StableSpinBox()
        self.subtitle_font_size_input.setRange(18, 120)
        self.subtitle_font_size_input.setValue(DEFAULT_SUBTITLE_FONT_SIZE)
        self.subtitle_font_size_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_font_size_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_font_size_input.valueChanged.connect(self._save_state)

        self.subtitle_bold_input = QComboBox()
        for label, value in SUBTITLE_BOLD_OPTIONS:
            self.subtitle_bold_input.addItem(label, value)
        self.subtitle_bold_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_bold_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_bold_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_letter_spacing_input = StableDoubleSpinBox()
        self.subtitle_letter_spacing_input.setRange(-1.0, 8.0)
        self.subtitle_letter_spacing_input.setSingleStep(0.1)
        self.subtitle_letter_spacing_input.setDecimals(1)
        self.subtitle_letter_spacing_input.setValue(DEFAULT_SUBTITLE_LETTER_SPACING)
        self.subtitle_letter_spacing_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_letter_spacing_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_letter_spacing_input.valueChanged.connect(self._save_state)

        self.subtitle_text_color_input = QComboBox()
        for label, value in SUBTITLE_TEXT_COLOR_OPTIONS:
            self.subtitle_text_color_input.addItem(label, value)
        self.subtitle_text_color_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_text_color_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_text_color_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_outline_color_input = QComboBox()
        for label, value in SUBTITLE_OUTLINE_COLOR_OPTIONS:
            self.subtitle_outline_color_input.addItem(label, value)
        self.subtitle_outline_color_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_outline_color_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_outline_color_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_outline_width_input = StableSpinBox()
        self.subtitle_outline_width_input.setRange(1, 12)
        self.subtitle_outline_width_input.setValue(DEFAULT_SUBTITLE_OUTLINE_WIDTH)
        self.subtitle_outline_width_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_outline_width_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_outline_width_input.valueChanged.connect(self._save_state)

        self.subtitle_background_mode_input = QComboBox()
        for label, value in SUBTITLE_BACKGROUND_OPTIONS:
            self.subtitle_background_mode_input.addItem(label, value)
        self.subtitle_background_mode_input.currentIndexChanged.connect(self._sync_subtitle_mode)
        self.subtitle_background_mode_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_background_mode_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_background_mode_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_background_color_input = QComboBox()
        for label, value in SUBTITLE_BACKGROUND_COLOR_OPTIONS:
            self.subtitle_background_color_input.addItem(label, value)
        self.subtitle_background_color_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_background_color_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_background_color_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_background_opacity_input = StableSpinBox()
        self.subtitle_background_opacity_input.setRange(0, 100)
        self.subtitle_background_opacity_input.setValue(DEFAULT_SUBTITLE_BACKGROUND_OPACITY)
        self.subtitle_background_opacity_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_background_opacity_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_background_opacity_input.valueChanged.connect(self._save_state)

        self.subtitle_shadow_mode_input = QComboBox()
        for label, value in SUBTITLE_SHADOW_OPTIONS:
            self.subtitle_shadow_mode_input.addItem(label, value)
        self.subtitle_shadow_mode_input.currentIndexChanged.connect(self._sync_subtitle_mode)
        self.subtitle_shadow_mode_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_shadow_mode_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_shadow_mode_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_shadow_color_input = QComboBox()
        for label, value in SUBTITLE_SHADOW_COLOR_OPTIONS:
            self.subtitle_shadow_color_input.addItem(label, value)
        self.subtitle_shadow_color_input.currentIndexChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_shadow_color_input.currentIndexChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_shadow_color_input.currentIndexChanged.connect(self._save_state)

        self.subtitle_shadow_opacity_input = StableSpinBox()
        self.subtitle_shadow_opacity_input.setRange(0, 100)
        self.subtitle_shadow_opacity_input.setValue(DEFAULT_SUBTITLE_SHADOW_OPACITY)
        self.subtitle_shadow_opacity_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_shadow_opacity_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_shadow_opacity_input.valueChanged.connect(self._save_state)

        self.subtitle_shadow_offset_input = StableSpinBox()
        self.subtitle_shadow_offset_input.setRange(0, 12)
        self.subtitle_shadow_offset_input.setValue(DEFAULT_SUBTITLE_SHADOW_OFFSET)
        self.subtitle_shadow_offset_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.subtitle_shadow_offset_input.valueChanged.connect(self._handle_subtitle_style_input_changed)
        self.subtitle_shadow_offset_input.valueChanged.connect(self._save_state)

        self.sticker_table = QTableWidget(0, 5)
        self.sticker_table.setHorizontalHeaderLabels(["贴纸", "时段", "位置", "大小", "动效"])
        self.sticker_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.sticker_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.sticker_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.sticker_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.sticker_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.sticker_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.sticker_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.sticker_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.sticker_table.setMinimumHeight(150)
        self.sticker_table.itemSelectionChanged.connect(self._on_sticker_selection_changed)

        sticker_toolbar = QWidget()
        sticker_toolbar_layout = QHBoxLayout(sticker_toolbar)
        sticker_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        sticker_toolbar_layout.setSpacing(8)
        add_sticker_button = QPushButton("添加贴纸")
        add_sticker_button.clicked.connect(self.add_stickers)
        self.replace_sticker_button = QPushButton("替换素材")
        self.replace_sticker_button.clicked.connect(self.replace_selected_sticker)
        self.remove_sticker_button = QPushButton("删除选中")
        self.remove_sticker_button.clicked.connect(self.remove_selected_sticker)
        self.move_sticker_up_button = QPushButton("上移")
        self.move_sticker_up_button.clicked.connect(self.move_selected_sticker_up)
        self.move_sticker_down_button = QPushButton("下移")
        self.move_sticker_down_button.clicked.connect(self.move_selected_sticker_down)
        self.clear_stickers_button = QPushButton("全部清空")
        self.clear_stickers_button.clicked.connect(self.clear_all_stickers)
        sticker_toolbar_layout.addWidget(add_sticker_button)
        sticker_toolbar_layout.addWidget(self.replace_sticker_button)
        sticker_toolbar_layout.addWidget(self.remove_sticker_button)
        sticker_toolbar_layout.addWidget(self.move_sticker_up_button)
        sticker_toolbar_layout.addWidget(self.move_sticker_down_button)
        sticker_toolbar_layout.addWidget(self.clear_stickers_button)
        sticker_toolbar_layout.addStretch(1)

        self.sticker_path_input = QLineEdit()
        self.sticker_path_input.setReadOnly(True)
        self.sticker_path_input.setPlaceholderText("选中贴纸素材")

        self.sticker_x_input = StableDoubleSpinBox()
        self.sticker_x_input.setRange(0.0, 100.0)
        self.sticker_x_input.setSingleStep(1.0)
        self.sticker_x_input.setDecimals(1)
        self.sticker_x_input.setValue(DEFAULT_STICKER_X)
        self.sticker_x_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_y_input = StableDoubleSpinBox()
        self.sticker_y_input.setRange(0.0, 100.0)
        self.sticker_y_input.setSingleStep(1.0)
        self.sticker_y_input.setDecimals(1)
        self.sticker_y_input.setValue(DEFAULT_STICKER_Y)
        self.sticker_y_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_scale_input = StableDoubleSpinBox()
        self.sticker_scale_input.setRange(0.05, 0.8)
        self.sticker_scale_input.setSingleStep(0.01)
        self.sticker_scale_input.setDecimals(2)
        self.sticker_scale_input.setValue(DEFAULT_STICKER_SCALE)
        self.sticker_scale_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_opacity_input = StableSpinBox()
        self.sticker_opacity_input.setRange(0, 100)
        self.sticker_opacity_input.setValue(DEFAULT_STICKER_OPACITY)
        self.sticker_opacity_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_start_input = StableDoubleSpinBox()
        self.sticker_start_input.setRange(0.0, 999.0)
        self.sticker_start_input.setSingleStep(0.1)
        self.sticker_start_input.setDecimals(1)
        self.sticker_start_input.setValue(DEFAULT_STICKER_START)
        self.sticker_start_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_end_input = StableDoubleSpinBox()
        self.sticker_end_input.setRange(0.0, 999.0)
        self.sticker_end_input.setSingleStep(0.1)
        self.sticker_end_input.setDecimals(1)
        self.sticker_end_input.setValue(DEFAULT_STICKER_END)
        self.sticker_end_input.valueChanged.connect(self._update_selected_sticker_from_inputs)

        self.sticker_animation_input = QComboBox()
        for label, value in STICKER_ANIMATION_OPTIONS:
            self.sticker_animation_input.addItem(label, value)
        self.sticker_animation_input.currentIndexChanged.connect(self._update_selected_sticker_from_inputs)

        basic_group = SectionCard("时长与转场", expanded=False)
        basic_layout = QFormLayout()
        basic_layout.setContentsMargins(0, 0, 0, 0)
        basic_layout.setSpacing(10)
        self._add_form_row(basic_layout, "混剪数量", self.mix_count_input)
        self._add_form_row(basic_layout, "时长模式", self.duration_mode_input)
        self._add_form_row(basic_layout, "固定时长", self.segment_duration_input)
        self._add_form_row(basic_layout, "最小时长", self.segment_duration_min_input)
        self._add_form_row(basic_layout, "最大时长", self.segment_duration_max_input)
        self._add_form_row(basic_layout, "转场效果", transition_row)
        self._add_form_row(basic_layout, "转场时长", self.transition_duration_input)
        self._add_form_row(basic_layout, "导出目录", output_row)
        basic_group.body_layout.addLayout(basic_layout)

        sticker_group = SectionCard("贴纸层", expanded=False)
        sticker_layout = sticker_group.body_layout
        sticker_layout.setSpacing(10)
        sticker_layout.addWidget(sticker_toolbar)
        sticker_layout.addWidget(self.sticker_table)
        sticker_form = QFormLayout()
        sticker_form.setContentsMargins(0, 0, 0, 0)
        sticker_form.setSpacing(10)
        self._add_form_row(sticker_form, "当前素材", self.sticker_path_input)
        self._add_form_row(sticker_form, "横向位置", self.sticker_x_input)
        self._add_form_row(sticker_form, "纵向位置", self.sticker_y_input)
        self._add_form_row(sticker_form, "贴纸大小", self.sticker_scale_input)
        self._add_form_row(sticker_form, "透明度", self.sticker_opacity_input)
        self._add_form_row(sticker_form, "开始秒数", self.sticker_start_input)
        self._add_form_row(sticker_form, "结束秒数", self.sticker_end_input)
        self._add_form_row(sticker_form, "入场效果", self.sticker_animation_input)
        sticker_layout.addLayout(sticker_form)
        sticker_tip = QLabel("选中贴纸后，可以直接在右侧预览画布里拖动定位；结束秒数填 0 表示一直显示到成片结尾。")
        sticker_tip.setStyleSheet("color: #666666;")
        sticker_tip.setWordWrap(True)
        sticker_layout.addWidget(sticker_tip)

        subtitle_group = SectionCard("花字与字幕", expanded=False)
        subtitle_group.body_layout.setSpacing(12)

        subtitle_status_panel = QWidget()
        subtitle_status_layout = QHBoxLayout(subtitle_status_panel)
        subtitle_status_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_status_layout.setSpacing(10)

        subtitle_status_text_box = QWidget()
        subtitle_status_text_layout = QVBoxLayout(subtitle_status_text_box)
        subtitle_status_text_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_status_text_layout.setSpacing(4)
        self.subtitle_current_template_label = QLabel("当前模板：自定义")
        self.subtitle_current_template_label.setStyleSheet("font-weight: 600; color: #1F2937;")
        self.subtitle_current_state_label = QLabel("当前状态：未启用")
        self.subtitle_current_state_label.setStyleSheet("color: #666666;")
        self.subtitle_current_action_hint_label = QLabel("先选花字模板，再粘贴文案生成字幕草稿。")
        self.subtitle_current_action_hint_label.setWordWrap(True)
        self.subtitle_current_action_hint_label.setStyleSheet("color: #8A8A8A;")
        subtitle_status_text_layout.addWidget(self.subtitle_current_template_label)
        subtitle_status_text_layout.addWidget(self.subtitle_current_state_label)
        subtitle_status_text_layout.addWidget(self.subtitle_current_action_hint_label)

        subtitle_status_controls = QWidget()
        subtitle_status_controls_layout = QHBoxLayout(subtitle_status_controls)
        subtitle_status_controls_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_status_controls_layout.setSpacing(8)
        subtitle_status_controls_layout.addWidget(QLabel("字幕开关"))
        subtitle_status_controls_layout.addWidget(self.subtitle_mode_input)
        self.subtitle_toggle_favorite_button = QPushButton("收藏模板")
        self.subtitle_toggle_favorite_button.clicked.connect(self._toggle_current_subtitle_template_favorite)
        subtitle_status_controls_layout.addWidget(self.subtitle_toggle_favorite_button)
        subtitle_status_controls_layout.addWidget(self.reapply_subtitle_template_button)
        subtitle_status_controls_layout.addStretch(1)

        subtitle_status_layout.addWidget(subtitle_status_text_box, 1)
        subtitle_status_layout.addWidget(subtitle_status_controls, 0)

        subtitle_scope_bar = QWidget()
        subtitle_scope_layout = QHBoxLayout(subtitle_scope_bar)
        subtitle_scope_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_scope_layout.setSpacing(8)
        subtitle_scope_layout.addWidget(QLabel("模板入口"))
        self._subtitle_scope_button_map = {}
        for scope_id, label in [
            ("recommended", "推荐"),
            ("recent", "最近使用"),
            ("favorites", "收藏"),
            ("all", "全部"),
        ]:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, value=scope_id: self._set_subtitle_template_scope(value))
            self._subtitle_scope_button_map[scope_id] = button
            subtitle_scope_layout.addWidget(button)
        subtitle_scope_layout.addStretch(1)

        subtitle_scene_bar = QWidget()
        subtitle_scene_layout = QHBoxLayout(subtitle_scene_bar)
        subtitle_scene_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_scene_layout.setSpacing(8)
        subtitle_scene_layout.addWidget(QLabel("场景捷径"))
        self._subtitle_scene_button_map = {}
        for label, category_id in SUBTITLE_TEMPLATE_CATEGORY_OPTIONS:
            if category_id == "all":
                continue
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, value=str(category_id): self._set_subtitle_category_quick_filter(value))
            self._subtitle_scene_button_map[str(category_id)] = button
            subtitle_scene_layout.addWidget(button)
        subtitle_scene_layout.addStretch(1)

        subtitle_filter_form = QFormLayout()
        subtitle_filter_form.setContentsMargins(0, 0, 0, 0)
        subtitle_filter_form.setSpacing(10)
        self._add_form_row(subtitle_filter_form, "场景分类", self.subtitle_template_category_input)
        self._add_form_row(subtitle_filter_form, "效果强度", self.subtitle_template_strength_input)
        self._add_form_row(subtitle_filter_form, "搜索模板", self.subtitle_template_search_input)
        self.subtitle_template_filter_summary_label = QLabel("模板入口：推荐 | 当前显示 0 个模板")
        self.subtitle_template_filter_summary_label.setWordWrap(True)
        self.subtitle_template_filter_summary_label.setStyleSheet("color: #667085;")

        self.subtitle_advanced_group = SectionCard("高级微调", expanded=False)
        advanced_grid = QGridLayout()
        advanced_grid.setContentsMargins(0, 0, 0, 0)
        advanced_grid.setHorizontalSpacing(18)
        advanced_grid.setVerticalSpacing(12)

        text_form = QFormLayout()
        text_form.setContentsMargins(0, 0, 0, 0)
        text_form.setSpacing(8)
        self._add_form_row(text_form, "字幕位置", self.subtitle_position_input)
        self._add_form_row(text_form, "自定义位置", self.subtitle_custom_position_panel)
        self._add_form_row(text_form, "字幕字号", self.subtitle_font_size_input)
        self._add_form_row(text_form, "字体粗细", self.subtitle_bold_input)
        self._add_form_row(text_form, "字距", self.subtitle_letter_spacing_input)
        self._add_form_row(text_form, "文字颜色", self.subtitle_text_color_input)

        outline_form = QFormLayout()
        outline_form.setContentsMargins(0, 0, 0, 0)
        outline_form.setSpacing(8)
        self._add_form_row(outline_form, "描边颜色", self.subtitle_outline_color_input)
        self._add_form_row(outline_form, "描边宽度", self.subtitle_outline_width_input)

        background_form = QFormLayout()
        background_form.setContentsMargins(0, 0, 0, 0)
        background_form.setSpacing(8)
        self._add_form_row(background_form, "背景条", self.subtitle_background_mode_input)
        self._add_form_row(background_form, "背景颜色", self.subtitle_background_color_input)
        self._add_form_row(background_form, "背景透明度", self.subtitle_background_opacity_input)

        shadow_form = QFormLayout()
        shadow_form.setContentsMargins(0, 0, 0, 0)
        shadow_form.setSpacing(8)
        self._add_form_row(shadow_form, "阴影", self.subtitle_shadow_mode_input)
        self._add_form_row(shadow_form, "阴影颜色", self.subtitle_shadow_color_input)
        self._add_form_row(shadow_form, "阴影透明度", self.subtitle_shadow_opacity_input)
        self._add_form_row(shadow_form, "阴影偏移", self.subtitle_shadow_offset_input)

        advanced_grid.addWidget(self._build_subtitle_style_panel("文字", text_form), 0, 0)
        advanced_grid.addWidget(self._build_subtitle_style_panel("描边", outline_form), 0, 1)
        advanced_grid.addWidget(self._build_subtitle_style_panel("背景", background_form), 1, 0)
        advanced_grid.addWidget(self._build_subtitle_style_panel("阴影", shadow_form), 1, 1)
        self.subtitle_advanced_group.body_layout.addLayout(advanced_grid)

        self.subtitle_editor_group = self._build_subtitle_editor_group()

        subtitle_group.body_layout.addWidget(subtitle_status_panel)
        subtitle_group.body_layout.addWidget(subtitle_scope_bar)
        subtitle_group.body_layout.addWidget(subtitle_scene_bar)
        subtitle_group.body_layout.addWidget(self._make_section_label("模板选择"))
        subtitle_group.body_layout.addLayout(subtitle_filter_form)
        subtitle_group.body_layout.addWidget(self.subtitle_template_filter_summary_label)
        subtitle_group.body_layout.addWidget(self.subtitle_recent_templates_bar)
        subtitle_group.body_layout.addWidget(self.subtitle_template_list)
        subtitle_group.body_layout.addWidget(self.subtitle_template_description_label)
        subtitle_group.body_layout.addWidget(self.subtitle_template_summary_label)
        subtitle_preview_label = QLabel("模板快速预览")
        subtitle_preview_label.setStyleSheet("font-weight: 600; color: #444444;")
        subtitle_group.body_layout.addWidget(subtitle_preview_label)
        subtitle_group.body_layout.addWidget(self.subtitle_template_preview_widget)
        subtitle_group.body_layout.addWidget(self.subtitle_advanced_group)
        subtitle_group.body_layout.addWidget(self.subtitle_editor_group)
        subtitle_tip = QLabel("建议流程：先选花字模板，再粘贴文案生成字幕草稿；如果继续手动改颜色或字号，状态会自动变成“已微调”。")
        subtitle_tip.setWordWrap(True)
        subtitle_tip.setStyleSheet("color: #666666;")
        subtitle_group.body_layout.addWidget(subtitle_tip)

        self._set_sticker_controls_enabled(False)
        self._refresh_transition_selector_display()
        return basic_group, subtitle_group, sticker_group

    def _build_preview_group(self) -> QWidget:
        group = SectionCard("实时预览", collapsible=False)
        group.setMinimumWidth(320)

        self.subtitle_preview_widget = SubtitlePreviewWidget()
        self.subtitle_preview_widget.stickerMoved.connect(self._handle_preview_sticker_moved)
        self.subtitle_preview_widget.stickerSelected.connect(self._handle_preview_sticker_selected)
        self.subtitle_preview_widget.stickerMoveFinished.connect(self._save_state)
        self.subtitle_preview_widget.subtitleMoved.connect(self._handle_preview_subtitle_moved)
        self.subtitle_preview_widget.subtitleMoveFinished.connect(self._save_state)
        self.preview_selector_input = QComboBox()
        self.preview_selector_input.addItem("自动选择", "auto")
        self.preview_selector_input.currentIndexChanged.connect(self._refresh_preview_background)
        self.preview_selector_input.currentIndexChanged.connect(self._save_state)
        self.preview_timestamp_input = StableDoubleSpinBox()
        self.preview_timestamp_input.setRange(0.0, 999.0)
        self.preview_timestamp_input.setSingleStep(0.1)
        self.preview_timestamp_input.setDecimals(1)
        self.preview_timestamp_input.setValue(DEFAULT_PREVIEW_TIMESTAMP)
        self.preview_timestamp_input.valueChanged.connect(self._refresh_preview_background)
        self.preview_timestamp_input.valueChanged.connect(self._refresh_subtitle_preview)
        self.preview_timestamp_input.valueChanged.connect(self._save_state)
        self.preview_source_label = QLabel("预览来源：未选择素材")
        self.preview_ratio_label = QLabel("比例：-")
        self.preview_resolution_label = QLabel("分辨率：-")
        self.preview_source_label.setStyleSheet("color: #666666;")
        self.preview_ratio_label.setStyleSheet("color: #666666;")
        self.preview_resolution_label.setStyleSheet("color: #666666;")

        self.transition_preview_button = QPushButton("刷新转场预览")
        self.transition_preview_button.clicked.connect(self.refresh_transition_preview)
        self.transition_preview_status_label = QLabel("转场预览：未生成")
        self.transition_preview_status_label.setStyleSheet("color: #666666;")
        self.transition_preview_source_label = QLabel("预览分镜：-")
        self.transition_preview_source_label.setStyleSheet("color: #666666;")

        self.transition_video_widget = QVideoWidget()
        self.transition_video_widget.setMinimumHeight(180)
        self.transition_video_widget.setStyleSheet("background: #111111; border: 1px solid #D0D0D0; border-radius: 4px;")
        self.transition_preview_player = QMediaPlayer(self)
        self.transition_preview_audio = QAudioOutput(self)
        self.transition_preview_audio.setVolume(0.0)
        self.transition_preview_player.setAudioOutput(self.transition_preview_audio)
        self.transition_preview_player.setVideoOutput(self.transition_video_widget)
        self.transition_preview_player.mediaStatusChanged.connect(self._handle_transition_player_status_changed)

        preview_layout = group.body_layout
        preview_layout.setSpacing(8)

        preview_tabs = QTabWidget()

        frame_tab = QWidget()
        frame_tab_layout = QVBoxLayout(frame_tab)
        frame_tab_layout.setContentsMargins(0, 0, 0, 0)
        frame_tab_layout.setSpacing(8)

        preview_selector_row = QWidget()
        preview_selector_layout = QHBoxLayout(preview_selector_row)
        preview_selector_layout.setContentsMargins(0, 0, 0, 0)
        preview_selector_layout.setSpacing(8)
        preview_selector_layout.addWidget(QLabel("预览分镜"))
        preview_selector_layout.addWidget(self.preview_selector_input, 1)
        preview_selector_layout.addWidget(QLabel("预览秒数"))
        preview_selector_layout.addWidget(self.preview_timestamp_input)

        preview_info_row = QWidget()
        preview_info_layout = QHBoxLayout(preview_info_row)
        preview_info_layout.setContentsMargins(0, 0, 0, 0)
        preview_info_layout.setSpacing(10)
        preview_info_layout.addWidget(self.preview_source_label, 1)
        preview_info_layout.addWidget(self.preview_ratio_label)
        preview_info_layout.addWidget(self.preview_resolution_label)

        frame_tab_layout.addWidget(preview_selector_row)
        frame_tab_layout.addWidget(self.subtitle_preview_widget, 1)
        frame_tab_layout.addWidget(preview_info_row)

        transition_tab = QWidget()
        transition_tab_layout = QVBoxLayout(transition_tab)
        transition_tab_layout.setContentsMargins(0, 0, 0, 0)
        transition_tab_layout.setSpacing(8)

        transition_toolbar = QWidget()
        transition_toolbar_layout = QHBoxLayout(transition_toolbar)
        transition_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        transition_toolbar_layout.setSpacing(8)
        transition_toolbar_layout.addWidget(self.transition_preview_button)
        transition_toolbar_layout.addStretch(1)
        transition_toolbar_layout.addWidget(self.transition_preview_status_label)

        transition_info_row = QWidget()
        transition_info_layout = QHBoxLayout(transition_info_row)
        transition_info_layout.setContentsMargins(0, 0, 0, 0)
        transition_info_layout.setSpacing(10)
        transition_info_layout.addWidget(self.transition_preview_source_label, 1)

        transition_tab_layout.addWidget(transition_toolbar)
        transition_tab_layout.addWidget(self.transition_video_widget, 1)
        transition_tab_layout.addWidget(transition_info_row)

        preview_tabs.addTab(frame_tab, "成片画面预览")
        preview_tabs.addTab(transition_tab, "转场预览")

        preview_layout.addWidget(preview_tabs, 1)
        return group

    def _build_execute_group(self) -> QWidget:
        group = SectionCard("导出", collapsible=False)
        layout = group.body_layout
        layout.setSpacing(8)

        button_panel = QWidget()
        button_panel_layout = QVBoxLayout(button_panel)
        button_panel_layout.setContentsMargins(0, 0, 0, 0)
        button_panel_layout.setSpacing(8)

        primary_button_row = QWidget()
        primary_button_layout = QHBoxLayout(primary_button_row)
        primary_button_layout.setContentsMargins(0, 0, 0, 0)
        primary_button_layout.setSpacing(8)

        secondary_button_row = QWidget()
        secondary_button_layout = QHBoxLayout(secondary_button_row)
        secondary_button_layout.setContentsMargins(0, 0, 0, 0)
        secondary_button_layout.setSpacing(8)

        self.preview_button = QPushButton("先预览一条")
        self.preview_button.setObjectName("softPrimaryButton")
        self.preview_button.clicked.connect(self.preview_render)
        self.start_button = QPushButton("开始批量导出")
        self.start_button.setObjectName("accentButton")
        self.start_button.clicked.connect(self.start_render)
        self.open_export_button = QPushButton("打开导出目录")
        self.open_export_button.clicked.connect(self.open_last_export_dir)
        self.reset_button = QPushButton("重新开始")
        self.reset_button.clicked.connect(self.reset_for_next_task)

        primary_button_layout.addWidget(self.preview_button)
        primary_button_layout.addWidget(self.start_button)
        primary_button_layout.addWidget(self.open_export_button)
        primary_button_layout.addStretch(1)

        secondary_button_layout.addWidget(self.reset_button)
        secondary_button_layout.addStretch(1)

        button_panel_layout.addWidget(primary_button_row)
        button_panel_layout.addWidget(secondary_button_row)

        self.progress_label = QLabel("当前状态：等待开始")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.result_output = QPlainTextEdit()
        self.result_output.setReadOnly(True)
        self.result_output.setPlaceholderText("这里会显示预览结果、导出目录和任务记录。")
        self.result_output.setMinimumHeight(72)
        self.result_output.setMaximumHeight(92)

        layout.addWidget(button_panel)
        layout.addWidget(self.progress_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.result_output)
        return group

    def _build_subtitle_editor_group(self) -> QWidget:
        self.subtitle_editor_group = SectionCard("文案与字幕", expanded=True)
        subtitle_editor_layout = self.subtitle_editor_group.body_layout
        subtitle_editor_toolbar = QWidget()
        subtitle_editor_toolbar_layout = QHBoxLayout(subtitle_editor_toolbar)
        subtitle_editor_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        subtitle_editor_toolbar_layout.setSpacing(8)
        self.generate_draft_button = QPushButton("根据文案生成字幕")
        self.generate_draft_button.clicked.connect(self.generate_subtitle_draft)
        self.reflow_draft_button = QPushButton("重新排版字幕")
        self.reflow_draft_button.clicked.connect(self.reflow_subtitle_draft)
        self.clear_draft_button = QPushButton("清空字幕草稿")
        self.clear_draft_button.clicked.connect(self.clear_subtitle_draft)
        self.paste_script_button = QPushButton("粘贴剪贴板文案")
        self.paste_script_button.clicked.connect(self.paste_script_from_clipboard)
        self.clear_script_button = QPushButton("清空文案")
        self.clear_script_button.clicked.connect(self.clear_script_text)
        subtitle_editor_toolbar_layout.addWidget(self.generate_draft_button)
        subtitle_editor_toolbar_layout.addWidget(self.reflow_draft_button)
        subtitle_editor_toolbar_layout.addWidget(self.clear_draft_button)
        subtitle_editor_toolbar_layout.addWidget(self.paste_script_button)
        subtitle_editor_toolbar_layout.addWidget(self.clear_script_button)
        subtitle_editor_toolbar_layout.addStretch(1)

        self.subtitle_script_input = QPlainTextEdit()
        self.subtitle_script_input.setPlaceholderText(
            "把完整文案直接粘贴到这里。系统会先按你的文案拆句，再结合句长、停顿、字号和音频总时长生成字幕草稿；超长内容会自动拆成多条字幕。"
        )
        self.subtitle_script_input.setMinimumHeight(100)
        self.subtitle_script_input.textChanged.connect(self._save_state)
        self.subtitle_script_input.textChanged.connect(self._refresh_subtitle_preview)

        self.subtitle_table = QTableWidget(0, 3)
        self.subtitle_table.setHorizontalHeaderLabels(["开始", "结束", "字幕文本"])
        self.subtitle_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.subtitle_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.subtitle_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.subtitle_table.setMinimumHeight(180)
        self.subtitle_table.itemChanged.connect(self._handle_subtitle_table_item_changed)

        editor_tip = QLabel("把完整文案直接粘贴到这里，系统会按音频时长生成字幕草稿；当前花字模板会直接应用到下面的字幕。")
        editor_tip.setWordWrap(True)
        editor_tip.setStyleSheet("color: #666666;")

        subtitle_editor_layout.addWidget(subtitle_editor_toolbar)
        subtitle_editor_layout.addWidget(editor_tip)
        subtitle_editor_layout.addWidget(QLabel("文案输入（直接粘贴）"))
        subtitle_editor_layout.addWidget(self.subtitle_script_input)
        subtitle_editor_layout.addWidget(QLabel("字幕草稿"))
        subtitle_editor_layout.addWidget(self.subtitle_table)
        self._set_subtitle_editor_visible(False)
        return self.subtitle_editor_group

    def _make_section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("font-weight: 600; color: #444444;")
        return label

    def _build_subtitle_style_panel(self, title: str, form_layout: QFormLayout) -> QWidget:
        panel = QFrame()
        panel.setStyleSheet("QFrame { background: #FAFBFD; border: 1px solid #E6EAF0; border-radius: 10px; }")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(12, 12, 12, 12)
        panel_layout.setSpacing(8)
        panel_layout.addWidget(self._make_section_label(title))
        panel_layout.addLayout(form_layout)
        return panel

    def _make_form_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("formLabel", True)
        label.setFixedWidth(92)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return label

    def _add_form_row(self, layout: QFormLayout, label_text: str, field: QWidget) -> None:
        layout.addRow(self._make_form_label(label_text), field)

    def open_transition_picker(self) -> None:
        dialog = TransitionPickerDialog(
            selected_effect=str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT),
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._set_combo_by_data(self.transition_effect_input, dialog.selected_transition_effect())

    def _refresh_transition_selector_display(self) -> None:
        effect = str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT)
        label = TRANSITION_LABELS.get(effect, "未命名转场")
        group_name = TRANSITION_GROUP_LABELS.get(effect, "常用")
        if hasattr(self, "transition_effect_display_label"):
            self.transition_effect_display_label.setText(label)
        if hasattr(self, "transition_group_display_label"):
            self.transition_group_display_label.setText(group_name)
        self._mark_transition_preview_stale()

    def _mark_transition_preview_stale(self, *_args) -> None:
        if not hasattr(self, "transition_preview_status_label"):
            return
        self._stop_transition_preview_playback()
        effect = str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT)
        label = TRANSITION_LABELS.get(effect, "未命名转场")
        self.transition_preview_status_label.setText(f"转场预览：待刷新（{label}）")
        self.transition_preview_source_label.setText("预览分镜：请点击“刷新转场预览”")

    def refresh_transition_preview(self) -> None:
        if self._is_background_task_running():
            self._show_error("任务进行中", "当前还有任务正在执行，请等待完成后再继续。")
            return
        self._flush_state_save()
        try:
            request = self._build_request(preview_only=True)
        except Exception as exc:
            self._show_error("参数有误", str(exc))
            return
        if len(request.storyboard_folders) < 2:
            self._show_error("分镜不足", "至少需要两个分镜，才能预览转场效果。")
            return

        self.transition_preview_button.setEnabled(False)
        self.transition_preview_status_label.setText("转场预览：正在生成...")
        self.transition_preview_source_label.setText("预览分镜：正在准备素材")
        self.statusBar().showMessage("正在生成转场预览")

        thread = QThread(self)
        worker = TransitionPreviewWorker(request, self.workspace)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.succeeded.connect(self._handle_transition_preview_success)
        worker.failed.connect(self._handle_transition_preview_failure)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(self._handle_transition_preview_thread_finished)
        thread.finished.connect(thread.deleteLater)

        self._transition_preview_thread = thread
        self._transition_preview_worker = worker
        thread.start()

    def _stop_transition_preview_playback(self) -> None:
        if hasattr(self, "transition_preview_player"):
            self.transition_preview_player.stop()

    def _handle_transition_preview_success(self, summary: TransitionPreviewSummary) -> None:
        self._last_transition_preview_path = summary.output_path
        self.transition_preview_player.setSource(QUrl.fromLocalFile(str(summary.output_path)))
        self.transition_preview_player.play()
        label = TRANSITION_LABELS.get(summary.transition_effect_used, summary.transition_effect_used)
        self.transition_preview_status_label.setText(
            f"转场预览：{label} · {summary.transition_duration_used:.1f}s"
        )
        self.transition_preview_source_label.setText(
            f"预览分镜：{' → '.join(summary.source_storyboards[:2])}"
        )
        self.statusBar().showMessage("转场预览已更新")

    def _handle_transition_preview_failure(self, message: str) -> None:
        self._last_transition_preview_path = None
        self._stop_transition_preview_playback()
        self.transition_preview_status_label.setText("转场预览：生成失败")
        self.transition_preview_source_label.setText(message)
        self._show_error("生成转场预览失败", message)

    def _handle_transition_preview_thread_finished(self) -> None:
        self._transition_preview_thread = None
        self._transition_preview_worker = None
        self.transition_preview_button.setEnabled(True)

    def _handle_transition_player_status_changed(self, status) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia and self._last_transition_preview_path is not None:
            self.transition_preview_player.setPosition(0)
            self.transition_preview_player.play()

    def _set_subtitle_editor_visible(self, visible: bool) -> None:
        if self.subtitle_editor_group is None:
            return
        self.subtitle_editor_group.setVisible(True)
        if visible and self._current_workflow_step == "subtitle":
            self.subtitle_editor_group.set_collapsed(False)
        elif not visible:
            self.subtitle_editor_group.set_collapsed(True)
        self._update_section_summaries()

    def refresh_storyboard_folders(self) -> None:
        selected_names = self._current_selected_names()
        clear_visual_file_cache()
        self.storyboard_folders = load_storyboard_folders(self.workspace)
        self.storyboard_table.setRowCount(len(self.storyboard_folders))

        for row, folder in enumerate(self.storyboard_folders):
            name_item = QTableWidgetItem(folder.name)
            path_item = QTableWidgetItem(str(folder.path))
            name_item.setToolTip(folder.name)
            path_item.setToolTip(str(folder.path))
            self.storyboard_table.setItem(row, 0, name_item)
            self.storyboard_table.setItem(row, 1, path_item)

        self._refresh_storyboard_selectors(selected_names)
        self._refresh_preview_background()
        self._update_section_summaries()
        self.statusBar().showMessage(f"已加载 {len(self.storyboard_folders)} 个分镜文件夹")

    def add_existing_storyboard_folder(self) -> None:
        folder_path = QFileDialog.getExistingDirectory(self, "选择分镜文件夹", str(self.workspace.storyboards_dir))
        if not folder_path:
            return

        path = Path(folder_path).resolve()
        if any(folder.path == path for folder in self.storyboard_folders):
            self._show_error("重复路径", "这个分镜文件夹已经登记过了。")
            return

        folder = StoryboardFolder(name=self._make_unique_folder_name(path.name), path=path)
        self.storyboard_folders.append(folder)
        save_storyboard_folders(self.workspace, self.storyboard_folders)
        self.refresh_storyboard_folders()

    def create_storyboard_folder(self) -> None:
        name, confirmed = QInputDialog.getText(self, "新建分镜文件夹", "请输入分镜文件夹名称：")
        cleaned = name.strip()
        if not confirmed or not cleaned:
            return

        folder_name = self._make_unique_folder_name(cleaned)
        folder_path = self.workspace.storyboards_dir / folder_name
        folder_path.mkdir(parents=True, exist_ok=True)
        self.storyboard_folders.append(StoryboardFolder(name=folder_name, path=folder_path))
        save_storyboard_folders(self.workspace, self.storyboard_folders)
        self.refresh_storyboard_folders()

    def delete_selected_storyboard_folders(self) -> None:
        rows = sorted({index.row() for index in self.storyboard_table.selectionModel().selectedRows()}, reverse=True)
        if not rows:
            self._show_error("未选择路径", "请先在上方列表里选中要删除的路径。")
            return

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确认删除选中的 {len(rows)} 条登记路径吗？这不会删除硬盘里的原始文件。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        for row in rows:
            if 0 <= row < len(self.storyboard_folders):
                del self.storyboard_folders[row]
        save_storyboard_folders(self.workspace, self.storyboard_folders)
        self.refresh_storyboard_folders()

    def clear_all_storyboard_folders(self) -> None:
        if not self.storyboard_folders:
            return

        reply = QMessageBox.question(
            self,
            "确认清空",
            "确认一键清空全部登记路径吗？这不会删除硬盘里的原始文件。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.storyboard_folders = []
        save_storyboard_folders(self.workspace, self.storyboard_folders)
        self.refresh_storyboard_folders()

    def pick_audio_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择背景音频",
            str(self.workspace.root),
            "音频文件 (*.mp3 *.wav *.aac *.m4a *.flac *.ogg *.wma)",
        )
        if file_path:
            self.audio_input.setText(file_path)

    def clear_audio_file(self) -> None:
        self.audio_input.clear()

    def add_stickers(self) -> None:
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "添加贴纸素材",
            str(self.workspace.root),
            "图片文件 (*.png *.webp *.jpg *.jpeg *.bmp)",
        )
        if not file_paths:
            return
        for file_path in file_paths:
            sticker_path = Path(file_path).resolve()
            self.sticker_items.append(
                StickerItem(
                    path=str(sticker_path),
                    name=self._make_unique_sticker_name(sticker_path.stem),
                )
            )
        self._refresh_sticker_table(select_index=len(self.sticker_items) - 1)
        self._save_state()

    def replace_selected_sticker(self) -> None:
        index = self._selected_sticker_index()
        if index is None:
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "替换贴纸素材",
            str(self.workspace.root),
            "图片文件 (*.png *.webp *.jpg *.jpeg *.bmp)",
        )
        if not file_path:
            return
        sticker_path = Path(file_path).resolve()
        self.sticker_items[index].path = str(sticker_path)
        self.sticker_items[index].name = self._make_unique_sticker_name(sticker_path.stem, skip_index=index)
        self._refresh_sticker_table(select_index=index)
        self._save_state()

    def remove_selected_sticker(self) -> None:
        index = self._selected_sticker_index()
        if index is None:
            return
        del self.sticker_items[index]
        next_index = min(index, len(self.sticker_items) - 1) if self.sticker_items else None
        self._refresh_sticker_table(select_index=next_index)
        self._save_state()

    def move_selected_sticker_up(self) -> None:
        index = self._selected_sticker_index()
        if index is None or index <= 0:
            return
        self.sticker_items[index - 1], self.sticker_items[index] = self.sticker_items[index], self.sticker_items[index - 1]
        self._refresh_sticker_table(select_index=index - 1)
        self._save_state()

    def move_selected_sticker_down(self) -> None:
        index = self._selected_sticker_index()
        if index is None or index >= len(self.sticker_items) - 1:
            return
        self.sticker_items[index + 1], self.sticker_items[index] = self.sticker_items[index], self.sticker_items[index + 1]
        self._refresh_sticker_table(select_index=index + 1)
        self._save_state()

    def clear_all_stickers(self) -> None:
        if not self.sticker_items:
            return
        self.sticker_items = []
        self._refresh_sticker_table()
        self._save_state()

    def _make_unique_sticker_name(self, base_name: str, skip_index: int | None = None) -> str:
        base = base_name.strip() or "贴纸"
        existing_names = {
            item.name
            for idx, item in enumerate(self.sticker_items)
            if idx != skip_index and item.name.strip()
        }
        if base not in existing_names:
            return base
        index = 2
        while True:
            candidate = f"{base}_{index}"
            if candidate not in existing_names:
                return candidate
            index += 1

    def _selected_sticker_index(self) -> int | None:
        row = self.sticker_table.currentRow()
        if 0 <= row < len(self.sticker_items):
            return row
        return None

    def _set_sticker_controls_enabled(self, enabled: bool) -> None:
        for widget in [
            self.sticker_path_input,
            self.sticker_x_input,
            self.sticker_y_input,
            self.sticker_scale_input,
            self.sticker_opacity_input,
            self.sticker_start_input,
            self.sticker_end_input,
            self.sticker_animation_input,
            self.replace_sticker_button,
            self.remove_sticker_button,
        ]:
            widget.setEnabled(enabled)
        index = self._selected_sticker_index()
        self.move_sticker_up_button.setEnabled(enabled and index is not None and index > 0)
        self.move_sticker_down_button.setEnabled(enabled and index is not None and index < len(self.sticker_items) - 1)
        self.clear_stickers_button.setEnabled(bool(self.sticker_items))

    def _refresh_sticker_table(self, select_index: int | None = None) -> None:
        self.sticker_table.blockSignals(True)
        self.sticker_table.setRowCount(len(self.sticker_items))
        for row, sticker in enumerate(self.sticker_items):
            self._update_sticker_row(row, sticker)
        self.sticker_table.blockSignals(False)

        if select_index is None and self.sticker_items:
            select_index = 0
        if select_index is not None and 0 <= select_index < len(self.sticker_items):
            self.sticker_table.selectRow(select_index)
        elif self.sticker_items:
            self.sticker_table.selectRow(0)
        else:
            self.sticker_table.clearSelection()
        self._on_sticker_selection_changed()

    def _update_sticker_row(self, row: int, sticker: StickerItem) -> None:
        name = sticker.name or Path(sticker.path).stem or f"贴纸 {row + 1}"
        self.sticker_table.setItem(row, 0, QTableWidgetItem(name))
        end_label = "结尾" if sticker.end_time <= 0 else f"{sticker.end_time:.1f}s"
        animation_label = next(
            (label for label, value in STICKER_ANIMATION_OPTIONS if value == sticker.animation),
            sticker.animation,
        )
        self.sticker_table.setItem(row, 1, QTableWidgetItem(f"{sticker.start_time:.1f}s - {end_label}"))
        self.sticker_table.setItem(row, 2, QTableWidgetItem(f"{sticker.x:.1f} / {sticker.y:.1f}"))
        self.sticker_table.setItem(row, 3, QTableWidgetItem(f"{sticker.scale:.2f} · {sticker.opacity}%"))
        self.sticker_table.setItem(row, 4, QTableWidgetItem(animation_label))

    def _on_sticker_selection_changed(self) -> None:
        index = self._selected_sticker_index()
        has_selection = index is not None
        self._set_sticker_controls_enabled(has_selection)
        self._sticker_form_loading = True
        try:
            if not has_selection:
                self.sticker_path_input.clear()
                self.sticker_x_input.setValue(DEFAULT_STICKER_X)
                self.sticker_y_input.setValue(DEFAULT_STICKER_Y)
                self.sticker_scale_input.setValue(DEFAULT_STICKER_SCALE)
                self.sticker_opacity_input.setValue(DEFAULT_STICKER_OPACITY)
                self.sticker_start_input.setValue(DEFAULT_STICKER_START)
                self.sticker_end_input.setValue(DEFAULT_STICKER_END)
                self._set_combo_by_data(self.sticker_animation_input, DEFAULT_STICKER_ANIMATION)
            else:
                sticker = self.sticker_items[index]
                self.sticker_path_input.setText(sticker.path)
                self.sticker_x_input.setValue(sticker.x)
                self.sticker_y_input.setValue(sticker.y)
                self.sticker_scale_input.setValue(sticker.scale)
                self.sticker_opacity_input.setValue(sticker.opacity)
                self.sticker_start_input.setValue(sticker.start_time)
                self.sticker_end_input.setValue(sticker.end_time)
                self._set_combo_by_data(self.sticker_animation_input, sticker.animation)
        finally:
            self._sticker_form_loading = False
        self._refresh_subtitle_preview()

    def _update_selected_sticker_from_inputs(self, *_args) -> None:
        if self._sticker_form_loading:
            return
        index = self._selected_sticker_index()
        if index is None:
            return
        sticker = self.sticker_items[index]
        sticker.x = self.sticker_x_input.value()
        sticker.y = self.sticker_y_input.value()
        sticker.scale = self.sticker_scale_input.value()
        sticker.opacity = self.sticker_opacity_input.value()
        sticker.start_time = self.sticker_start_input.value()
        sticker.end_time = self.sticker_end_input.value()
        sticker.animation = str(self.sticker_animation_input.currentData() or DEFAULT_STICKER_ANIMATION)
        self.sticker_table.blockSignals(True)
        self._update_sticker_row(index, sticker)
        self.sticker_table.blockSignals(False)
        self._refresh_subtitle_preview()
        self._save_state()

    def _handle_preview_sticker_selected(self, index: int) -> None:
        if 0 <= index < len(self.sticker_items):
            self.sticker_table.selectRow(index)

    def _handle_preview_sticker_moved(self, index: int, x: float, y: float) -> None:
        if not 0 <= index < len(self.sticker_items):
            return
        sticker = self.sticker_items[index]
        sticker.x = x
        sticker.y = y
        self._sticker_form_loading = True
        try:
            self.sticker_x_input.setValue(x)
            self.sticker_y_input.setValue(y)
        finally:
            self._sticker_form_loading = False
        self.sticker_table.blockSignals(True)
        self._update_sticker_row(index, sticker)
        self.sticker_table.blockSignals(False)

    def pick_output_dir(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "选择导出目录", self.output_dir_input.text() or str(self.workspace.exports_dir))
        if selected:
            self.output_dir_input.setText(selected)

    def preview_render(self) -> None:
        self._run_render(preview_only=True)

    def start_render(self) -> None:
        self._run_render(preview_only=False)

    def _run_render(self, *, preview_only: bool) -> None:
        if self._is_background_task_running():
            self._show_error("任务进行中", "当前还有任务正在执行，请等待完成后再继续。")
            return
        mode_label = "单条预览" if preview_only else "批量导出"
        try:
            request = self._build_request(preview_only=preview_only)
        except Exception as exc:
            self._show_error("参数有误", str(exc))
            return

        self._save_state()
        self._flush_state_save()
        self._current_render_mode_label = mode_label
        self._set_render_busy(True)
        self.progress_bar.setRange(0, max(request.mix_count, 1))
        self.progress_bar.setValue(0)
        self.progress_label.setText(f"当前状态：正在准备{mode_label}")
        self.result_output.setPlainText(f"正在执行{mode_label}，请稍候...\n")
        self.statusBar().showMessage(f"{mode_label}已开始，请稍候")

        thread = QThread(self)
        worker = RenderWorker(request, self.workspace)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._handle_render_progress)
        worker.succeeded.connect(self._handle_render_success)
        worker.failed.connect(self._handle_render_failure)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(self._handle_render_thread_finished)
        thread.finished.connect(thread.deleteLater)

        self._render_thread = thread
        self._render_worker = worker
        thread.start()

    def open_last_export_dir(self) -> None:
        target = self.last_export_dir
        if target is None:
            target_text = self.output_dir_input.text().strip()
            target = Path(target_text).resolve() if target_text else self.workspace.exports_dir
        self._open_path(target, "导出目录")

    def reset_for_next_task(self) -> None:
        self._restoring_state = True
        try:
            self._stop_transition_preview_playback()
            self._last_transition_preview_path = None
            self.audio_input.clear()
            self.mix_count_input.setValue(DEFAULT_MIX_COUNT)
            self.duration_mode_input.setCurrentIndex(0 if DEFAULT_DURATION_MODE == "fixed" else 1)
            self.segment_duration_input.setValue(DEFAULT_SEGMENT_DURATION)
            self.segment_duration_min_input.setValue(DEFAULT_SEGMENT_DURATION_MIN)
            self.segment_duration_max_input.setValue(DEFAULT_SEGMENT_DURATION_MAX)
            self._set_combo_by_data(self.transition_effect_input, DEFAULT_TRANSITION_EFFECT)
            self.transition_duration_input.setValue(DEFAULT_TRANSITION_DURATION)
            self.sticker_items = []
            self._refresh_sticker_table()
            self._set_combo_by_data(self.subtitle_mode_input, DEFAULT_SUBTITLE_MODE)
            self._set_combo_by_data(self.subtitle_position_input, DEFAULT_SUBTITLE_POSITION)
            self.subtitle_custom_x_input.setValue(DEFAULT_SUBTITLE_CUSTOM_X)
            self.subtitle_custom_y_input.setValue(DEFAULT_SUBTITLE_CUSTOM_Y)
            self.subtitle_safe_margin_input.setValue(DEFAULT_SUBTITLE_SAFE_MARGIN)
            self._set_combo_by_data(self.subtitle_region_lock_input, DEFAULT_SUBTITLE_REGION_LOCK)
            self.subtitle_show_safe_zone_button.setChecked(DEFAULT_SUBTITLE_SHOW_SAFE_ZONE)
            self.subtitle_font_size_input.setValue(DEFAULT_SUBTITLE_FONT_SIZE)
            self._set_combo_by_data(self.subtitle_template_category_input, "all")
            self._set_combo_by_data(self.subtitle_template_strength_input, "all")
            self.subtitle_template_search_input.clear()
            self._refresh_subtitle_recent_templates()
            self._refresh_subtitle_template_options(DEFAULT_SUBTITLE_TEMPLATE_ID)
            self._set_current_subtitle_template_id(DEFAULT_SUBTITLE_TEMPLATE_ID)
            self._last_subtitle_template_id = DEFAULT_SUBTITLE_TEMPLATE_ID
            self._set_combo_by_data(self.subtitle_bold_input, "on" if DEFAULT_SUBTITLE_BOLD else "off")
            self.subtitle_letter_spacing_input.setValue(DEFAULT_SUBTITLE_LETTER_SPACING)
            self._set_combo_by_data(self.subtitle_text_color_input, DEFAULT_SUBTITLE_TEXT_COLOR)
            self._set_combo_by_data(self.subtitle_outline_color_input, DEFAULT_SUBTITLE_OUTLINE_COLOR)
            self.subtitle_outline_width_input.setValue(DEFAULT_SUBTITLE_OUTLINE_WIDTH)
            self._set_combo_by_data(self.subtitle_background_mode_input, "on" if DEFAULT_SUBTITLE_BACKGROUND_ENABLED else "off")
            self._set_combo_by_data(self.subtitle_background_color_input, DEFAULT_SUBTITLE_BACKGROUND_COLOR)
            self.subtitle_background_opacity_input.setValue(DEFAULT_SUBTITLE_BACKGROUND_OPACITY)
            self._set_combo_by_data(self.subtitle_shadow_mode_input, "on" if DEFAULT_SUBTITLE_SHADOW_ENABLED else "off")
            self._set_combo_by_data(self.subtitle_shadow_color_input, DEFAULT_SUBTITLE_SHADOW_COLOR)
            self.subtitle_shadow_opacity_input.setValue(DEFAULT_SUBTITLE_SHADOW_OPACITY)
            self.subtitle_shadow_offset_input.setValue(DEFAULT_SUBTITLE_SHADOW_OFFSET)
            self._set_combo_by_data(self.preview_selector_input, "auto")
            self.preview_timestamp_input.setValue(DEFAULT_PREVIEW_TIMESTAMP)
            self.subtitle_script_input.setPlainText("")
            self.clear_subtitle_draft()
            self.output_dir_input.setText(str(self.workspace.exports_dir))
            self.progress_label.setText("当前状态：等待开始")
            self.progress_bar.setRange(0, 1)
            self.progress_bar.setValue(0)
            self.result_output.clear()
            self._set_subtitle_editor_visible(False)
            self.last_export_dir = None

            default_count = DEFAULT_STORYBOARD_COUNT if self.storyboard_folders else 1
            self.storyboard_count_input.setValue(default_count)
            self._refresh_storyboard_selectors()
        finally:
            self._restoring_state = False

        self._subtitle_template_scope = "recommended"
        self._sync_subtitle_scope_buttons()
        self._sync_subtitle_scene_buttons()
        self._sync_duration_mode()
        self._sync_subtitle_mode()
        self._refresh_subtitle_preview()
        self._mark_transition_preview_stale()
        self._save_state()

    def _refresh_storyboard_selectors(self, selected_names: list[str] | int | None = None) -> None:
        current_names = selected_names if isinstance(selected_names, list) else self._current_selected_names()
        while self.storyboard_selector_layout.rowCount():
            self.storyboard_selector_layout.removeRow(0)
        self.storyboard_selectors.clear()

        folder_names = [folder.name for folder in self.storyboard_folders]
        if not current_names and folder_names:
            current_names = [folder_names[index % len(folder_names)] for index in range(self.storyboard_count_input.value())]

        for index in range(self.storyboard_count_input.value()):
            combo = QComboBox()
            combo.addItem("请选择分镜文件夹", "")
            for folder in self.storyboard_folders:
                combo.addItem(folder.name, folder.name)

            desired_name = current_names[index] if index < len(current_names) else ""
            if desired_name and desired_name in folder_names:
                self._set_combo_by_data(combo, desired_name)
            elif folder_names:
                self._set_combo_by_data(combo, folder_names[index % len(folder_names)])

            combo.currentIndexChanged.connect(self._save_state)
            combo.currentIndexChanged.connect(self._refresh_preview_selector_options)
            combo.currentIndexChanged.connect(self._refresh_preview_background)
            combo.currentIndexChanged.connect(self._mark_transition_preview_stale)
            self.storyboard_selectors.append(combo)
            self.storyboard_selector_layout.addRow(f"分镜 {index + 1}", combo)

        self._refresh_preview_selector_options()
        self._refresh_preview_background()
        if not self._restoring_state:
            self._save_state()

    def _refresh_preview_selector_options(self, _index: int | None = None) -> None:
        current_value = str(self.preview_selector_input.currentData() or "auto")
        selected_names = self._current_selected_names()

        self.preview_selector_input.blockSignals(True)
        self.preview_selector_input.clear()
        self.preview_selector_input.addItem("自动选择", "auto")
        for index, folder_name in enumerate(selected_names, start=1):
            label = f"分镜 {index}（{folder_name}）" if folder_name else f"分镜 {index}"
            self.preview_selector_input.addItem(label, f"slot:{index - 1}")
        if not selected_names:
            for folder in self.storyboard_folders:
                self.preview_selector_input.addItem(f"文件夹（{folder.name}）", f"folder:{folder.name}")

        target = current_value if self.preview_selector_input.findData(current_value) >= 0 else "auto"
        self._set_combo_by_data(self.preview_selector_input, target)
        self.preview_selector_input.blockSignals(False)

    def _sync_duration_mode(self) -> None:
        is_fixed = self.duration_mode_input.currentData() == "fixed"
        self.segment_duration_input.setEnabled(is_fixed)
        self.segment_duration_min_input.setEnabled(not is_fixed)
        self.segment_duration_max_input.setEnabled(not is_fixed)
        self._update_section_summaries()

    def _sync_subtitle_mode(self) -> None:
        subtitle_mode = self.subtitle_mode_input.currentData()
        subtitle_enabled = subtitle_mode == "script"
        busy = self._is_background_task_running()
        background_enabled = self.subtitle_background_mode_input.currentData() == "on"
        shadow_enabled = self.subtitle_shadow_mode_input.currentData() == "on"
        subtitle_template_controls_enabled = not busy
        subtitle_style_controls_enabled = not busy
        subtitle_script_controls_enabled = subtitle_enabled and not busy
        for widget in [
            self.subtitle_template_category_input,
            self.subtitle_template_strength_input,
            self.subtitle_template_search_input,
            self.subtitle_recent_templates_bar,
            self.subtitle_template_list,
            self.subtitle_toggle_favorite_button,
            self.reapply_subtitle_template_button,
        ]:
            widget.setEnabled(subtitle_template_controls_enabled)
        for widget in [
            self.subtitle_position_input,
            self.subtitle_font_size_input,
            self.subtitle_bold_input,
            self.subtitle_letter_spacing_input,
            self.subtitle_text_color_input,
            self.subtitle_outline_color_input,
            self.subtitle_outline_width_input,
            self.subtitle_background_mode_input,
            self.subtitle_shadow_mode_input,
        ]:
            widget.setEnabled(subtitle_style_controls_enabled)
        for widget in [
            self.generate_draft_button,
            self.reflow_draft_button,
            self.clear_draft_button,
        ]:
            widget.setEnabled(subtitle_script_controls_enabled)
        self.subtitle_background_color_input.setEnabled(background_enabled and subtitle_style_controls_enabled)
        self.subtitle_background_opacity_input.setEnabled(background_enabled and subtitle_style_controls_enabled)
        self.subtitle_shadow_color_input.setEnabled(shadow_enabled and subtitle_style_controls_enabled)
        self.subtitle_shadow_opacity_input.setEnabled(shadow_enabled and subtitle_style_controls_enabled)
        self.subtitle_shadow_offset_input.setEnabled(shadow_enabled and subtitle_style_controls_enabled)
        self._sync_subtitle_position_mode(subtitle_style_controls_enabled=subtitle_style_controls_enabled)
        self.subtitle_script_input.setEnabled(subtitle_script_controls_enabled)
        self.paste_script_button.setEnabled(subtitle_script_controls_enabled)
        self.clear_script_button.setEnabled(subtitle_script_controls_enabled)
        self.subtitle_table.setEnabled(subtitle_script_controls_enabled)
        if self.subtitle_advanced_group is not None:
            self.subtitle_advanced_group.setEnabled(True)
        if subtitle_enabled:
            self._set_subtitle_editor_visible(True)
        else:
            self._set_subtitle_editor_visible(False)
        self._refresh_subtitle_preview()
        self._update_subtitle_workspace_status()
        self._update_section_summaries()

    def _sync_subtitle_position_mode(self, *_args, subtitle_style_controls_enabled: bool | None = None) -> None:
        if not hasattr(self, "subtitle_custom_position_panel"):
            return
        is_custom = str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION) == "custom"
        can_edit = (not self._is_background_task_running()) if subtitle_style_controls_enabled is None else subtitle_style_controls_enabled
        self.subtitle_custom_position_panel.setVisible(is_custom)
        if is_custom and self.subtitle_advanced_group is not None:
            self.subtitle_advanced_group.set_collapsed(False)
        self.subtitle_custom_x_input.setEnabled(is_custom and can_edit)
        self.subtitle_custom_y_input.setEnabled(is_custom and can_edit)
        self.subtitle_safe_margin_input.setEnabled(is_custom and can_edit)
        self.subtitle_region_lock_input.setEnabled(is_custom and can_edit)
        self.subtitle_position_reset_button.setEnabled(is_custom and can_edit)
        self.subtitle_recommended_layout_button.setEnabled(is_custom and can_edit)
        self.subtitle_show_safe_zone_button.setEnabled(is_custom and can_edit)
        for button in getattr(self, "_subtitle_anchor_button_map", {}).values():
            button.setEnabled(is_custom and can_edit)
        subtitle_enabled = self.subtitle_mode_input.currentData() == "script"
        if subtitle_enabled:
            hint = "右侧预览支持直接拖动字幕框；安全边距会约束边缘距离，区域锁定会把字幕限制在上/中/下对应区域。"
        else:
            hint = "可以先用九宫格、边距和区域锁定设定位置；打开字幕开关后，再到右侧预览里拖动精调。"
        self.subtitle_custom_position_hint_label.setText(hint)

    def _handle_subtitle_custom_position_input_changed(self) -> None:
        self._normalize_subtitle_custom_position_inputs()
        self._sync_subtitle_position_mode()
        self._refresh_subtitle_preview()
        self._save_state()

    def _current_subtitle_region_lock(self) -> str:
        return str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK)

    def _subtitle_anchor_label(self, anchor_id: str) -> str:
        button = self._subtitle_anchor_button_map.get(anchor_id)
        return button.text() if button is not None else anchor_id

    def _infer_subtitle_anchor_id(self, x_percent: float, y_percent: float) -> str:
        if x_percent <= 34.0:
            horizontal = "left"
        elif x_percent >= 66.0:
            horizontal = "right"
        else:
            horizontal = "center"

        region_lock = self._current_subtitle_region_lock()
        if region_lock in {"top", "middle", "bottom"}:
            vertical = region_lock
        elif y_percent <= 33.0:
            vertical = "top"
        elif y_percent >= 67.0:
            vertical = "bottom"
        else:
            vertical = "middle"
        return f"{vertical}_{horizontal}"

    def _reset_subtitle_custom_position(self) -> None:
        self.subtitle_custom_x_input.setValue(DEFAULT_SUBTITLE_CUSTOM_X)
        self.subtitle_custom_y_input.setValue(DEFAULT_SUBTITLE_CUSTOM_Y)
        region_lock = self._current_subtitle_region_lock()
        if region_lock == DEFAULT_SUBTITLE_REGION_LOCK:
            self.statusBar().showMessage("字幕位置已恢复到底部居中")
            return
        actual_anchor = self._infer_subtitle_anchor_id(
            self.subtitle_custom_x_input.value(),
            self.subtitle_custom_y_input.value(),
        )
        self.statusBar().showMessage(
            f"字幕位置已恢复到当前锁区默认位置（{self._subtitle_anchor_label(actual_anchor)}）"
        )

    def _apply_recommended_subtitle_layout(self) -> None:
        if str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION) != "custom":
            self._set_combo_by_data(self.subtitle_position_input, "custom")
        self.subtitle_safe_margin_input.setValue(DEFAULT_SUBTITLE_SAFE_MARGIN)
        self._set_combo_by_data(self.subtitle_region_lock_input, "bottom")
        self.subtitle_custom_x_input.setValue(DEFAULT_SUBTITLE_CUSTOM_X)
        self.subtitle_custom_y_input.setValue(DEFAULT_SUBTITLE_CUSTOM_Y)
        if not self.subtitle_show_safe_zone_button.isChecked():
            self.subtitle_show_safe_zone_button.setChecked(True)
        self.statusBar().showMessage("已恢复推荐布局：底部居中 / 安全边距 6 / 下方区域")

    def _handle_subtitle_safe_zone_toggled(self, checked: bool) -> None:
        self.subtitle_show_safe_zone_button.setText("隐藏安全区" if checked else "显示安全区")
        self._refresh_subtitle_preview()
        self._save_state()

    def _apply_subtitle_anchor_preset(self, anchor_id: str) -> None:
        preset_map = {
            "top_left": (18.0, 16.0),
            "top_center": (50.0, 16.0),
            "top_right": (82.0, 16.0),
            "middle_left": (18.0, 50.0),
            "middle_center": (50.0, 50.0),
            "middle_right": (82.0, 50.0),
            "bottom_left": (18.0, 84.0),
            "bottom_center": (50.0, 84.0),
            "bottom_right": (82.0, 84.0),
        }
        target = preset_map.get(anchor_id)
        if target is None:
            return
        if str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION) != "custom":
            self._set_combo_by_data(self.subtitle_position_input, "custom")
        self.subtitle_custom_x_input.setValue(target[0])
        self.subtitle_custom_y_input.setValue(target[1])
        requested_label = self._subtitle_anchor_label(anchor_id)
        actual_anchor = self._infer_subtitle_anchor_id(
            self.subtitle_custom_x_input.value(),
            self.subtitle_custom_y_input.value(),
        )
        actual_label = self._subtitle_anchor_label(actual_anchor)
        if actual_anchor == anchor_id:
            self.statusBar().showMessage(f"已应用九宫格定位：{requested_label}")
            return
        region_lock = self._current_subtitle_region_lock()
        if region_lock != DEFAULT_SUBTITLE_REGION_LOCK:
            self.statusBar().showMessage(
                f"已应用九宫格定位：{requested_label}（受{self.subtitle_region_lock_input.currentText()}限制，实际落在{actual_label}）"
            )
            return
        self.statusBar().showMessage(
            f"已应用九宫格定位：{requested_label}（已按安全边距调整到{actual_label}）"
        )

    def _normalize_subtitle_custom_position_inputs(self) -> None:
        normalized_x, normalized_y = normalize_custom_subtitle_position(
            self.subtitle_custom_x_input.value(),
            self.subtitle_custom_y_input.value(),
            safe_margin_percent=self.subtitle_safe_margin_input.value(),
            region_lock=str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK),
        )
        if (
            abs(normalized_x - self.subtitle_custom_x_input.value()) < 0.01
            and abs(normalized_y - self.subtitle_custom_y_input.value()) < 0.01
        ):
            return
        self.subtitle_custom_x_input.blockSignals(True)
        self.subtitle_custom_y_input.blockSignals(True)
        try:
            self.subtitle_custom_x_input.setValue(normalized_x)
            self.subtitle_custom_y_input.setValue(normalized_y)
        finally:
            self.subtitle_custom_x_input.blockSignals(False)
            self.subtitle_custom_y_input.blockSignals(False)

    def _handle_preview_subtitle_moved(self, x_percent: float, y_percent: float) -> None:
        self.subtitle_custom_x_input.blockSignals(True)
        self.subtitle_custom_y_input.blockSignals(True)
        try:
            self.subtitle_custom_x_input.setValue(x_percent)
            self.subtitle_custom_y_input.setValue(y_percent)
        finally:
            self.subtitle_custom_x_input.blockSignals(False)
            self.subtitle_custom_y_input.blockSignals(False)
        self._refresh_subtitle_template_preview()
        self._update_section_summaries()
        self.statusBar().showMessage(f"字幕位置已更新：横向 {x_percent:.1f}% / 纵向 {y_percent:.1f}%")

    def _update_section_summaries(self) -> None:
        self._update_subtitle_workspace_status()
        if self.storyboard_group_card is not None and hasattr(self, "storyboard_count_input"):
            selected_count = len(self._current_selected_names())
            self.storyboard_group_card.set_summary(
                f"素材库 {len(self.storyboard_folders)} 个 | 本次分镜 {self.storyboard_count_input.value()} 段 | 已选 {selected_count} 段"
            )

        if self.timing_group_card is not None and hasattr(self, "duration_mode_input"):
            duration_mode = str(self.duration_mode_input.currentData() or DEFAULT_DURATION_MODE)
            if duration_mode == "fixed":
                duration_text = f"固定 {self.segment_duration_input.value():.1f}s"
            else:
                duration_text = f"随机 {self.segment_duration_min_input.value():.1f}-{self.segment_duration_max_input.value():.1f}s"
            transition_label = TRANSITION_LABELS.get(
                str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT),
                "未命名转场",
            )
            self.timing_group_card.set_summary(
                f"数量 {self.mix_count_input.value()} | {duration_text} | 转场 {transition_label} {self.transition_duration_input.value():.1f}s"
            )

        if self.subtitle_style_group_card is not None and hasattr(self, "subtitle_mode_input"):
            subtitle_mode = str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE)
            if subtitle_mode == "script":
                template_label = self._current_subtitle_template_display_name()
                state_label = self._current_subtitle_style_state()
                cue_count = self.subtitle_table.rowCount() if hasattr(self, "subtitle_table") else 0
                position_value = str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION)
                if position_value == "custom":
                    region_label = self.subtitle_region_lock_input.currentText().strip() or "不锁定"
                    position_text = (
                        f"自定义 {self.subtitle_custom_x_input.value():.0f}/{self.subtitle_custom_y_input.value():.0f}"
                        f" | 边距 {self.subtitle_safe_margin_input.value():.0f}"
                        f" | {region_label}"
                    )
                else:
                    position_text = self.subtitle_position_input.currentText().strip() or "底部"
                self.subtitle_style_group_card.set_summary(
                    f"{state_label} | 花字 {template_label} | 位置 {position_text} | 草稿 {cue_count} 条"
                )
            else:
                self.subtitle_style_group_card.set_summary("未启用")

        if self.subtitle_editor_group is not None and hasattr(self, "subtitle_script_input"):
            script_length = len(self.subtitle_script_input.toPlainText().strip())
            cue_count = self.subtitle_table.rowCount() if hasattr(self, "subtitle_table") else 0
            self.subtitle_editor_group.set_summary(f"文案 {script_length} 字 | 字幕 {cue_count} 条")

        if self.sticker_group_card is not None:
            self.sticker_group_card.set_summary(f"贴纸 {len(self.sticker_items)} 个")

        if self.execute_group is not None and isinstance(self.execute_group, SectionCard):
            output_dir = self.output_dir_input.text().strip() if hasattr(self, "output_dir_input") else ""
            output_name = Path(output_dir).name if output_dir else "-"
            self.execute_group.set_summary(f"导出目录：{output_name}")

    def _normalize_template_search_text(self, value: str) -> str:
        return "".join(str(value or "").casefold().split())

    def _subtitle_style_matches_template(self, template_id: str) -> bool:
        template = SUBTITLE_TEMPLATE_MAP.get(str(template_id or ""))
        if template is None:
            return False
        return (
            self.subtitle_font_size_input.value() == int(template["font_size"])
            and (self.subtitle_bold_input.currentData() == "on") == bool(template["bold"])
            and abs(self.subtitle_letter_spacing_input.value() - float(template["letter_spacing"])) < 0.05
            and str(self.subtitle_text_color_input.currentData() or DEFAULT_SUBTITLE_TEXT_COLOR) == str(template["text_color"])
            and str(self.subtitle_outline_color_input.currentData() or DEFAULT_SUBTITLE_OUTLINE_COLOR) == str(template["outline_color"])
            and self.subtitle_outline_width_input.value() == int(template["outline_width"])
            and (self.subtitle_background_mode_input.currentData() == "on") == bool(template["background_enabled"])
            and str(self.subtitle_background_color_input.currentData() or DEFAULT_SUBTITLE_BACKGROUND_COLOR) == str(template["background_color"])
            and self.subtitle_background_opacity_input.value() == int(template["background_opacity"])
            and (self.subtitle_shadow_mode_input.currentData() == "on") == bool(template["shadow_enabled"])
            and str(self.subtitle_shadow_color_input.currentData() or DEFAULT_SUBTITLE_SHADOW_COLOR) == str(template["shadow_color"])
            and self.subtitle_shadow_opacity_input.value() == int(template["shadow_opacity"])
            and self.subtitle_shadow_offset_input.value() == int(template["shadow_offset"])
        )

    def _current_subtitle_template_display_name(self) -> str:
        template_id = self._current_subtitle_template_id_value()
        if template_id != DEFAULT_SUBTITLE_TEMPLATE_ID:
            template = SUBTITLE_TEMPLATE_MAP.get(template_id)
            return str(template.get("label", template_id)) if template is not None else template_id
        if self._last_subtitle_template_id in SUBTITLE_TEMPLATE_MAP:
            last_template = SUBTITLE_TEMPLATE_MAP[self._last_subtitle_template_id]
            return f"自定义（基于 {last_template['label']}）"
        return "自定义"

    def _current_subtitle_style_state(self) -> str:
        subtitle_mode = str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE)
        if subtitle_mode != "script":
            return "未启用"
        template_id = self._current_subtitle_template_id_value()
        if template_id != DEFAULT_SUBTITLE_TEMPLATE_ID and template_id in SUBTITLE_TEMPLATE_MAP:
            return "模板原样"
        if self._last_subtitle_template_id in SUBTITLE_TEMPLATE_MAP:
            if self._subtitle_style_matches_template(self._last_subtitle_template_id):
                return "模板原样"
            return "已微调"
        return "完全自定义"

    def _update_subtitle_workspace_status(self) -> None:
        if not hasattr(self, "subtitle_current_template_label"):
            return
        template_name = self._current_subtitle_template_display_name()
        state_label = self._current_subtitle_style_state()
        action_template_id = self._current_subtitle_template_action_id()
        favorite_suffix = " · 已收藏" if action_template_id in self._subtitle_favorite_template_ids else ""
        self.subtitle_current_template_label.setText(f"当前模板：{template_name}{favorite_suffix}")
        self.subtitle_current_state_label.setText(f"当前状态：{state_label}")

        if state_label == "未启用":
            if action_template_id in SUBTITLE_TEMPLATE_MAP:
                hint = "当前已经可以浏览和选择花字模板；打开字幕开关后，所选模板会直接用于导出。"
            else:
                hint = "当前可以先挑选花字模板和细调样式；打开字幕开关后，再生成字幕草稿导出。"
            state_color = "#8A8A8A"
        elif state_label == "模板原样":
            hint = "当前预览和导出会直接使用模板原样效果，适合快速出片。"
            state_color = "#157347"
        elif state_label == "已微调":
            hint = "你已经在模板基础上改过参数，可继续微调，或点“恢复模板原样”快速回退。"
            state_color = "#B26A00"
        else:
            hint = "当前是完全自定义样式，没有绑定具体模板，可以自由细调。"
            state_color = "#8A8A8A"
        self.subtitle_current_state_label.setStyleSheet(f"color: {state_color};")
        self.subtitle_current_action_hint_label.setText(hint)

        can_restore = (
            self._last_subtitle_template_id in SUBTITLE_TEMPLATE_MAP
            and self.subtitle_mode_input.currentData() == "script"
            and not self._subtitle_style_matches_template(self._last_subtitle_template_id)
        )
        self.reapply_subtitle_template_button.setEnabled(can_restore and not self._is_background_task_running())
        can_toggle_favorite = action_template_id in SUBTITLE_TEMPLATE_MAP
        self.subtitle_toggle_favorite_button.setEnabled(can_toggle_favorite)
        if action_template_id in self._subtitle_favorite_template_ids:
            self.subtitle_toggle_favorite_button.setText("取消收藏")
        else:
            self.subtitle_toggle_favorite_button.setText("收藏模板")

    def _toggle_current_subtitle_template_favorite(self) -> None:
        template_id = self._current_subtitle_template_action_id()
        if template_id not in SUBTITLE_TEMPLATE_MAP:
            return
        favorites = list(self._subtitle_favorite_template_ids)
        if template_id in favorites:
            favorites = [item for item in favorites if item != template_id]
            self.statusBar().showMessage("已取消收藏当前花字模板")
        else:
            favorites = [template_id, *favorites]
            self.statusBar().showMessage("已收藏当前花字模板")
        self._subtitle_favorite_template_ids = self._normalize_favorite_subtitle_template_ids(favorites)
        self._refresh_subtitle_recent_templates()
        self._refresh_subtitle_template_options(self._current_subtitle_template_id_value())
        self._update_subtitle_workspace_status()
        self._save_state()

    def _current_subtitle_template_id_value(self) -> str:
        template_id = str(self._current_subtitle_template_id or DEFAULT_SUBTITLE_TEMPLATE_ID)
        if template_id != DEFAULT_SUBTITLE_TEMPLATE_ID and template_id not in SUBTITLE_TEMPLATE_MAP:
            return DEFAULT_SUBTITLE_TEMPLATE_ID
        return template_id

    def _set_current_subtitle_template_id(self, template_id: str) -> str:
        normalized = str(template_id or DEFAULT_SUBTITLE_TEMPLATE_ID)
        if normalized != DEFAULT_SUBTITLE_TEMPLATE_ID and normalized not in SUBTITLE_TEMPLATE_MAP:
            normalized = DEFAULT_SUBTITLE_TEMPLATE_ID
        self._current_subtitle_template_id = normalized
        return normalized

    def _normalize_recent_subtitle_template_ids(self, template_ids: list[str] | None) -> list[str]:
        normalized: list[str] = []
        for template_id in template_ids or []:
            current_id = str(template_id or "").strip()
            if (
                current_id
                and current_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and current_id in SUBTITLE_TEMPLATE_MAP
                and current_id not in normalized
            ):
                normalized.append(current_id)
            if len(normalized) >= RECENT_SUBTITLE_TEMPLATE_LIMIT:
                break
        return normalized

    def _normalize_favorite_subtitle_template_ids(self, template_ids: list[str] | None) -> list[str]:
        normalized: list[str] = []
        for template_id in template_ids or []:
            current_id = str(template_id or "").strip()
            if (
                current_id
                and current_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and current_id in SUBTITLE_TEMPLATE_MAP
                and current_id not in normalized
            ):
                normalized.append(current_id)
        return normalized

    def _recommended_subtitle_template_ids(self) -> list[str]:
        ordered_templates = list(SUBTITLE_TEMPLATE_MAP.values())
        recommended: list[str] = []
        seen_categories: set[str] = set()
        for template in ordered_templates:
            category_id = str(template.get("category_id", "")).strip()
            template_id = str(template.get("id", "")).strip()
            if not template_id or category_id in seen_categories:
                continue
            recommended.append(template_id)
            seen_categories.add(category_id)
        for template in ordered_templates:
            template_id = str(template.get("id", "")).strip()
            strength_id = str(template.get("strength_id", "")).strip()
            if not template_id or template_id in recommended:
                continue
            if strength_id in {"strong", "title"}:
                recommended.append(template_id)
            if len(recommended) >= 10:
                break
        for template in ordered_templates:
            template_id = str(template.get("id", "")).strip()
            if template_id and template_id not in recommended:
                recommended.append(template_id)
            if len(recommended) >= 10:
                break
        return recommended

    def _current_subtitle_template_action_id(self) -> str:
        template_id = self._current_subtitle_template_id_value()
        if template_id != DEFAULT_SUBTITLE_TEMPLATE_ID and template_id in SUBTITLE_TEMPLATE_MAP:
            return template_id
        if self._last_subtitle_template_id in SUBTITLE_TEMPLATE_MAP:
            return self._last_subtitle_template_id
        return DEFAULT_SUBTITLE_TEMPLATE_ID

    def _sync_subtitle_scope_buttons(self) -> None:
        for scope_id, button in self._subtitle_scope_button_map.items():
            button.blockSignals(True)
            button.setChecked(scope_id == self._subtitle_template_scope)
            button.blockSignals(False)

    def _sync_subtitle_scene_buttons(self) -> None:
        selected_category = str(self.subtitle_template_category_input.currentData() or "all")
        for category_id, button in self._subtitle_scene_button_map.items():
            button.blockSignals(True)
            button.setChecked(category_id == selected_category)
            button.blockSignals(False)

    def _set_subtitle_template_scope(self, scope: str, *, preferred_template_id: str | None = None) -> None:
        normalized_scope = str(scope or "all").strip() or "all"
        if normalized_scope not in {"recommended", "recent", "favorites", "all"}:
            normalized_scope = "all"
        self._subtitle_template_scope = normalized_scope
        self._sync_subtitle_scope_buttons()
        self._refresh_subtitle_template_options(preferred_template_id or self._current_subtitle_template_id_value())
        scope_label = {
            "recommended": "推荐",
            "recent": "最近使用",
            "favorites": "收藏",
            "all": "全部",
        }.get(normalized_scope, "全部")
        self.statusBar().showMessage(f"已切换到{scope_label}模板入口")

    def _set_subtitle_category_quick_filter(self, category_id: str) -> None:
        self.subtitle_template_category_input.blockSignals(True)
        self._set_combo_by_data(self.subtitle_template_category_input, category_id)
        self.subtitle_template_category_input.blockSignals(False)
        self._sync_subtitle_scene_buttons()
        self._set_subtitle_template_scope("all")
        label = next((button.text() for key, button in self._subtitle_scene_button_map.items() if key == category_id), "场景")
        self.statusBar().showMessage(f"已切换到{label}场景模板")

    def _current_subtitle_scope_label(self) -> str:
        return {
            "recommended": "推荐",
            "recent": "最近使用",
            "favorites": "收藏",
            "all": "全部",
        }.get(self._subtitle_template_scope, "全部")

    def _update_subtitle_template_filter_summary(
        self,
        *,
        filtered_count: int,
        current_template_visible: bool,
        selected_category: str,
        selected_strength: str,
        search_text: str,
    ) -> None:
        if not hasattr(self, "subtitle_template_filter_summary_label"):
            return
        category_label = self.subtitle_template_category_input.currentText().strip() or "全部模板"
        strength_label = self.subtitle_template_strength_input.currentText().strip() or "全部强度"
        scope_label = self._current_subtitle_scope_label()
        parts = [f"模板入口：{scope_label}", f"当前显示 {filtered_count} 个模板", f"分类：{category_label}", f"强度：{strength_label}"]
        if search_text:
            parts.append(f"关键词：{self.subtitle_template_search_input.text().strip()}")
        if (
            self._current_subtitle_template_id_value() != DEFAULT_SUBTITLE_TEMPLATE_ID
            and not current_template_visible
        ):
            parts.append("当前模板不在本筛选结果中")
        self.subtitle_template_filter_summary_label.setText(" | ".join(parts))

    def _subtitle_template_tags(self, template: dict[str, object]) -> list[str]:
        tags = [str(template["strength_label"]), str(template["category_label"])]
        if bool(template["background_enabled"]):
            tags.append("背景条")
        if bool(template["shadow_enabled"]):
            tags.append("阴影")
        if bool(template["bold"]):
            tags.append("加粗")
        if float(template["letter_spacing"]) > 0:
            tags.append(f"字距 {float(template['letter_spacing']):g}")
        return tags

    def _remember_subtitle_template(self, template_id: str) -> None:
        if template_id == DEFAULT_SUBTITLE_TEMPLATE_ID or template_id not in SUBTITLE_TEMPLATE_MAP:
            return
        self._subtitle_recent_template_ids = self._normalize_recent_subtitle_template_ids(
            [template_id, *self._subtitle_recent_template_ids]
        )
        self._refresh_subtitle_recent_templates()

    def _refresh_subtitle_recent_templates(self) -> None:
        while self.subtitle_recent_templates_layout.count():
            item = self.subtitle_recent_templates_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        label = QLabel("最近使用")
        label.setStyleSheet("color: #666666;")
        self.subtitle_recent_templates_layout.addWidget(label)

        if not self._subtitle_recent_template_ids:
            empty_label = QLabel("还没有记录")
            empty_label.setStyleSheet("color: #9A9A9A;")
            self.subtitle_recent_templates_layout.addWidget(empty_label)
            self.subtitle_recent_templates_layout.addStretch(1)
            return

        for template_id in self._subtitle_recent_template_ids:
            template = SUBTITLE_TEMPLATE_MAP.get(template_id)
            if template is None:
                continue
            label = str(template["label"])
            if template_id in self._subtitle_favorite_template_ids:
                label = f"{label} · 收藏"
            button = QPushButton(label)
            button.setProperty("subtitleTemplateId", template_id)
            button.setToolTip(str(template.get("description", "")).strip() or str(template["category_label"]))
            button.clicked.connect(lambda _checked=False, value=template_id: self._activate_subtitle_template(value))
            self.subtitle_recent_templates_layout.addWidget(button)
        self.subtitle_recent_templates_layout.addStretch(1)

    def _activate_subtitle_template(self, template_id: str, *, sync_filters: bool = True) -> None:
        template = SUBTITLE_TEMPLATE_MAP.get(template_id)
        if template is None:
            return
        if sync_filters:
            self.subtitle_template_category_input.blockSignals(True)
            self._set_combo_by_data(self.subtitle_template_category_input, str(template["category_id"]))
            self.subtitle_template_category_input.blockSignals(False)
            self.subtitle_template_strength_input.blockSignals(True)
            self._set_combo_by_data(self.subtitle_template_strength_input, str(template["strength_id"]))
            self.subtitle_template_strength_input.blockSignals(False)
            self.subtitle_template_search_input.blockSignals(True)
            self.subtitle_template_search_input.clear()
            self.subtitle_template_search_input.blockSignals(False)
            self._set_subtitle_template_scope("all", preferred_template_id=template_id)
        else:
            self._sync_subtitle_scope_buttons()
            self._sync_subtitle_scene_buttons()
        self._refresh_subtitle_template_options(template_id)
        self._set_current_subtitle_template_id(template_id)
        self._sync_subtitle_template_list_selection()
        self._apply_subtitle_template(template_id)

    def _refresh_subtitle_template_options(self, preferred_template_id: str | None = None) -> None:
        selected_category = str(self.subtitle_template_category_input.currentData() or "all")
        selected_strength = str(self.subtitle_template_strength_input.currentData() or "all")
        search_text = self._normalize_template_search_text(self.subtitle_template_search_input.text())
        current_template_id = self._set_current_subtitle_template_id(
            preferred_template_id or self._current_subtitle_template_id_value()
        )
        recommended_ids = set(self._recommended_subtitle_template_ids())
        recent_ids = set(self._subtitle_recent_template_ids)
        favorite_ids = set(self._subtitle_favorite_template_ids)
        scope = self._subtitle_template_scope
        filtered_templates = [
            template
            for template in SUBTITLE_TEMPLATE_MAP.values()
            if (
                (
                    scope == "all"
                    or (scope == "recommended" and str(template["id"]) in recommended_ids)
                    or (scope == "recent" and str(template["id"]) in recent_ids)
                    or (scope == "favorites" and str(template["id"]) in favorite_ids)
                )
                and
                (selected_category == "all" or str(template["category_id"]) == selected_category)
                and (selected_strength == "all" or str(template["strength_id"]) == selected_strength)
                and (
                    not search_text
                    or search_text in self._normalize_template_search_text(str(template["label"]))
                    or search_text in self._normalize_template_search_text(str(template["description"]))
                    or search_text in self._normalize_template_search_text(str(template["category_label"]))
                    or search_text in self._normalize_template_search_text(str(template["strength_label"]))
                    or search_text in self._normalize_template_search_text(str(template["id"]))
                    or any(
                        search_text in self._normalize_template_search_text(tag)
                        for tag in self._subtitle_template_tags(template)
                    )
                )
            )
        ]
        self._subtitle_scope_empty_message = ""
        if not filtered_templates:
            scope_text = {
                "recommended": "推荐模板里还没有符合当前筛选条件的花字。",
                "recent": "最近使用里还没有符合当前筛选条件的花字。",
                "favorites": "收藏模板里还没有符合当前筛选条件的花字。",
                "all": "当前筛选条件下没有找到花字模板。",
            }.get(scope, "当前筛选条件下没有找到花字模板。")
            self._subtitle_scope_empty_message = f"{scope_text} 你可以切换入口或放宽筛选条件。"

        force_keep_current_visible = (
            scope == "all"
            and selected_category == "all"
            and selected_strength == "all"
            and not search_text
        )
        if (
            force_keep_current_visible
            and
            current_template_id != DEFAULT_SUBTITLE_TEMPLATE_ID
            and current_template_id in SUBTITLE_TEMPLATE_MAP
            and all(str(template["id"]) != current_template_id for template in filtered_templates)
        ):
            filtered_templates = [SUBTITLE_TEMPLATE_MAP[current_template_id], *filtered_templates]

        self.subtitle_template_list.blockSignals(True)
        self.subtitle_template_list.clear()
        self._subtitle_template_item_widgets = {}

        custom_item = QListWidgetItem()
        custom_item.setData(Qt.ItemDataRole.UserRole, DEFAULT_SUBTITLE_TEMPLATE_ID)
        custom_item.setSizeHint(QSize(280, 76))
        self.subtitle_template_list.addItem(custom_item)
        custom_widget = SubtitleTemplateListItemWidget(
            DEFAULT_SUBTITLE_TEMPLATE_ID,
            "自定义",
            "自由微调颜色、描边、背景条和阴影",
            None,
        )
        self.subtitle_template_list.setItemWidget(custom_item, custom_widget)
        self._subtitle_template_item_widgets[DEFAULT_SUBTITLE_TEMPLATE_ID] = custom_widget

        for template in filtered_templates:
            tags: list[str] = []
            if str(template["id"]) in favorite_ids:
                tags.append("已收藏")
            meta = " / ".join(self._subtitle_template_tags(template)[:4])
            if tags:
                meta = " / ".join([meta, *tags][:6]) if meta else " / ".join(tags[:5])
            list_item = QListWidgetItem()
            list_item.setData(Qt.ItemDataRole.UserRole, template["id"])
            list_item.setSizeHint(QSize(280, 76))
            self.subtitle_template_list.addItem(list_item)
            item_widget = SubtitleTemplateListItemWidget(
                str(template["id"]),
                str(template["label"]),
                meta,
                template,
            )
            self.subtitle_template_list.setItemWidget(list_item, item_widget)
            self._subtitle_template_item_widgets[str(template["id"])] = item_widget

        self._sync_subtitle_template_list_selection()
        self.subtitle_template_list.blockSignals(False)
        self._sync_subtitle_scope_buttons()
        self._sync_subtitle_scene_buttons()
        current_template_visible = any(
            str(template["id"]) == current_template_id for template in filtered_templates
        )
        self._subtitle_current_template_visible_in_filter = current_template_visible
        self._update_subtitle_template_filter_summary(
            filtered_count=len(filtered_templates),
            current_template_visible=current_template_visible,
            selected_category=selected_category,
            selected_strength=selected_strength,
            search_text=search_text,
        )
        self._update_subtitle_template_description()
        self._sync_reapply_subtitle_template_button()

    def _update_subtitle_template_description(self) -> None:
        if self._subtitle_scope_empty_message and not self._subtitle_current_template_visible_in_filter:
            self.subtitle_template_description_label.setText(self._subtitle_scope_empty_message)
            self.subtitle_template_summary_label.setText("样式摘要：当前筛选结果为空，请切换入口、分类或强度。")
            return
        template_id = self._current_subtitle_template_id_value()
        if template_id == DEFAULT_SUBTITLE_TEMPLATE_ID:
            state_label = self._current_subtitle_style_state()
            if self._last_subtitle_template_id != DEFAULT_SUBTITLE_TEMPLATE_ID:
                last_template = SUBTITLE_TEMPLATE_MAP.get(self._last_subtitle_template_id)
                if last_template is not None:
                    self.subtitle_template_description_label.setText(
                        f"当前基于 {last_template['label']} 做调整。你可以继续微调，也可以点“恢复模板原样”快速回到模板效果。"
                    )
                    self.subtitle_template_summary_label.setText(f"样式摘要：状态 {state_label} / 最近模板 {last_template['label']}")
                else:
                    self.subtitle_template_description_label.setText("当前是自定义样式，可以自由微调颜色、描边、背景条和阴影。")
                    self.subtitle_template_summary_label.setText("样式摘要：当前为自定义。")
            else:
                self.subtitle_template_description_label.setText("当前是自定义样式，可以自由微调颜色、描边、背景条和阴影。")
                self.subtitle_template_summary_label.setText("样式摘要：当前为自定义。")
            return
        template = SUBTITLE_TEMPLATE_MAP.get(template_id)
        if template is None:
            self.subtitle_template_description_label.setText("当前模板信息不可用。")
            self.subtitle_template_summary_label.setText("样式摘要：当前模板信息不可用。")
            return
        description = str(template.get("description", "")).strip() or "已套用花字模板，右侧预览和导出会保持一致。"
        if str(template["id"]) in self._subtitle_favorite_template_ids:
            description = f"已收藏 · {description}"
        self.subtitle_template_description_label.setText(
            f"{template['label']} · {template['category_label']} · {description}"
        )
        summary_parts = [
            self._current_subtitle_style_state(),
            str(template["strength_label"]),
            f"字号 {template['font_size']}",
            "加粗" if bool(template["bold"]) else "常规",
            f"描边 {template['outline_width']}",
        ]
        if float(template["letter_spacing"]) > 0:
            summary_parts.append(f"字距 {float(template['letter_spacing']):g}")
        if bool(template["background_enabled"]):
            summary_parts.append("背景条")
        if bool(template["shadow_enabled"]):
            summary_parts.append("阴影")
        self.subtitle_template_summary_label.setText(f"样式摘要：{' / '.join(summary_parts)}")

    def _sync_subtitle_template_list_selection(self) -> None:
        current_template_id = self._current_subtitle_template_id_value()
        target_row = 0 if current_template_id == DEFAULT_SUBTITLE_TEMPLATE_ID else -1
        for row in range(self.subtitle_template_list.count()):
            item = self.subtitle_template_list.item(row)
            if str(item.data(Qt.ItemDataRole.UserRole)) == current_template_id:
                target_row = row
                break
        if target_row >= 0:
            self.subtitle_template_list.setCurrentRow(target_row)
        else:
            self.subtitle_template_list.clearSelection()
            self.subtitle_template_list.setCurrentItem(None)
        self._update_subtitle_template_list_visuals()

    def _update_subtitle_template_list_visuals(self) -> None:
        current_item = self.subtitle_template_list.currentItem()
        current_template_id = (
            str(current_item.data(Qt.ItemDataRole.UserRole))
            if current_item is not None
            else DEFAULT_SUBTITLE_TEMPLATE_ID
        )
        for template_id, widget in self._subtitle_template_item_widgets.items():
            widget.set_selected(template_id == current_template_id)

    def _handle_subtitle_template_category_changed(self) -> None:
        self._sync_subtitle_scene_buttons()
        self._refresh_subtitle_template_options(self._current_subtitle_template_id_value())
        self.statusBar().showMessage(f"已切换模板分类：{self.subtitle_template_category_input.currentText().strip()}")

    def _handle_subtitle_template_strength_changed(self) -> None:
        self._refresh_subtitle_template_options(self._current_subtitle_template_id_value())
        self.statusBar().showMessage(f"已切换效果强度：{self.subtitle_template_strength_input.currentText().strip()}")

    def _handle_subtitle_template_search_changed(self) -> None:
        self._refresh_subtitle_template_options(self._current_subtitle_template_id_value())
        keyword = self.subtitle_template_search_input.text().strip()
        self.statusBar().showMessage(f"正在筛选花字模板：{keyword}" if keyword else "已清空花字模板搜索")

    def _handle_subtitle_template_list_changed(self, current: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
        self._update_subtitle_template_list_visuals()
        if current is None:
            return
        template_id = str(current.data(Qt.ItemDataRole.UserRole) or DEFAULT_SUBTITLE_TEMPLATE_ID)
        if self._current_subtitle_template_id_value() == template_id:
            return
        self._set_current_subtitle_template_id(template_id)
        self._handle_subtitle_template_changed()
        self._save_state()

    def _handle_subtitle_template_changed(self) -> None:
        if self._restoring_state or self._applying_subtitle_template:
            return
        template_id = self._current_subtitle_template_id_value()
        self._sync_subtitle_template_list_selection()
        self._update_subtitle_template_description()
        if template_id == DEFAULT_SUBTITLE_TEMPLATE_ID:
            self._sync_reapply_subtitle_template_button()
            self._refresh_subtitle_preview()
            return
        self._last_subtitle_template_id = template_id
        self._apply_subtitle_template(template_id)
        self._sync_reapply_subtitle_template_button()

    def _apply_subtitle_template(self, template_id: str) -> None:
        template = SUBTITLE_TEMPLATE_MAP.get(template_id)
        if template is None:
            return
        self._last_subtitle_template_id = template_id
        self._remember_subtitle_template(template_id)
        self._applying_subtitle_template = True
        try:
            self.subtitle_font_size_input.setValue(int(template["font_size"]))
            self._set_combo_by_data(self.subtitle_bold_input, "on" if bool(template["bold"]) else "off")
            self.subtitle_letter_spacing_input.setValue(float(template["letter_spacing"]))
            self._set_combo_by_data(self.subtitle_text_color_input, str(template["text_color"]))
            self._set_combo_by_data(self.subtitle_outline_color_input, str(template["outline_color"]))
            self.subtitle_outline_width_input.setValue(int(template["outline_width"]))
            self._set_combo_by_data(
                self.subtitle_background_mode_input,
                "on" if bool(template["background_enabled"]) else "off",
            )
            self._set_combo_by_data(self.subtitle_background_color_input, str(template["background_color"]))
            self.subtitle_background_opacity_input.setValue(int(template["background_opacity"]))
            self._set_combo_by_data(
                self.subtitle_shadow_mode_input,
                "on" if bool(template["shadow_enabled"]) else "off",
            )
            self._set_combo_by_data(self.subtitle_shadow_color_input, str(template["shadow_color"]))
            self.subtitle_shadow_opacity_input.setValue(int(template["shadow_opacity"]))
            self.subtitle_shadow_offset_input.setValue(int(template["shadow_offset"]))
        finally:
            self._applying_subtitle_template = False
        self._refresh_subtitle_preview()
        self._update_subtitle_template_description()
        self._sync_reapply_subtitle_template_button()
        self._save_state()

    def _handle_subtitle_style_input_changed(self) -> None:
        if self._restoring_state or self._applying_subtitle_template:
            return
        current_template = self._current_subtitle_template_id_value()
        if current_template == DEFAULT_SUBTITLE_TEMPLATE_ID:
            return
        self._last_subtitle_template_id = current_template
        self._set_current_subtitle_template_id(DEFAULT_SUBTITLE_TEMPLATE_ID)
        self._sync_subtitle_template_list_selection()
        self._update_subtitle_template_description()
        self._sync_reapply_subtitle_template_button()
        self._save_state()

    def _reapply_last_subtitle_template(self) -> None:
        template_id = self._last_subtitle_template_id
        template = SUBTITLE_TEMPLATE_MAP.get(template_id)
        if template is None:
            return
        self._activate_subtitle_template(template_id)

    def _sync_reapply_subtitle_template_button(self) -> None:
        self._update_subtitle_workspace_status()

    def _refresh_subtitle_preview(self) -> None:
        subtitle_enabled = self.subtitle_mode_input.currentData() == "script"
        background_enabled = subtitle_enabled and self.subtitle_background_mode_input.currentData() == "on"
        shadow_enabled = subtitle_enabled and self.subtitle_shadow_mode_input.currentData() == "on"
        subtitle_position = str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION)
        sample_text = self._current_preview_subtitle_text()
        if sample_text:
            self.subtitle_preview_widget.sample_text = sample_text
        self.subtitle_preview_widget.set_preview(
            enabled_mode=subtitle_enabled,
            position=subtitle_position,
            custom_x=self.subtitle_custom_x_input.value(),
            custom_y=self.subtitle_custom_y_input.value(),
            safe_margin_percent=self.subtitle_safe_margin_input.value(),
            region_lock=str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK),
            show_subtitle_safe_zone=self.subtitle_show_safe_zone_button.isChecked(),
            allow_subtitle_drag=subtitle_enabled and subtitle_position == "custom" and not self._is_background_task_running(),
            font_size=self.subtitle_font_size_input.value(),
            bold=self.subtitle_bold_input.currentData() == "on",
            letter_spacing=self.subtitle_letter_spacing_input.value(),
            text_color=str(self.subtitle_text_color_input.currentData() or DEFAULT_SUBTITLE_TEXT_COLOR),
            outline_color=str(self.subtitle_outline_color_input.currentData() or DEFAULT_SUBTITLE_OUTLINE_COLOR),
            outline_width=self.subtitle_outline_width_input.value(),
            background_enabled=background_enabled,
            background_color=str(self.subtitle_background_color_input.currentData() or DEFAULT_SUBTITLE_BACKGROUND_COLOR),
            background_opacity=self.subtitle_background_opacity_input.value(),
            shadow_enabled=shadow_enabled,
            shadow_color=str(self.subtitle_shadow_color_input.currentData() or DEFAULT_SUBTITLE_SHADOW_COLOR),
            shadow_opacity=self.subtitle_shadow_opacity_input.value(),
            shadow_offset=self.subtitle_shadow_offset_input.value(),
        )
        self.subtitle_preview_widget.set_preview_timestamp(self.preview_timestamp_input.value())
        self.subtitle_preview_widget.set_stickers(self.sticker_items, self._selected_sticker_index())
        self._refresh_subtitle_template_preview()

    def _refresh_subtitle_template_preview(self) -> None:
        template_id = self._current_subtitle_template_id_value()
        template = SUBTITLE_TEMPLATE_MAP.get(template_id)
        preview_title = str(template["label"]) if template is not None else "花字模板"
        preview_text = format_subtitle_text(f"{preview_title} 现在下单更划算", font_size=self.subtitle_font_size_input.value())
        if not preview_text.strip():
            preview_text = "爆款推荐\n现在下单更划算"
        self.subtitle_template_preview_widget.sample_text = preview_text
        self.subtitle_template_preview_widget.set_preview(
            enabled_mode=True,
            position=str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION),
            custom_x=self.subtitle_custom_x_input.value(),
            custom_y=self.subtitle_custom_y_input.value(),
            safe_margin_percent=self.subtitle_safe_margin_input.value(),
            region_lock=str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK),
            show_subtitle_safe_zone=self.subtitle_show_safe_zone_button.isChecked(),
            font_size=self.subtitle_font_size_input.value(),
            bold=self.subtitle_bold_input.currentData() == "on",
            letter_spacing=self.subtitle_letter_spacing_input.value(),
            text_color=str(self.subtitle_text_color_input.currentData() or DEFAULT_SUBTITLE_TEXT_COLOR),
            outline_color=str(self.subtitle_outline_color_input.currentData() or DEFAULT_SUBTITLE_OUTLINE_COLOR),
            outline_width=self.subtitle_outline_width_input.value(),
            background_enabled=self.subtitle_background_mode_input.currentData() == "on",
            background_color=str(self.subtitle_background_color_input.currentData() or DEFAULT_SUBTITLE_BACKGROUND_COLOR),
            background_opacity=self.subtitle_background_opacity_input.value(),
            shadow_enabled=self.subtitle_shadow_mode_input.currentData() == "on",
            shadow_color=str(self.subtitle_shadow_color_input.currentData() or DEFAULT_SUBTITLE_SHADOW_COLOR),
            shadow_opacity=self.subtitle_shadow_opacity_input.value(),
            shadow_offset=self.subtitle_shadow_offset_input.value(),
        )
        self.subtitle_template_preview_widget.set_preview_timestamp(0.0)
        self.subtitle_template_preview_widget.set_stickers([], None)

    def _current_preview_subtitle_text(self) -> str:
        cues = self._collect_subtitle_cues_from_table()
        if cues:
            return cues[0][2]
        script_text = self.subtitle_script_input.toPlainText().strip()
        if script_text:
            first_line = next((line.strip() for line in script_text.splitlines() if line.strip()), "")
            blocks = split_subtitle_blocks(first_line[:72], font_size=self.subtitle_font_size_input.value())
            return blocks[0] if blocks else format_subtitle_text(
                first_line[:48],
                font_size=self.subtitle_font_size_input.value(),
            )
        return "文案字幕草稿预览"

    def generate_subtitle_draft(self) -> None:
        if self._is_background_task_running():
            self._show_error("任务进行中", "当前还有任务正在执行，请等待完成后再继续。")
            return
        self._flush_state_save()
        subtitle_mode = str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE)
        if subtitle_mode == "off":
            self._show_error("未启用字幕", "请先把字幕模式切换成粘贴文案自动对齐。")
            return

        audio_text = self.audio_input.text().strip()
        if not audio_text:
            self._show_error("缺少音频", "请先选择带语音的音频文件。")
            return
        audio_path = Path(audio_text).resolve()
        if not audio_path.exists():
            self._show_error("音频不存在", "请重新选择音频文件。")
            return

        self._set_subtitle_busy(True)
        self.result_output.setPlainText("正在根据文案生成字幕草稿，请稍候...\n")
        self.statusBar().showMessage("正在根据文案生成字幕草稿")

        thread = QThread(self)
        worker = SubtitleDraftWorker(
            audio_path=audio_path,
            script_text=self.subtitle_script_input.toPlainText().strip(),
            font_size=self.subtitle_font_size_input.value(),
        )
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.succeeded.connect(self._handle_subtitle_draft_success)
        worker.failed.connect(self._handle_subtitle_draft_failure)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(self._handle_subtitle_thread_finished)
        thread.finished.connect(thread.deleteLater)

        self._subtitle_thread = thread
        self._subtitle_worker = worker
        thread.start()

    def reflow_subtitle_draft(self) -> None:
        if self._is_background_task_running():
            self._show_error("任务进行中", "当前还有任务正在执行，请等待完成后再继续。")
            return
        subtitle_mode = str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE)
        if subtitle_mode == "off":
            self._show_error("未启用字幕", "请先把字幕模式切换成粘贴文案自动对齐。")
            return

        source_script = self.subtitle_script_input.toPlainText().strip()
        if not source_script:
            source_script = "\n".join(
                text for _start, _end, text in self._collect_subtitle_cues_from_table() if str(text).strip()
            ).strip()
        if not source_script:
            self._show_error("缺少文案", "请先输入文案，或先生成一版字幕草稿。")
            return

        audio_duration = 0.0
        audio_text = self.audio_input.text().strip()
        if audio_text:
            audio_path = Path(audio_text).resolve()
            if audio_path.exists():
                audio_duration = probe_duration(audio_path)
        if audio_duration <= 0:
            existing_cues = self._collect_subtitle_cues_from_table()
            if existing_cues:
                audio_duration = max(float(end) for _start, end, _text in existing_cues)
        if audio_duration <= 0:
            self._show_error("缺少时长依据", "请先选择带语音的音频，或先生成一版字幕草稿。")
            return

        cues = build_script_cues(
            source_script,
            audio_duration,
            font_size=self.subtitle_font_size_input.value(),
        )
        self._fill_subtitle_table(cues)
        self._set_subtitle_editor_visible(True)
        self.result_output.setPlainText(f"已重新排版 {len(cues)} 条字幕草稿。")
        self.statusBar().showMessage("字幕草稿已重新排版")
        self._save_state()

    def clear_subtitle_draft(self) -> None:
        self.subtitle_table.blockSignals(True)
        self.subtitle_table.setRowCount(0)
        self.subtitle_table.blockSignals(False)
        self._refresh_subtitle_preview()
        self._save_state()

    def paste_script_from_clipboard(self) -> None:
        text = QApplication.clipboard().text().strip()
        if not text:
            self._show_error("剪贴板为空", "请先复制文案内容，再点击粘贴剪贴板文案。")
            return
        self.subtitle_script_input.setPlainText(text)
        self.statusBar().showMessage("已从剪贴板粘贴文案")

    def clear_script_text(self) -> None:
        self.subtitle_script_input.clear()

    def _fill_subtitle_table(self, cues) -> None:
        self.subtitle_table.blockSignals(True)
        self.subtitle_table.setRowCount(len(cues))
        for row, cue in enumerate(cues):
            self.subtitle_table.setItem(row, 0, QTableWidgetItem(f"{cue.start:.3f}"))
            self.subtitle_table.setItem(row, 1, QTableWidgetItem(f"{cue.end:.3f}"))
            self.subtitle_table.setItem(row, 2, QTableWidgetItem(cue.text))
        self.subtitle_table.blockSignals(False)
        self._refresh_subtitle_preview()

    def _handle_subtitle_table_item_changed(self, *_args) -> None:
        self._refresh_subtitle_preview()
        self._save_state()

    def _collect_subtitle_cues_from_table(self) -> list[tuple[float, float, str]]:
        cues: list[tuple[float, float, str]] = []
        for row in range(self.subtitle_table.rowCount()):
            start_item = self.subtitle_table.item(row, 0)
            end_item = self.subtitle_table.item(row, 1)
            text_item = self.subtitle_table.item(row, 2)
            if start_item is None or end_item is None or text_item is None:
                continue
            text = text_item.text().strip()
            if not text:
                continue
            try:
                start = float(start_item.text().strip())
                end = float(end_item.text().strip())
            except ValueError:
                continue
            cues.append((start, max(end, start + 0.2), text))
        return cues

    def _refresh_preview_background(self) -> None:
        preview_media = self._resolve_preview_media()
        if preview_media is None:
            self.subtitle_preview_widget.set_background_image(None)
            self.subtitle_preview_widget.reset_media_geometry()
            self.preview_source_label.setText("预览来源：未选择素材")
            self.preview_ratio_label.setText("比例：-")
            self.preview_resolution_label.setText("分辨率：-")
            for label in [self.preview_source_label, self.preview_ratio_label, self.preview_resolution_label]:
                label.setToolTip("")
            return

        preview_image: Path | None = None
        media_info: VisualMediaInfo | None = None
        preview_warning_messages: list[str] = []
        try:
            preview_image = prepare_preview_image(
                preview_media,
                self.workspace.temp_dir / "ui_subtitle_preview.jpg",
                timestamp=self.preview_timestamp_input.value(),
            )
        except Exception as exc:
            preview_image = None
            preview_warning_messages.append(f"取帧失败：{exc}")
        try:
            media_info = probe_visual_info(preview_media)
        except Exception as exc:
            media_info = None
            preview_warning_messages.append(f"尺寸识别失败：{exc}")

        self.subtitle_preview_widget.set_background_image(preview_image)
        if media_info is not None:
            self.subtitle_preview_widget.set_media_geometry(media_info.display_width, media_info.display_height)
            self.preview_ratio_label.setText(f"比例：{media_info.aspect_label}")
            self.preview_resolution_label.setText(f"分辨率：{media_info.resolution_label}")
        else:
            self.subtitle_preview_widget.reset_media_geometry()
            self.preview_ratio_label.setText("比例：未知")
            self.preview_resolution_label.setText("分辨率：未知")
        if preview_image is not None:
            self.preview_source_label.setText(f"预览来源：{preview_media.name}")
        else:
            self.preview_source_label.setText(f"预览来源：{preview_media.name}（取帧失败）")
        diagnostic_text = "；".join(preview_warning_messages)
        for label in [self.preview_source_label, self.preview_ratio_label, self.preview_resolution_label]:
            label.setToolTip(diagnostic_text)
        if diagnostic_text:
            self.statusBar().showMessage(f"预览提示：{diagnostic_text}", 6000)

    def _resolve_preview_media(self) -> Path | None:
        folder_map = {folder.name: folder for folder in self.storyboard_folders}
        preview_target = str(self.preview_selector_input.currentData() or "auto")
        selected_names = self._current_selected_names()

        if preview_target.startswith("slot:"):
            try:
                index = int(preview_target.split(":", 1)[1])
            except ValueError:
                index = -1
            if 0 <= index < len(selected_names):
                folder = folder_map.get(selected_names[index])
                if folder is not None:
                    files = discover_visual_files(folder.path, index_db_path=self.workspace.media_index_path)
                    if files:
                        return files[0]

        if preview_target.startswith("folder:"):
            folder_name = preview_target.split(":", 1)[1]
            folder = folder_map.get(folder_name)
            if folder is not None:
                files = discover_visual_files(folder.path, index_db_path=self.workspace.media_index_path)
                if files:
                    return files[0]

        for folder_name in self._current_selected_names():
            folder = folder_map.get(folder_name)
            if folder is None:
                continue
            files = discover_visual_files(folder.path, index_db_path=self.workspace.media_index_path)
            if files:
                return files[0]

        for folder in self.storyboard_folders:
            files = discover_visual_files(folder.path, index_db_path=self.workspace.media_index_path)
            if files:
                return files[0]
        return None

    def _current_selected_names(self) -> list[str]:
        names: list[str] = []
        for combo in self.storyboard_selectors:
            value = str(combo.currentData() or "").strip()
            if value:
                names.append(value)
        return names

    def _build_request(self, *, preview_only: bool) -> MixRequest:
        if not self.storyboard_folders:
            raise ValueError("请先添加至少一个分镜文件夹。")

        selected_folders: list[StoryboardFolder] = []
        folder_map = {folder.name: folder for folder in self.storyboard_folders}
        for index, combo in enumerate(self.storyboard_selectors, start=1):
            folder_name = str(combo.currentData() or "").strip()
            if not folder_name:
                raise ValueError(f"请先为分镜 {index} 选择文件夹。")
            folder = folder_map.get(folder_name)
            if folder is None:
                raise ValueError(f"分镜 {index} 选择的文件夹不存在，请重新选择。")
            selected_folders.append(folder)

        audio_path: Path | None = None
        audio_text = self.audio_input.text().strip()
        if audio_text:
            audio_candidate = Path(audio_text).resolve()
            if not audio_candidate.exists():
                raise ValueError("选中的音频文件不存在。")
            if not is_audio_path(audio_candidate):
                raise ValueError("请选择常见音频格式文件。")
            audio_path = audio_candidate

        stickers: list[StickerItem] = []
        for sticker in self.sticker_items:
            sticker_candidate = Path(sticker.path).resolve()
            if not sticker_candidate.exists():
                raise ValueError(f"贴纸文件不存在：{sticker_candidate}")
            stickers.append(
                StickerItem(
                    path=str(sticker_candidate),
                    x=sticker.x,
                    y=sticker.y,
                    scale=sticker.scale,
                    opacity=sticker.opacity,
                    start_time=sticker.start_time,
                    end_time=sticker.end_time,
                    animation=sticker.animation,
                    name=sticker.name,
                )
            )

        subtitle_mode = str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE)
        if subtitle_mode == "script" and audio_path is None:
            raise ValueError("开启字幕时，请先选择带语音的音频文件。")

        output_text = self.output_dir_input.text().strip()
        output_dir = Path(output_text).resolve() if output_text else self.workspace.exports_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        mix_count = 1 if preview_only else self.mix_count_input.value()
        return MixRequest(
            task_name="单条预览" if preview_only else "批量混剪",
            storyboard_folders=selected_folders,
            audio_path=audio_path,
            mix_count=mix_count,
            output_dir=output_dir,
            duration_mode=str(self.duration_mode_input.currentData() or DEFAULT_DURATION_MODE),
            segment_duration=self.segment_duration_input.value(),
            segment_duration_min=self.segment_duration_min_input.value(),
            segment_duration_max=self.segment_duration_max_input.value(),
            transition_effect=str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT),
            transition_duration=self.transition_duration_input.value(),
            subtitle_mode=subtitle_mode,
            subtitle_position=str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION),
            subtitle_custom_x=self.subtitle_custom_x_input.value(),
            subtitle_custom_y=self.subtitle_custom_y_input.value(),
            subtitle_safe_margin=self.subtitle_safe_margin_input.value(),
            subtitle_region_lock=str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK),
            subtitle_font_size=self.subtitle_font_size_input.value(),
            subtitle_template_id=self._current_subtitle_template_id_value(),
            subtitle_bold=self.subtitle_bold_input.currentData() == "on",
            subtitle_letter_spacing=self.subtitle_letter_spacing_input.value(),
            subtitle_text_color=str(self.subtitle_text_color_input.currentData() or DEFAULT_SUBTITLE_TEXT_COLOR),
            subtitle_outline_color=str(self.subtitle_outline_color_input.currentData() or DEFAULT_SUBTITLE_OUTLINE_COLOR),
            subtitle_outline_width=self.subtitle_outline_width_input.value(),
            subtitle_background_enabled=self.subtitle_background_mode_input.currentData() == "on",
            subtitle_background_color=str(self.subtitle_background_color_input.currentData() or DEFAULT_SUBTITLE_BACKGROUND_COLOR),
            subtitle_background_opacity=self.subtitle_background_opacity_input.value(),
            subtitle_shadow_enabled=self.subtitle_shadow_mode_input.currentData() == "on",
            subtitle_shadow_color=str(self.subtitle_shadow_color_input.currentData() or DEFAULT_SUBTITLE_SHADOW_COLOR),
            subtitle_shadow_opacity=self.subtitle_shadow_opacity_input.value(),
            subtitle_shadow_offset=self.subtitle_shadow_offset_input.value(),
            subtitle_script_text=self.subtitle_script_input.toPlainText().strip(),
            subtitle_cues=self._collect_subtitle_cues_from_table(),
            stickers=stickers,
            preview_timestamp=self.preview_timestamp_input.value(),
        )

    def _load_state(self) -> None:
        state = load_app_state(self.workspace)
        self._restoring_state = True
        try:
            self.storyboard_count_input.setValue(max(1, state.storyboard_count))
            self._refresh_storyboard_selectors(state.selected_folder_names)
            self.audio_input.setText(state.audio_path)
            self.mix_count_input.setValue(max(1, state.mix_count))
            self._set_combo_by_data(self.duration_mode_input, state.duration_mode)
            self.segment_duration_input.setValue(state.segment_duration)
            self.segment_duration_min_input.setValue(state.segment_duration_min)
            self.segment_duration_max_input.setValue(state.segment_duration_max)
            self._set_combo_by_data(self.transition_effect_input, state.transition_effect)
            self.transition_duration_input.setValue(state.transition_duration)
            self.sticker_items = [
                StickerItem(
                    path=item.path,
                    x=item.x,
                    y=item.y,
                    scale=item.scale,
                    opacity=item.opacity,
                    start_time=item.start_time,
                    end_time=item.end_time,
                    animation=item.animation,
                    name=item.name,
                )
                for item in state.stickers
            ]
            self._refresh_sticker_table()
            self._set_combo_by_data(self.subtitle_mode_input, state.subtitle_mode)
            self._set_combo_by_data(self.subtitle_position_input, state.subtitle_position)
            self.subtitle_custom_x_input.setValue(state.subtitle_custom_x)
            self.subtitle_custom_y_input.setValue(state.subtitle_custom_y)
            self.subtitle_safe_margin_input.setValue(state.subtitle_safe_margin)
            self._set_combo_by_data(self.subtitle_region_lock_input, state.subtitle_region_lock)
            self.subtitle_show_safe_zone_button.setChecked(getattr(state, "subtitle_show_safe_zone", DEFAULT_SUBTITLE_SHOW_SAFE_ZONE))
            self.subtitle_font_size_input.setValue(state.subtitle_font_size)
            template_category = state.subtitle_template_category or "all"
            if (
                template_category == "all"
                and state.subtitle_template_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and state.subtitle_template_id in SUBTITLE_TEMPLATE_MAP
            ):
                template_category = str(SUBTITLE_TEMPLATE_MAP[state.subtitle_template_id]["category_id"])
            self._last_subtitle_template_id = (
                state.subtitle_last_template_id
                if state.subtitle_last_template_id in SUBTITLE_TEMPLATE_MAP
                else (
                    state.subtitle_template_id
                    if state.subtitle_template_id in SUBTITLE_TEMPLATE_MAP
                    else DEFAULT_SUBTITLE_TEMPLATE_ID
                )
            )
            self._subtitle_recent_template_ids = self._normalize_recent_subtitle_template_ids(
                state.subtitle_recent_template_ids
            )
            self._subtitle_favorite_template_ids = self._normalize_favorite_subtitle_template_ids(
                getattr(state, "subtitle_favorite_template_ids", [])
            )
            if (
                not self._subtitle_recent_template_ids
                and self._last_subtitle_template_id != DEFAULT_SUBTITLE_TEMPLATE_ID
                and self._last_subtitle_template_id in SUBTITLE_TEMPLATE_MAP
            ):
                self._subtitle_recent_template_ids = [self._last_subtitle_template_id]
            self._subtitle_template_scope = "recommended"
            self._set_combo_by_data(self.subtitle_template_category_input, template_category)
            self._set_combo_by_data(self.subtitle_template_strength_input, state.subtitle_template_strength or "all")
            self.subtitle_template_search_input.clear()
            self._refresh_subtitle_recent_templates()
            self._refresh_subtitle_template_options(state.subtitle_template_id)
            self._set_current_subtitle_template_id(state.subtitle_template_id)
            self._set_combo_by_data(self.subtitle_bold_input, "on" if state.subtitle_bold else "off")
            self.subtitle_letter_spacing_input.setValue(state.subtitle_letter_spacing)
            self._set_combo_by_data(self.subtitle_text_color_input, state.subtitle_text_color)
            self._set_combo_by_data(self.subtitle_outline_color_input, state.subtitle_outline_color)
            self.subtitle_outline_width_input.setValue(state.subtitle_outline_width)
            self._set_combo_by_data(self.subtitle_background_mode_input, "on" if state.subtitle_background_enabled else "off")
            self._set_combo_by_data(self.subtitle_background_color_input, state.subtitle_background_color)
            self.subtitle_background_opacity_input.setValue(state.subtitle_background_opacity)
            self._set_combo_by_data(self.subtitle_shadow_mode_input, "on" if state.subtitle_shadow_enabled else "off")
            self._set_combo_by_data(self.subtitle_shadow_color_input, state.subtitle_shadow_color)
            self.subtitle_shadow_opacity_input.setValue(state.subtitle_shadow_opacity)
            self.subtitle_shadow_offset_input.setValue(state.subtitle_shadow_offset)
            self._set_combo_by_data(self.preview_selector_input, state.preview_target)
            self.preview_timestamp_input.setValue(state.preview_timestamp)
            self.subtitle_script_input.setPlainText(state.subtitle_script_text)
            self._fill_subtitle_table(
                [SubtitleCue(start=start, end=end, text=text) for start, end, text in state.subtitle_cues]
            )
            self.output_dir_input.setText(state.output_dir or str(self.workspace.exports_dir))
        finally:
            self._restoring_state = False

        self._sync_duration_mode()
        self._sync_subtitle_mode()
        self._refresh_subtitle_preview()
        self._update_section_summaries()
        self._save_state()

    def _save_state(self) -> None:
        if self._restoring_state:
            return

        self._update_section_summaries()
        self._pending_state_save = True
        self._state_save_timer.start()

    def _build_app_state(self) -> AppState:
        output_dir_text = self.output_dir_input.text().strip()
        default_output_dir = str(self.workspace.exports_dir)
        output_dir_value = ""
        if output_dir_text:
            try:
                output_dir_value = "" if Path(output_dir_text).resolve() == self.workspace.exports_dir else output_dir_text
            except OSError:
                output_dir_value = "" if output_dir_text == default_output_dir else output_dir_text
        return AppState(
            storyboard_count=self.storyboard_count_input.value(),
            selected_folder_names=self._current_selected_names(),
            preview_target=str(self.preview_selector_input.currentData() or "auto"),
            audio_path=self.audio_input.text().strip(),
            mix_count=self.mix_count_input.value(),
            duration_mode=str(self.duration_mode_input.currentData() or DEFAULT_DURATION_MODE),
            segment_duration=self.segment_duration_input.value(),
            segment_duration_min=self.segment_duration_min_input.value(),
            segment_duration_max=self.segment_duration_max_input.value(),
            transition_effect=str(self.transition_effect_input.currentData() or DEFAULT_TRANSITION_EFFECT),
            transition_duration=self.transition_duration_input.value(),
            subtitle_mode=str(self.subtitle_mode_input.currentData() or DEFAULT_SUBTITLE_MODE),
            subtitle_position=str(self.subtitle_position_input.currentData() or DEFAULT_SUBTITLE_POSITION),
            subtitle_custom_x=self.subtitle_custom_x_input.value(),
            subtitle_custom_y=self.subtitle_custom_y_input.value(),
            subtitle_safe_margin=self.subtitle_safe_margin_input.value(),
            subtitle_region_lock=str(self.subtitle_region_lock_input.currentData() or DEFAULT_SUBTITLE_REGION_LOCK),
            subtitle_show_safe_zone=self.subtitle_show_safe_zone_button.isChecked(),
            subtitle_font_size=self.subtitle_font_size_input.value(),
            subtitle_template_category=str(self.subtitle_template_category_input.currentData() or "all"),
            subtitle_template_strength=str(self.subtitle_template_strength_input.currentData() or "all"),
            subtitle_template_id=self._current_subtitle_template_id_value(),
            subtitle_last_template_id=self._last_subtitle_template_id,
            subtitle_recent_template_ids=self._normalize_recent_subtitle_template_ids(
                self._subtitle_recent_template_ids
            ),
            subtitle_favorite_template_ids=self._normalize_favorite_subtitle_template_ids(
                self._subtitle_favorite_template_ids
            ),
            subtitle_bold=self.subtitle_bold_input.currentData() == "on",
            subtitle_letter_spacing=self.subtitle_letter_spacing_input.value(),
            subtitle_text_color=str(self.subtitle_text_color_input.currentData() or DEFAULT_SUBTITLE_TEXT_COLOR),
            subtitle_outline_color=str(self.subtitle_outline_color_input.currentData() or DEFAULT_SUBTITLE_OUTLINE_COLOR),
            subtitle_outline_width=self.subtitle_outline_width_input.value(),
            subtitle_background_enabled=self.subtitle_background_mode_input.currentData() == "on",
            subtitle_background_color=str(self.subtitle_background_color_input.currentData() or DEFAULT_SUBTITLE_BACKGROUND_COLOR),
            subtitle_background_opacity=self.subtitle_background_opacity_input.value(),
            subtitle_shadow_enabled=self.subtitle_shadow_mode_input.currentData() == "on",
            subtitle_shadow_color=str(self.subtitle_shadow_color_input.currentData() or DEFAULT_SUBTITLE_SHADOW_COLOR),
            subtitle_shadow_opacity=self.subtitle_shadow_opacity_input.value(),
            subtitle_shadow_offset=self.subtitle_shadow_offset_input.value(),
            subtitle_script_text=self.subtitle_script_input.toPlainText().strip(),
            subtitle_cues=self._collect_subtitle_cues_from_table(),
            stickers=[
                StickerItem(
                    path=item.path,
                    x=item.x,
                    y=item.y,
                    scale=item.scale,
                    opacity=item.opacity,
                    start_time=item.start_time,
                    end_time=item.end_time,
                    animation=item.animation,
                    name=item.name,
                )
                for item in self.sticker_items
                if item.path.strip()
            ],
            preview_timestamp=self.preview_timestamp_input.value(),
            output_dir=output_dir_value,
        )

    def _flush_state_save(self) -> None:
        if self._state_save_timer.isActive():
            self._state_save_timer.stop()
        if self._restoring_state or not self._pending_state_save:
            return
        self._pending_state_save = False
        save_app_state(self.workspace, self._build_app_state())

    def _make_unique_folder_name(self, base_name: str) -> str:
        name = base_name.strip() or "分镜文件夹"
        existing_names = {folder.name for folder in self.storyboard_folders}
        if name not in existing_names:
            return name

        index = 2
        while True:
            candidate = f"{name}_{index}"
            if candidate not in existing_names:
                return candidate
            index += 1

    def _show_error(self, title: str, message: str) -> None:
        QMessageBox.critical(self, title, message)

    def _is_background_task_running(self) -> bool:
        return (
            self._render_thread is not None
            or self._subtitle_thread is not None
            or self._transition_preview_thread is not None
        )

    def _set_render_busy(self, busy: bool) -> None:
        self.preview_button.setEnabled(not busy)
        self.start_button.setEnabled(not busy)
        self.reset_button.setEnabled(not busy)
        if hasattr(self, "transition_preview_button") and self._transition_preview_thread is None:
            self.transition_preview_button.setEnabled(not busy)
        self._sync_subtitle_mode()

    def _set_subtitle_busy(self, busy: bool) -> None:
        self.preview_button.setEnabled(not busy)
        self.start_button.setEnabled(not busy)
        self.reset_button.setEnabled(not busy)
        if hasattr(self, "transition_preview_button") and self._transition_preview_thread is None:
            self.transition_preview_button.setEnabled(not busy)
        self._sync_subtitle_mode()

    def _handle_render_progress(self, message: str, current: int, total: int) -> None:
        total_value = max(total, 1)
        self.progress_bar.setRange(0, total_value)
        self.progress_bar.setValue(max(0, min(current, total_value)))
        if current == 0 and total_value == 1:
            status_text = "正在生成预览"
        elif current == 0:
            status_text = "正在准备素材"
        elif current < total_value:
            status_text = f"正在生成第 {current + 1} / {total_value} 条"
        else:
            status_text = "正在整理结果"
        self.progress_label.setText(f"当前状态：{status_text}")
        self.statusBar().showMessage(message or status_text)

    def _handle_render_success(self, summary) -> None:
        self.last_export_dir = summary.export_dir
        first_output = summary.outputs[0]
        mode_label = self._current_render_mode_label or "任务"
        lines = [
            f"{mode_label}完成",
            f"导出目录：{summary.export_dir}",
            f"任务记录：{summary.manifest_path}",
            f"生成数量：{len(summary.outputs)}",
            f"第一条成片：{first_output.output_path}",
        ]
        if first_output.subtitle_file is not None:
            lines.append(f"字幕文件：{first_output.subtitle_file}")
        if first_output.preview_image is not None:
            lines.append(f"预览图：{first_output.preview_image}")
        if len(summary.outputs) > 1:
            lines.append("更多成片：")
            for item in summary.outputs[1:4]:
                lines.append(f"- {item.output_path}")
            if len(summary.outputs) > 4:
                lines.append(f"- 其余 {len(summary.outputs) - 4} 条请直接打开导出目录查看")

        self.progress_bar.setValue(self.progress_bar.maximum())
        self.progress_label.setText(f"当前状态：{mode_label}完成")
        self.result_output.setPlainText("\n".join(lines))
        self.statusBar().showMessage(f"{mode_label}完成：{summary.export_dir}")

    def _handle_render_failure(self, message: str) -> None:
        mode_label = self._current_render_mode_label or "任务"
        self.progress_label.setText(f"当前状态：{mode_label}失败")
        self.result_output.setPlainText(f"{mode_label}失败\n\n{message}")
        self._show_error(f"{mode_label}失败", message)

    def _handle_render_thread_finished(self) -> None:
        self._render_thread = None
        self._render_worker = None
        self._set_render_busy(False)

    def _handle_subtitle_draft_success(self, cues) -> None:
        self._fill_subtitle_table(cues)
        self._set_subtitle_editor_visible(True)
        self.result_output.setPlainText(f"已生成 {len(cues)} 条字幕草稿，你可以直接在下方表格里修改。")
        self.statusBar().showMessage(f"字幕草稿已生成，共 {len(cues)} 条")
        self._save_state()

    def _handle_subtitle_draft_failure(self, message: str) -> None:
        self.result_output.setPlainText(f"生成字幕草稿失败\n\n{message}")
        self._show_error("生成字幕草稿失败", message)

    def _handle_subtitle_thread_finished(self) -> None:
        self._subtitle_thread = None
        self._subtitle_worker = None
        self._set_subtitle_busy(False)

    def _open_path(self, path: Path, label: str) -> None:
        target = Path(path).resolve()
        if not target.exists() and not target.suffix:
            target.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            self._show_error("路径不存在", f"{label}不存在：{target}")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def _is_hex_color(self, value: str) -> bool:
        text = str(value).strip()
        if len(text) != 7 or not text.startswith("#"):
            return False
        return all(char in "0123456789ABCDEFabcdef" for char in text[1:])

    def _try_append_combo_color(self, combo: QComboBox, value: str) -> int:
        normalized = str(value).strip().upper()
        if not self._is_hex_color(normalized):
            return -1

        supports_color_data = any(self._is_hex_color(str(combo.itemData(index))) for index in range(combo.count()))
        if not supports_color_data:
            return -1

        for index in range(combo.count()):
            existing = str(combo.itemData(index)).strip()
            if self._is_hex_color(existing) and existing.upper() == normalized:
                return index

        combo.addItem(f"模板色 {normalized}", normalized)
        return combo.count() - 1

    def _set_combo_by_data(self, combo: QComboBox, value: str, fallback_index: int = 0) -> None:
        target_value = str(value).strip()
        index = -1
        for item_index in range(combo.count()):
            item_value = str(combo.itemData(item_index)).strip()
            if self._is_hex_color(item_value) and self._is_hex_color(target_value):
                if item_value.upper() == target_value.upper():
                    index = item_index
                    break
            elif item_value == target_value:
                index = item_index
                break
        if index < 0:
            index = self._try_append_combo_color(combo, target_value)
        combo.setCurrentIndex(index if index >= 0 else fallback_index)

    def _wrap_scroll(self, content: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        return scroll

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._apply_responsive_layout()

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        QTimer.singleShot(0, self._stabilize_layout_after_show)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._is_background_task_running():
            QMessageBox.information(self, "任务进行中", "当前还有任务正在执行，请等待完成后再关闭窗口。")
            event.ignore()
            return
        self._flush_state_save()
        self._stop_transition_preview_playback()
        super().closeEvent(event)

    def _apply_responsive_layout(self) -> None:
        if self.content_layout is None or self.left_scroll is None or self.preview_group is None or self.execute_group is None:
            return

        narrow_mode = self.width() < 1260
        target_direction = (
            QBoxLayout.Direction.TopToBottom if narrow_mode else QBoxLayout.Direction.LeftToRight
        )
        if self.content_layout.direction() != target_direction:
            self.content_layout.setDirection(target_direction)

        if narrow_mode:
            self.left_scroll.setMinimumWidth(0)
            self.left_scroll.setMinimumHeight(0)
            self.left_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
            self.preview_group.setMinimumWidth(0)
            self.preview_group.setMinimumHeight(0)
            self.preview_group.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
            self.execute_group.setMinimumHeight(0)
            self.execute_group.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.subtitle_preview_widget.set_compact_mode(True)
            self.subtitle_preview_widget.setMinimumHeight(150)
            self.subtitle_preview_widget.setMaximumHeight(320)
            self.transition_video_widget.setMinimumHeight(150)
            self.result_output.setMinimumHeight(64)
            self.result_output.setMaximumHeight(80)
            self.content_layout.setStretch(0, 8)
            self.content_layout.setStretch(1, 3)
        else:
            self.left_scroll.setMinimumWidth(460)
            self.left_scroll.setMinimumHeight(0)
            self.left_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.preview_group.setMinimumWidth(340)
            self.preview_group.setMinimumHeight(0)
            self.preview_group.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
            self.execute_group.setMinimumHeight(0)
            self.execute_group.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.subtitle_preview_widget.set_compact_mode(False)
            self.subtitle_preview_widget.setMinimumHeight(180)
            self.subtitle_preview_widget.setMaximumHeight(16777215)
            self.transition_video_widget.setMinimumHeight(180)
            self.result_output.setMinimumHeight(72)
            self.result_output.setMaximumHeight(92)
            self.content_layout.setStretch(0, 5)
            self.content_layout.setStretch(1, 4)

        central = self.centralWidget()
        if central is not None:
            layout = central.layout()
            if layout is not None:
                layout.invalidate()
                layout.activate()
            central.updateGeometry()

        window_layout = self.layout()
        if window_layout is not None:
            window_layout.invalidate()
            window_layout.activate()

        self.setMinimumWidth(684 if narrow_mode else 846)
        self.setMinimumHeight(0)
        self.updateGeometry()

    def _stabilize_layout_after_show(self) -> None:
        self._apply_responsive_layout()
        if self.left_scroll is not None and self.left_scroll.widget() is not None:
            self.left_scroll.widget().adjustSize()
        central = self.centralWidget()
        if central is not None:
            central.updateGeometry()
        self._apply_pending_window_resize()

    def schedule_window_resize(self, width: int, height: int) -> None:
        self._pending_window_size = QSize(max(1, int(width)), max(1, int(height)))
        if self.isVisible():
            QTimer.singleShot(0, self._apply_pending_window_resize)

    def _apply_pending_window_resize(self) -> None:
        if self._pending_window_size is None:
            return
        target = QSize(self._pending_window_size)
        self._pending_window_size = None
        self.setMinimumHeight(0)
        self.resize(target)
