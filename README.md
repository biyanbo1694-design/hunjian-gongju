# 高洁

`高洁` 是一个 Windows 本地分镜混剪工具（Python 3.11 + PySide6 + FFmpeg）。

## 当前能力
- 分镜文件夹管理（新增、删除、清空）
- 支持视频/图片素材混剪
- 固定时长 / 随机时长区间
- 59 个转场效果
- 贴纸叠加（位置、大小、透明度、时间段、入场动画）
- 字幕模式：`无字幕`、`粘贴文案自动对齐`
- 字幕花字模板、样式预览与导出烧录
- 批量导出 `mp4`，并生成 `manifest.json`

## 安装

```powershell
cd "C:\Users\Administrator\Desktop\混剪\Storyboard Mix Lite"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -U pip
pip install -e .
```

## 启动 GUI

```powershell
storyboard-mix-lite
```

或：

```powershell
python -m storyboard_mix_lite
```

## 命令行引擎

### 1) 按配置文件执行混剪

```powershell
storyboard-mix-lite run --config C:\path\mix_config.json
```

可选：

```powershell
storyboard-mix-lite run --config C:\path\mix_config.json --root C:\path\workspace
```

### 2) 内置自检

```powershell
storyboard-mix-lite self-check
```

或：

```powershell
python scripts\self_check.py --root C:\path\workspace
```

## 配置文件示例（mix_config.json）

```json
{
  "task_name": "demo_mix",
  "storyboards": [
    { "name": "A", "path": "C:/素材/分镜A" },
    { "name": "B", "path": "C:/素材/分镜B" }
  ],
  "audio_path": "C:/素材/bgm.mp3",
  "mix_count": 3,
  "duration_mode": "fixed",
  "segment_duration": 1.8,
  "transition_effect": "fade",
  "transition_duration": 0.35,
  "subtitle_mode": "script",
  "subtitle_script_text": "第一句。第二句。第三句。",
  "output_dir": "C:/导出目录"
}
```
