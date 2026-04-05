# 高洁 便携版发布说明

## 启动方式
1. 双击 `高洁.exe` 即可启动。
2. 程序默认使用同目录下的 `workspace` 作为工作区。
3. 成片默认导出到 `workspace/exports/`。

## 发布前检查
- `高洁.exe`
- `ffmpeg/ffmpeg.exe`
- `ffmpeg/ffprobe.exe`
- `workspace/`（可为空目录结构）

## 目录建议
发布时请保持以下结构：

```text
高洁/
  高洁.exe
  ffmpeg/
    ffmpeg.exe
    ffprobe.exe
  workspace/
    config/
    exports/
    storyboards/
    temp/
```

## 常见问题
- 缺少 `ffmpeg`：工具将尝试使用系统 PATH 中的 ffmpeg。
- 只拷贝 exe：可能导致资源、导出或预览异常，建议整包拷贝。
