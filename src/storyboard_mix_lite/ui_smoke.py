from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import QApplication, QBoxLayout

from storyboard_mix_lite.storage import WorkspacePaths
from storyboard_mix_lite.ui.main_window import MainWindow


SIZE_PRESETS = [
    ("100%", 1366, 768),
    ("125%", 1093, 614),
    ("150%", 911, 512),
]


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def run_layout_smoke(workspace_root: Path) -> int:
    workspace = WorkspacePaths(workspace_root)
    workspace.ensure()

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    try:
        for label, width, height in SIZE_PRESETS:
            window = MainWindow(workspace_root)
            window.resize(width, height)
            window.schedule_window_resize(width, height)
            window.show()
            app.processEvents()
            app.processEvents()
            window.resize(width, height)
            app.processEvents()
            window._stabilize_layout_after_show()
            app.processEvents()
            _assert(window.width() == width, f"{label} 实际宽度异常：expected={width}, actual={window.width()}")
            _assert(window.height() == height, f"{label} 实际高度异常：expected={height}, actual={window.height()}")

            expected_direction = (
                QBoxLayout.Direction.TopToBottom if width < 1260 else QBoxLayout.Direction.LeftToRight
            )
            actual_direction = window.content_layout.direction()
            _assert(
                actual_direction == expected_direction,
                f"{label} 布局方向异常：expected={expected_direction}, actual={actual_direction}",
            )
            _assert(window.left_scroll.width() > 0, f"{label} 左侧参数区宽度异常")
            _assert(window.preview_group.width() > 0, f"{label} 预览区宽度异常")
            _assert(window.execute_group.height() > 0, f"{label} 导出区高度异常")
            _assert(window.start_button.isVisible(), f"{label} 导出按钮不可见")

            central = window.centralWidget()
            _assert(central is not None, f"{label} 缺少 centralWidget")
            _assert(
                window.execute_group.geometry().bottom() <= central.height() + 2,
                f"{label} 导出区超出窗口底部",
            )

            window._activate_workflow_step("export", scroll=False)
            app.processEvents()
            _assert(window.storyboard_group_card.is_collapsed(), f"{label} 导出步骤未收起素材卡")
            _assert(window.timing_group_card.is_collapsed(), f"{label} 导出步骤未收起时长卡")
            _assert(window.subtitle_style_group_card.is_collapsed(), f"{label} 导出步骤未收起字幕卡")
            _assert(window.sticker_group_card.is_collapsed(), f"{label} 导出步骤未收起贴纸卡")

            window._activate_workflow_step("subtitle", scroll=False)
            window._set_combo_by_data(window.subtitle_mode_input, "script")
            window._sync_subtitle_mode()
            app.processEvents()
            _assert(not window.subtitle_editor_group.isHidden(), f"{label} 启用字幕后文案卡未显示")
            _assert(not window.subtitle_editor_group.is_collapsed(), f"{label} 启用字幕后文案卡未展开")

            print(
                f"[通过] {label} -> size={width}x{height}, "
                f"actual={window.width()}x{window.height()}, "
                f"direction={actual_direction}, execute_bottom={window.execute_group.geometry().bottom()}"
            )
            window.close()
            app.processEvents()
    finally:
        app.quit()

    return 0
