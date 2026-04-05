from __future__ import annotations

import argparse
import ctypes
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from storyboard_mix_lite.cli import run_cli_mix, run_cli_self_check
from storyboard_mix_lite.constants import APP_NAME, APP_SUBTITLE
from storyboard_mix_lite.runtime import get_asset_path, get_default_workspace_root
from storyboard_mix_lite.ui.main_window import MainWindow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="storyboard-mix-lite",
        description=f"{APP_NAME} - {APP_SUBTITLE}",
    )
    subparsers = parser.add_subparsers(dest="command")

    gui_parser = subparsers.add_parser("gui", help="启动桌面界面")
    gui_parser.add_argument("--root", default="", help="工作目录（默认：程序目录下 workspace）")

    run_parser = subparsers.add_parser("run", help="按 JSON 配置执行命令行混剪")
    run_parser.add_argument("--config", required=True, help="配置文件路径（JSON）")
    run_parser.add_argument("--root", default="", help="工作目录（默认：程序目录下 workspace）")

    check_parser = subparsers.add_parser("self-check", help="执行内置功能自检")
    check_parser.add_argument("--root", default="", help="工作目录（默认：程序目录下 workspace）")
    return parser


def _normalize_argv(argv: list[str] | None) -> list[str]:
    raw = list(argv if argv is not None else sys.argv[1:])
    if not raw:
        return ["gui"]
    if raw[0] in {"gui", "run", "self-check", "-h", "--help"}:
        return raw
    if raw[0].startswith("-"):
        return ["gui", *raw]
    return raw


def _resolve_workspace_root(root_arg: str) -> Path:
    return Path(root_arg).resolve() if str(root_arg).strip() else get_default_workspace_root()


def _build_stylesheet() -> str:
    chevron_down = get_asset_path("chevron-down.svg").as_posix()
    chevron_up = get_asset_path("chevron-up.svg").as_posix()
    stylesheet = """
        QWidget {
            color: #202124;
        }
        QMainWindow {
            background: #F3F3F3;
        }
        QFrame#sectionCard {
            background: #FFFFFF;
            border: 1px solid #D3D3D3;
            border-radius: 6px;
        }
        QPushButton#sectionTitle {
            color: #2F2F2F;
            font-size: 14px;
            font-weight: 600;
            background: transparent;
            border: none;
            padding: 0;
            text-align: left;
        }
        QPushButton#sectionTitle:hover,
        QPushButton#sectionTitle:pressed,
        QPushButton#sectionTitle:checked {
            background: transparent;
            border: none;
        }
        QLabel#sectionSummary {
            color: #7A7A7A;
            background: transparent;
        }
        QPushButton {
            background: #FFFFFF;
            border: 1px solid #BDBDBD;
            border-radius: 4px;
            padding: 6px 12px;
            min-height: 18px;
        }
        QPushButton:hover {
            background: #F7F7F7;
            border-color: #AFAFAF;
        }
        QPushButton:pressed {
            background: #ECECEC;
        }
        QPushButton[workflowStep="true"] {
            min-height: 22px;
            padding: 7px 14px;
        }
        QPushButton[workflowStep="true"]:checked {
            background: #EAF3FF;
            border-color: #9EC2FF;
            color: #0A63D8;
        }
        QPushButton#softPrimaryButton {
            background: #EEF4FF;
            border-color: #C9DBFF;
            color: #0A63D8;
        }
        QPushButton#softPrimaryButton:hover {
            background: #E2EEFF;
            border-color: #AFCBFF;
        }
        QPushButton#softPrimaryButton:pressed {
            background: #D7E6FF;
        }
        QPushButton#accentButton {
            background: #111111;
            border-color: #111111;
            color: #FFFFFF;
        }
        QPushButton#accentButton:hover {
            background: #202020;
            border-color: #202020;
        }
        QPushButton#accentButton:pressed {
            background: #000000;
            border-color: #000000;
        }
        QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget {
            background: #FFFFFF;
            border: 1px solid #C8C8C8;
            border-radius: 4px;
            selection-background-color: #D7E7FF;
        }
        QScrollArea {
            background: transparent;
            border: none;
        }
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
            padding: 4px 8px;
            min-height: 18px;
        }
        QComboBox {
            padding-right: 28px;
        }
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 24px;
            background: #FAFAFA;
            border-left: 1px solid #D0D0D0;
            border-top-right-radius: 4px;
            border-bottom-right-radius: 4px;
        }
        QComboBox::down-arrow {
            image: url(__CHEVRON_DOWN__);
            width: 12px;
            height: 12px;
        }
        QComboBox::drop-down:hover,
        QAbstractSpinBox::up-button:hover,
        QAbstractSpinBox::down-button:hover {
            background: #FAFAFA;
        }
        QComboBox::drop-down:pressed,
        QAbstractSpinBox::up-button:pressed,
        QAbstractSpinBox::down-button:pressed {
            background: #FAFAFA;
        }
        QAbstractSpinBox {
            padding-right: 28px;
        }
        QAbstractSpinBox QLineEdit {
            background: transparent;
            border: none;
            padding: 0;
            selection-background-color: transparent;
            selection-color: #202124;
        }
        QAbstractSpinBox::up-button {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 24px;
            background: #FAFAFA;
            border-left: 1px solid #D0D0D0;
            border-bottom: 1px solid #D0D0D0;
            border-top-right-radius: 4px;
        }
        QAbstractSpinBox::down-button {
            subcontrol-origin: padding;
            subcontrol-position: bottom right;
            width: 24px;
            background: #FAFAFA;
            border-left: 1px solid #D0D0D0;
            border-bottom-right-radius: 4px;
        }
        QAbstractSpinBox::up-arrow {
            image: url(__CHEVRON_UP__);
            width: 10px;
            height: 10px;
        }
        QAbstractSpinBox::down-arrow {
            image: url(__CHEVRON_DOWN__);
            width: 10px;
            height: 10px;
        }
        QPlainTextEdit, QTableWidget {
            padding: 6px;
        }
        QLabel {
            background: transparent;
        }
        QLabel[formLabel="true"] {
            color: #363636;
        }
        QStatusBar {
            background: #F3F3F3;
            color: #505050;
        }
        QProgressBar {
            background: #EBEBEB;
            border: 1px solid #C8C8C8;
            border-radius: 4px;
            min-height: 14px;
            text-align: center;
        }
        QProgressBar::chunk {
            border-radius: 3px;
            background: #2E7D32;
        }
        QHeaderView::section {
            background: #F5F5F5;
            border: 1px solid #D0D0D0;
            padding: 6px;
            color: #404040;
        }
    """
    return stylesheet.replace("__CHEVRON_DOWN__", chevron_down).replace("__CHEVRON_UP__", chevron_up)


def _focus_existing_window() -> bool:
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, APP_NAME)
        if not hwnd:
            return False
        user32.ShowWindow(hwnd, 9)
        user32.BringWindowToTop(hwnd)
        return bool(user32.SetForegroundWindow(hwnd))
    except Exception:
        return False


def _resolve_launch_window_size(app: QApplication, default_width: int, default_height: int) -> tuple[int, int]:
    screen = app.primaryScreen()
    if screen is None:
        return default_width, default_height
    available = screen.availableGeometry()
    width = min(default_width, max(320, available.width() - 24))
    height = min(default_height, max(480, available.height() - 48))
    return width, height


def _acquire_single_instance_lock(app: QApplication, _workspace_root: Path) -> QLockFile | None:
    lock = QLockFile(str((Path(tempfile.gettempdir()) / "gaojie.instance.lock").resolve()))
    lock.setStaleLockTime(10_000)
    if not lock.tryLock(50):
        if not _focus_existing_window():
            QMessageBox.information(None, APP_NAME, "工具已经打开，请先切换到已打开的窗口。")
        return None
    app._single_instance_lock = lock  # type: ignore[attr-defined]
    return lock


def run_gui(workspace_root: Path) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 9))
    app.setStyleSheet(_build_stylesheet())

    lock = _acquire_single_instance_lock(app, workspace_root)
    if lock is None:
        return 0

    icon_path = get_asset_path("gaojie.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow(workspace_root)
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    launch_width, launch_height = _resolve_launch_window_size(app, window.width(), window.height())
    window.resize(launch_width, launch_height)
    window.schedule_window_resize(launch_width, launch_height)
    window.show()
    try:
        return app.exec()
    finally:
        if lock.isLocked():
            lock.unlock()


def main(argv: list[str] | None = None) -> int:
    normalized_argv = _normalize_argv(argv)
    args = build_parser().parse_args(normalized_argv)

    if args.command == "run":
        return run_cli_mix(
            config_path=Path(args.config).resolve(),
            workspace_root=_resolve_workspace_root(args.root),
        )
    if args.command == "self-check":
        return run_cli_self_check(_resolve_workspace_root(args.root))

    return run_gui(_resolve_workspace_root(getattr(args, "root", "")))
