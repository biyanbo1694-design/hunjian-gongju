from __future__ import annotations

APP_NAME = "高洁"
APP_SUBTITLE = "高级分镜混剪工作台"

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".m4v",
    ".webm",
    ".flv",
    ".wmv",
    ".mpg",
    ".mpeg",
}

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
}

AUDIO_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".aac",
    ".m4a",
    ".flac",
    ".ogg",
    ".wma",
}

VISUAL_EXTENSIONS = VIDEO_EXTENSIONS | IMAGE_EXTENSIONS

DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
DEFAULT_FPS = 30
DEFAULT_VIDEO_CODEC = "libx264"
DEFAULT_AUDIO_CODEC = "aac"
DEFAULT_AUDIO_BITRATE = "192k"
DEFAULT_STORYBOARD_COUNT = 3
DEFAULT_MIX_COUNT = 3
DEFAULT_SEGMENT_DURATION = 2.0
DEFAULT_DURATION_MODE = "fixed"
DEFAULT_SEGMENT_DURATION_MIN = 1.5
DEFAULT_SEGMENT_DURATION_MAX = 3.0
DEFAULT_TRANSITION_EFFECT = "none"
DEFAULT_TRANSITION_DURATION = 0.4
DEFAULT_SUBTITLE_MODE = "off"
DEFAULT_SUBTITLE_POSITION = "bottom"
DEFAULT_SUBTITLE_CUSTOM_X = 50.0
DEFAULT_SUBTITLE_CUSTOM_Y = 86.0
DEFAULT_SUBTITLE_SAFE_MARGIN = 6.0
DEFAULT_SUBTITLE_REGION_LOCK = "free"
DEFAULT_SUBTITLE_SHOW_SAFE_ZONE = True
DEFAULT_SUBTITLE_FONT_SIZE = 48
DEFAULT_SUBTITLE_MAX_CHARS_PER_LINE = 16
DEFAULT_SUBTITLE_MAX_LINES = 2
DEFAULT_SUBTITLE_TEMPLATE_ID = "custom"
DEFAULT_SUBTITLE_TEXT_COLOR = "#FFFFFF"
DEFAULT_SUBTITLE_OUTLINE_COLOR = "#000000"
DEFAULT_SUBTITLE_OUTLINE_WIDTH = 3
DEFAULT_SUBTITLE_BACKGROUND_ENABLED = False
DEFAULT_SUBTITLE_BACKGROUND_COLOR = "#000000"
DEFAULT_SUBTITLE_BACKGROUND_OPACITY = 55
DEFAULT_SUBTITLE_BOLD = True
DEFAULT_SUBTITLE_SHADOW_ENABLED = False
DEFAULT_SUBTITLE_SHADOW_COLOR = "#000000"
DEFAULT_SUBTITLE_SHADOW_OPACITY = 65
DEFAULT_SUBTITLE_SHADOW_OFFSET = 2
DEFAULT_SUBTITLE_LETTER_SPACING = 0.0
DEFAULT_PREVIEW_TIMESTAMP = 1.0
DEFAULT_STICKER_SCALE = 0.22
DEFAULT_STICKER_OPACITY = 85
DEFAULT_STICKER_X = 72.0
DEFAULT_STICKER_Y = 10.0
DEFAULT_STICKER_START = 0.0
DEFAULT_STICKER_END = 0.0
DEFAULT_STICKER_ANIMATION = "none"

TRANSITION_NONE_OPTION = ("无转场", "none")

TRANSITION_GROUP_OPTIONS = [
    (
        "常用",
        [
            ("淡入淡出", "fade"),
            ("溶解", "dissolve"),
            ("左滑", "slideleft"),
            ("右滑", "slideright"),
            ("上滑", "slideup"),
            ("下滑", "slidedown"),
            ("白闪", "fadewhite"),
            ("黑场淡切", "fadeblack"),
            ("快速淡入", "fadefast"),
            ("慢速淡入", "fadeslow"),
            ("灰阶淡化", "fadegrays"),
        ],
    ),
    (
        "滑动与覆盖",
        [
            ("平滑左移", "smoothleft"),
            ("平滑右移", "smoothright"),
            ("平滑上移", "smoothup"),
            ("平滑下移", "smoothdown"),
            ("左覆盖", "coverleft"),
            ("右覆盖", "coverright"),
            ("上覆盖", "coverup"),
            ("下覆盖", "coverdown"),
            ("左揭示", "revealleft"),
            ("右揭示", "revealright"),
            ("上揭示", "revealup"),
            ("下揭示", "revealdown"),
        ],
    ),
    (
        "擦除",
        [
            ("左擦除", "wipeleft"),
            ("右擦除", "wiperight"),
            ("上擦除", "wipeup"),
            ("下擦除", "wipedown"),
            ("左上擦除", "wipetl"),
            ("右上擦除", "wipetr"),
            ("左下擦除", "wipebl"),
            ("右下擦除", "wipebr"),
            ("左上对角切", "diagtl"),
            ("右上对角切", "diagtr"),
            ("左下对角切", "diagbl"),
            ("右下对角切", "diagbr"),
        ],
    ),
    (
        "开合与裁切",
        [
            ("圆形裁切", "circlecrop"),
            ("矩形裁切", "rectcrop"),
            ("圆形打开", "circleopen"),
            ("圆形关闭", "circleclose"),
            ("垂直打开", "vertopen"),
            ("垂直关闭", "vertclose"),
            ("横向打开", "horzopen"),
            ("横向关闭", "horzclose"),
            ("横向挤压", "squeezeh"),
            ("纵向挤压", "squeezev"),
            ("缩放推进", "zoomin"),
        ],
    ),
    (
        "切片与风切",
        [
            ("横切片向左", "hlslice"),
            ("横切片向右", "hrslice"),
            ("竖切片向上", "vuslice"),
            ("竖切片向下", "vdslice"),
            ("横风切向左", "hlwind"),
            ("横风切向右", "hrwind"),
            ("竖风切向上", "vuwind"),
            ("竖风切向下", "vdwind"),
        ],
    ),
    (
        "特效",
        [
            ("距离过渡", "distance"),
            ("径向过渡", "radial"),
            ("像素化", "pixelize"),
            ("水平模糊", "hblur"),
        ],
    ),
]

TRANSITION_OPTIONS = [TRANSITION_NONE_OPTION]
for _group_name, _group_items in TRANSITION_GROUP_OPTIONS:
    TRANSITION_OPTIONS.extend(_group_items)

TRANSITION_LABELS = {value: label for label, value in TRANSITION_OPTIONS}
TRANSITION_GROUP_LABELS = {
    value: "基础" if value == TRANSITION_NONE_OPTION[1] else group_name
    for group_name, group_items in TRANSITION_GROUP_OPTIONS
    for _label, value in group_items
}
TRANSITION_GROUP_LABELS[TRANSITION_NONE_OPTION[1]] = "基础"

SUPPORTED_TRANSITION_EFFECTS = {value for _label, value in TRANSITION_OPTIONS}

SUBTITLE_MODE_OPTIONS = [
    ("无字幕", "off"),
    ("粘贴文案自动对齐", "script"),
]

SUBTITLE_POSITION_OPTIONS = [
    ("顶部", "top"),
    ("中间", "middle"),
    ("底部", "bottom"),
    ("自定义", "custom"),
]

SUBTITLE_REGION_LOCK_OPTIONS = [
    ("不锁定", "free"),
    ("上方区域", "top"),
    ("中间区域", "middle"),
    ("下方区域", "bottom"),
]

SUBTITLE_TEXT_COLOR_OPTIONS = [
    ("白色", "#FFFFFF"),
    ("奶油白", "#FFF3D8"),
    ("暖黄", "#FFD54F"),
    ("高亮黄", "#FFE600"),
    ("金色", "#FFC64D"),
    ("橙色", "#FF9F43"),
    ("红色", "#FF5C5C"),
    ("粉色", "#FFB6D5"),
    ("紫粉", "#E8A3FF"),
    ("青色", "#66E5FF"),
    ("薄荷绿", "#8AF5C6"),
    ("黑色", "#111111"),
]

SUBTITLE_OUTLINE_COLOR_OPTIONS = [
    ("黑色", "#000000"),
    ("深灰", "#1A1A1A"),
    ("深蓝", "#132238"),
    ("深红", "#3B1010"),
    ("深绿", "#102B1A"),
    ("棕色", "#4A2E1F"),
    ("紫黑", "#2A1637"),
    ("白色", "#FFFFFF"),
]

SUBTITLE_BACKGROUND_OPTIONS = [
    ("关闭", "off"),
    ("开启", "on"),
]

SUBTITLE_BOLD_OPTIONS = [
    ("常规", "off"),
    ("加粗", "on"),
]

SUBTITLE_SHADOW_OPTIONS = [
    ("关闭", "off"),
    ("开启", "on"),
]

SUBTITLE_BACKGROUND_COLOR_OPTIONS = [
    ("黑色", "#000000"),
    ("深蓝", "#132238"),
    ("深绿", "#102B1A"),
    ("深红", "#3B1010"),
    ("紫色", "#40205A"),
    ("亮黄", "#FFE600"),
    ("红色", "#FF4D4F"),
    ("白色", "#FFFFFF"),
]

SUBTITLE_SHADOW_COLOR_OPTIONS = SUBTITLE_OUTLINE_COLOR_OPTIONS

SUBTITLE_STYLE_TEMPLATES = [
    {
        "id": "classic_white",
        "category": "基础口播",
        "label": "经典白字黑边",
        "font_size": 48,
        "text_color": "#FFFFFF",
        "outline_color": "#000000",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 55,
    },
    {
        "id": "cream_soft",
        "category": "基础口播",
        "label": "奶油白柔和",
        "font_size": 48,
        "text_color": "#FFF3D8",
        "outline_color": "#1A1A1A",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 50,
    },
    {
        "id": "bright_yellow",
        "category": "基础口播",
        "label": "暖黄强调",
        "font_size": 50,
        "text_color": "#FFD54F",
        "outline_color": "#000000",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 55,
    },
    {
        "id": "cyan_clean",
        "category": "基础口播",
        "label": "青蓝清爽",
        "font_size": 46,
        "text_color": "#66E5FF",
        "outline_color": "#132238",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#132238",
        "background_opacity": 48,
    },
    {
        "id": "story_milktea",
        "category": "情绪剧情",
        "label": "温柔奶茶",
        "font_size": 48,
        "text_color": "#FFF3D8",
        "outline_color": "#4A2E1F",
        "outline_width": 2,
        "bold": False,
        "letter_spacing": 0.6,
        "background_enabled": True,
        "background_color": "#4A2E1F",
        "background_opacity": 34,
    },
    {
        "id": "warm_orange",
        "category": "情绪剧情",
        "label": "暖橙故事感",
        "font_size": 50,
        "text_color": "#FF9F43",
        "outline_color": "#3B1010",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#3B1010",
        "background_opacity": 40,
    },
    {
        "id": "movie_gray",
        "category": "情绪剧情",
        "label": "电影灰白",
        "font_size": 46,
        "text_color": "#FFFFFF",
        "outline_color": "#1A1A1A",
        "outline_width": 2,
        "bold": False,
        "letter_spacing": 0.3,
        "background_enabled": True,
        "background_color": "#000000",
        "background_opacity": 28,
    },
    {
        "id": "cool_green",
        "category": "情绪剧情",
        "label": "冷青克制",
        "font_size": 46,
        "text_color": "#8AF5C6",
        "outline_color": "#102B1A",
        "outline_width": 2,
        "background_enabled": False,
        "background_color": "#102B1A",
        "background_opacity": 45,
    },
    {
        "id": "hot_yellow_black",
        "category": "带货种草",
        "label": "爆款黄黑",
        "font_size": 56,
        "text_color": "#FFE600",
        "outline_color": "#000000",
        "outline_width": 4,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 55,
    },
    {
        "id": "red_white_callout",
        "category": "带货种草",
        "label": "红白强调",
        "font_size": 54,
        "text_color": "#FFFFFF",
        "outline_color": "#FF4D4F",
        "outline_width": 4,
        "background_enabled": False,
        "background_color": "#FF4D4F",
        "background_opacity": 60,
    },
    {
        "id": "luxury_gold",
        "category": "带货种草",
        "label": "金边高端",
        "font_size": 50,
        "text_color": "#FFC64D",
        "outline_color": "#4A2E1F",
        "outline_width": 3,
        "bold": False,
        "background_enabled": False,
        "background_color": "#1A1A1A",
        "background_opacity": 36,
        "shadow_enabled": True,
        "shadow_color": "#4A2E1F",
        "shadow_opacity": 70,
        "shadow_offset": 2,
        "letter_spacing": 0.5,
    },
    {
        "id": "tech_blue",
        "category": "带货种草",
        "label": "蓝白科技感",
        "font_size": 48,
        "text_color": "#66E5FF",
        "outline_color": "#132238",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#132238",
        "background_opacity": 35,
        "shadow_enabled": True,
        "shadow_color": "#132238",
        "shadow_opacity": 72,
        "shadow_offset": 2,
        "letter_spacing": 0.3,
    },
    {
        "id": "variety_yellow_bar",
        "category": "综艺花字",
        "label": "综艺黄条",
        "font_size": 54,
        "text_color": "#111111",
        "outline_color": "#FFFFFF",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#FFE600",
        "background_opacity": 80,
    },
    {
        "id": "variety_pink_bar",
        "category": "综艺花字",
        "label": "综艺粉条",
        "font_size": 54,
        "text_color": "#FFFFFF",
        "outline_color": "#2A1637",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#E8A3FF",
        "background_opacity": 75,
    },
    {
        "id": "variety_punch",
        "category": "综艺花字",
        "label": "夸张撞色",
        "font_size": 58,
        "text_color": "#FFE600",
        "outline_color": "#FF4D4F",
        "outline_width": 4,
        "background_enabled": False,
        "background_color": "#FF4D4F",
        "background_opacity": 65,
    },
    {
        "id": "variety_black_yellow",
        "category": "综艺花字",
        "label": "黑黄弹幕感",
        "font_size": 56,
        "text_color": "#FFE600",
        "outline_color": "#000000",
        "outline_width": 5,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 60,
    },
    {
        "id": "minimal_white",
        "category": "高级简洁",
        "label": "极简白字",
        "font_size": 42,
        "text_color": "#FFFFFF",
        "outline_color": "#1A1A1A",
        "outline_width": 2,
        "bold": False,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 20,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 68,
        "shadow_offset": 2,
        "letter_spacing": 0.4,
    },
    {
        "id": "light_gray",
        "category": "高级简洁",
        "label": "轻描边灰白",
        "font_size": 42,
        "text_color": "#FFF3D8",
        "outline_color": "#1A1A1A",
        "outline_width": 1,
        "bold": False,
        "background_enabled": False,
        "background_color": "#000000",
        "background_opacity": 20,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 58,
        "shadow_offset": 1,
        "letter_spacing": 0.5,
    },
    {
        "id": "magazine_bw",
        "category": "高级简洁",
        "label": "黑白杂志感",
        "font_size": 44,
        "text_color": "#111111",
        "outline_color": "#FFFFFF",
        "outline_width": 2,
        "bold": False,
        "letter_spacing": 0.8,
        "background_enabled": True,
        "background_color": "#FFFFFF",
        "background_opacity": 78,
    },
    {
        "id": "cool_clean",
        "category": "高级简洁",
        "label": "冷淡留白风",
        "font_size": 42,
        "text_color": "#66E5FF",
        "outline_color": "#132238",
        "outline_width": 1,
        "bold": False,
        "background_enabled": False,
        "background_color": "#132238",
        "background_opacity": 20,
        "shadow_enabled": True,
        "shadow_color": "#132238",
        "shadow_opacity": 64,
        "shadow_offset": 2,
        "letter_spacing": 0.3,
    },
    {
        "id": "title_red_white",
        "category": "标题强调",
        "label": "红底白字",
        "font_size": 60,
        "text_color": "#FFFFFF",
        "outline_color": "#3B1010",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#FF4D4F",
        "background_opacity": 82,
    },
    {
        "id": "title_black_yellow",
        "category": "标题强调",
        "label": "黑底黄字",
        "font_size": 60,
        "text_color": "#FFE600",
        "outline_color": "#000000",
        "outline_width": 3,
        "background_enabled": True,
        "background_color": "#000000",
        "background_opacity": 85,
    },
    {
        "id": "title_gold_black",
        "category": "标题强调",
        "label": "金边压黑",
        "font_size": 58,
        "text_color": "#FFC64D",
        "outline_color": "#000000",
        "outline_width": 3,
        "background_enabled": False,
        "background_color": "#1A1A1A",
        "background_opacity": 78,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 74,
        "shadow_offset": 3,
        "letter_spacing": 0.6,
    },
    {
        "id": "title_purple",
        "category": "标题强调",
        "label": "紫粉冲击",
        "font_size": 58,
        "text_color": "#FFFFFF",
        "outline_color": "#2A1637",
        "outline_width": 3,
        "background_enabled": True,
        "background_color": "#40205A",
        "background_opacity": 78,
    },
    {
        "id": "fresh_mint",
        "category": "基础口播",
        "label": "薄荷清亮",
        "font_size": 46,
        "text_color": "#8AF5C6",
        "outline_color": "#102B1A",
        "outline_width": 3,
        "description": "适合清爽口播和知识解说。",
    },
    {
        "id": "peach_soft",
        "category": "基础口播",
        "label": "蜜桃柔粉",
        "font_size": 46,
        "text_color": "#FFD8E6",
        "outline_color": "#5C3140",
        "outline_width": 3,
        "description": "适合女性向和柔和生活内容。",
    },
    {
        "id": "sunset_teal",
        "category": "情绪剧情",
        "label": "暮色青灰",
        "font_size": 46,
        "text_color": "#DCEEFF",
        "outline_color": "#253445",
        "outline_width": 2,
        "bold": False,
        "shadow_enabled": True,
        "shadow_color": "#253445",
        "shadow_opacity": 60,
        "shadow_offset": 2,
        "letter_spacing": 0.4,
        "description": "适合纪实、回忆和轻电影感。",
    },
    {
        "id": "story_lilac",
        "category": "情绪剧情",
        "label": "淡紫回忆",
        "font_size": 46,
        "text_color": "#F4E8FF",
        "outline_color": "#40205A",
        "outline_width": 2,
        "bold": False,
        "background_enabled": True,
        "background_color": "#40205A",
        "background_opacity": 26,
        "letter_spacing": 0.5,
        "description": "适合温柔、回忆和女性叙事。",
    },
    {
        "id": "lemon_sale",
        "category": "带货种草",
        "label": "柠檬高能",
        "font_size": 56,
        "text_color": "#FCFF5A",
        "outline_color": "#000000",
        "outline_width": 4,
        "description": "适合促销点题和冲击式卖点。",
    },
    {
        "id": "coral_offer",
        "category": "带货种草",
        "label": "珊瑚推荐",
        "font_size": 52,
        "text_color": "#FFFFFF",
        "outline_color": "#A33131",
        "outline_width": 3,
        "background_enabled": True,
        "background_color": "#FF7A7A",
        "background_opacity": 72,
        "description": "适合推荐语、福利语和转化口播。",
    },
    {
        "id": "authority_black_gold",
        "category": "带货种草",
        "label": "黑金权威",
        "font_size": 52,
        "text_color": "#FFC64D",
        "outline_color": "#111111",
        "outline_width": 3,
        "bold": False,
        "shadow_enabled": True,
        "shadow_color": "#111111",
        "shadow_opacity": 72,
        "shadow_offset": 2,
        "letter_spacing": 0.6,
        "description": "适合高客单、信任感和专业感内容。",
    },
    {
        "id": "show_blue_card",
        "category": "综艺花字",
        "label": "蓝底白字",
        "font_size": 54,
        "text_color": "#FFFFFF",
        "outline_color": "#0D2A56",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#3E7BFF",
        "background_opacity": 78,
        "description": "适合轻综艺和信息提示。",
    },
    {
        "id": "show_purple_yellow",
        "category": "综艺花字",
        "label": "紫底黄字",
        "font_size": 56,
        "text_color": "#FFE95A",
        "outline_color": "#2A1637",
        "outline_width": 3,
        "background_enabled": True,
        "background_color": "#7A3FF2",
        "background_opacity": 76,
        "description": "适合夸张综艺感和情绪高点。",
    },
    {
        "id": "show_alert",
        "category": "综艺花字",
        "label": "红黄炸点",
        "font_size": 58,
        "text_color": "#FFE600",
        "outline_color": "#B10000",
        "outline_width": 4,
        "background_enabled": False,
        "shadow_enabled": True,
        "shadow_color": "#B10000",
        "shadow_opacity": 76,
        "shadow_offset": 2,
        "description": "适合重点词、吐槽点和爆点字幕。",
    },
    {
        "id": "minimal_gold",
        "category": "高级简洁",
        "label": "微金留白",
        "font_size": 42,
        "text_color": "#F4D28A",
        "outline_color": "#2A2418",
        "outline_width": 1,
        "bold": False,
        "shadow_enabled": True,
        "shadow_color": "#2A2418",
        "shadow_opacity": 55,
        "shadow_offset": 1,
        "letter_spacing": 0.6,
        "description": "适合高级感、访谈和纪录类视频。",
    },
    {
        "id": "minimal_darkpaper",
        "category": "高级简洁",
        "label": "黑底细白",
        "font_size": 40,
        "text_color": "#FFFFFF",
        "outline_color": "#1A1A1A",
        "outline_width": 1,
        "bold": False,
        "background_enabled": True,
        "background_color": "#111111",
        "background_opacity": 62,
        "letter_spacing": 0.5,
        "description": "适合冷静说明和信息型旁白。",
    },
    {
        "id": "title_orange_black",
        "category": "标题强调",
        "label": "橙底黑字",
        "font_size": 60,
        "text_color": "#111111",
        "outline_color": "#FFFFFF",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#FF9F43",
        "background_opacity": 82,
        "description": "适合结论句、促销句和醒目标题。",
    },
    {
        "id": "title_white_red",
        "category": "标题强调",
        "label": "白底红字",
        "font_size": 58,
        "text_color": "#D61E1E",
        "outline_color": "#FFFFFF",
        "outline_width": 2,
        "background_enabled": True,
        "background_color": "#FFFFFF",
        "background_opacity": 84,
        "description": "适合口号式强调和短促主标题。",
    },
]

_SUBTITLE_TEMPLATE_DEFAULTS = {
    "background_enabled": DEFAULT_SUBTITLE_BACKGROUND_ENABLED,
    "background_color": DEFAULT_SUBTITLE_BACKGROUND_COLOR,
    "background_opacity": DEFAULT_SUBTITLE_BACKGROUND_OPACITY,
    "bold": DEFAULT_SUBTITLE_BOLD,
    "shadow_enabled": DEFAULT_SUBTITLE_SHADOW_ENABLED,
    "shadow_color": DEFAULT_SUBTITLE_SHADOW_COLOR,
    "shadow_opacity": DEFAULT_SUBTITLE_SHADOW_OPACITY,
    "shadow_offset": DEFAULT_SUBTITLE_SHADOW_OFFSET,
    "letter_spacing": DEFAULT_SUBTITLE_LETTER_SPACING,
    "description": "",
}

_SUBTITLE_TEMPLATE_CATEGORY_PAIRS = [
    ("basic", "基础口播"),
    ("drama", "情绪剧情"),
    ("sale", "带货种草"),
    ("variety", "综艺花字"),
    ("minimal", "高级简洁"),
    ("title", "标题强调"),
]
SUBTITLE_TEMPLATE_CATEGORY_LABEL_BY_ID = {
    category_id: label for category_id, label in _SUBTITLE_TEMPLATE_CATEGORY_PAIRS
}
SUBTITLE_TEMPLATE_CATEGORY_ID_BY_LABEL = {
    label: category_id for category_id, label in _SUBTITLE_TEMPLATE_CATEGORY_PAIRS
}

_SUBTITLE_TEMPLATE_STRENGTH_PAIRS = [
    ("light", "轻量"),
    ("balanced", "标准"),
    ("strong", "强烈"),
    ("title", "标题"),
]
SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID = {
    strength_id: label for strength_id, label in _SUBTITLE_TEMPLATE_STRENGTH_PAIRS
}
SUBTITLE_TEMPLATE_STRENGTH_ID_BY_LABEL = {
    label: strength_id for strength_id, label in _SUBTITLE_TEMPLATE_STRENGTH_PAIRS
}
RECENT_SUBTITLE_TEMPLATE_LIMIT = 6


def _normalize_subtitle_template(template: dict[str, object]) -> dict[str, object]:
    merged = dict(_SUBTITLE_TEMPLATE_DEFAULTS)
    merged.update(template)
    raw_category = str(
        merged.get("category_label")
        or merged.get("category")
        or ""
    ).strip()
    category_id = str(merged.get("category_id") or "").strip()
    if not category_id:
        category_id = SUBTITLE_TEMPLATE_CATEGORY_ID_BY_LABEL.get(raw_category, "basic")
    raw_strength = str(merged.get("strength_label") or merged.get("strength") or "").strip()
    strength_id = str(merged.get("strength_id") or "").strip()
    if not strength_id:
        strength_id = SUBTITLE_TEMPLATE_STRENGTH_ID_BY_LABEL.get(raw_strength, "")
    if not strength_id:
        if category_id == "title":
            strength_id = "title"
        elif category_id in {"sale", "variety"}:
            strength_id = "strong"
        elif category_id == "minimal":
            strength_id = "light"
        else:
            strength_id = "balanced"
    strength_label = SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID.get(strength_id, raw_strength or "标准")
    category_label = SUBTITLE_TEMPLATE_CATEGORY_LABEL_BY_ID.get(category_id, raw_category or "未分类")
    merged["category_id"] = category_id
    merged["category_label"] = category_label
    merged["category"] = category_label
    merged["strength_id"] = strength_id
    merged["strength_label"] = strength_label
    return merged


SUBTITLE_STYLE_TEMPLATES = [_normalize_subtitle_template(template) for template in SUBTITLE_STYLE_TEMPLATES]

_SUBTITLE_TEMPLATE_PATCHES = {
    "classic_white": {
        "font_size": 50,
        "outline_width": 4,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 72,
        "shadow_offset": 2,
    },
    "cream_soft": {
        "bold": False,
        "letter_spacing": 0.4,
        "background_enabled": True,
        "background_color": "#4A2E1F",
        "background_opacity": 32,
        "shadow_enabled": True,
        "shadow_color": "#4A2E1F",
        "shadow_opacity": 48,
        "shadow_offset": 1,
    },
    "bright_yellow": {
        "font_size": 54,
        "outline_width": 5,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 78,
        "shadow_offset": 2,
    },
    "cyan_clean": {
        "shadow_enabled": True,
        "shadow_color": "#132238",
        "shadow_opacity": 72,
        "shadow_offset": 2,
        "letter_spacing": 0.3,
    },
    "fresh_mint": {
        "background_enabled": True,
        "background_color": "#102B1A",
        "background_opacity": 30,
        "shadow_enabled": True,
        "shadow_color": "#102B1A",
        "shadow_opacity": 62,
        "shadow_offset": 2,
    },
    "peach_soft": {
        "background_enabled": True,
        "background_color": "#5C3140",
        "background_opacity": 28,
        "shadow_enabled": True,
        "shadow_color": "#5C3140",
        "shadow_opacity": 58,
        "shadow_offset": 2,
    },
    "story_milktea": {
        "letter_spacing": 0.8,
        "shadow_enabled": True,
        "shadow_color": "#4A2E1F",
        "shadow_opacity": 56,
        "shadow_offset": 2,
    },
    "warm_orange": {
        "shadow_enabled": True,
        "shadow_color": "#3B1010",
        "shadow_opacity": 68,
        "shadow_offset": 2,
    },
    "movie_gray": {
        "letter_spacing": 0.7,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 52,
        "shadow_offset": 1,
    },
    "cool_green": {
        "bold": False,
        "shadow_enabled": True,
        "shadow_color": "#102B1A",
        "shadow_opacity": 64,
        "shadow_offset": 2,
    },
    "hot_yellow_black": {
        "font_size": 60,
        "outline_width": 5,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 84,
        "shadow_offset": 3,
    },
    "red_white_callout": {
        "background_enabled": True,
        "background_color": "#FF4D4F",
        "background_opacity": 82,
        "shadow_enabled": True,
        "shadow_color": "#7A0E0F",
        "shadow_opacity": 66,
        "shadow_offset": 2,
    },
    "luxury_gold": {
        "font_size": 54,
        "outline_width": 4,
        "shadow_opacity": 80,
        "shadow_offset": 3,
    },
    "tech_blue": {
        "background_enabled": True,
        "background_color": "#132238",
        "background_opacity": 34,
        "shadow_opacity": 78,
        "shadow_offset": 3,
    },
    "lemon_sale": {
        "font_size": 58,
        "outline_width": 5,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 82,
        "shadow_offset": 3,
    },
    "coral_offer": {
        "shadow_enabled": True,
        "shadow_color": "#A33131",
        "shadow_opacity": 60,
        "shadow_offset": 2,
    },
    "authority_black_gold": {
        "font_size": 56,
        "background_enabled": True,
        "background_color": "#111111",
        "background_opacity": 36,
        "shadow_opacity": 80,
        "shadow_offset": 3,
    },
    "variety_yellow_bar": {
        "outline_width": 3,
        "background_opacity": 88,
        "shadow_enabled": True,
        "shadow_color": "#6A4B00",
        "shadow_opacity": 56,
        "shadow_offset": 2,
    },
    "variety_pink_bar": {
        "outline_width": 3,
        "background_opacity": 82,
        "shadow_enabled": True,
        "shadow_color": "#5B236B",
        "shadow_opacity": 58,
        "shadow_offset": 2,
    },
    "variety_punch": {
        "font_size": 60,
        "shadow_enabled": True,
        "shadow_color": "#8A0D16",
        "shadow_opacity": 78,
        "shadow_offset": 3,
    },
    "variety_black_yellow": {
        "font_size": 58,
        "background_enabled": True,
        "background_color": "#111111",
        "background_opacity": 74,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 70,
        "shadow_offset": 2,
    },
    "show_blue_card": {
        "outline_width": 3,
        "shadow_enabled": True,
        "shadow_color": "#0D2A56",
        "shadow_opacity": 68,
        "shadow_offset": 2,
    },
    "show_purple_yellow": {
        "outline_width": 4,
        "shadow_enabled": True,
        "shadow_color": "#2A1637",
        "shadow_opacity": 76,
        "shadow_offset": 3,
    },
    "show_alert": {
        "font_size": 60,
        "shadow_opacity": 82,
        "shadow_offset": 3,
    },
    "minimal_white": {
        "font_size": 44,
        "letter_spacing": 0.6,
        "shadow_opacity": 74,
        "shadow_offset": 3,
    },
    "light_gray": {
        "letter_spacing": 1.0,
        "shadow_opacity": 70,
        "shadow_offset": 2,
    },
    "magazine_bw": {
        "outline_width": 3,
        "letter_spacing": 1.0,
    },
    "cool_clean": {
        "letter_spacing": 0.6,
        "shadow_opacity": 72,
        "shadow_offset": 3,
    },
    "minimal_gold": {
        "outline_width": 2,
        "shadow_opacity": 66,
        "shadow_offset": 2,
    },
    "minimal_darkpaper": {
        "background_opacity": 72,
        "letter_spacing": 0.8,
    },
    "title_red_white": {
        "shadow_enabled": True,
        "shadow_color": "#7A0E0F",
        "shadow_opacity": 60,
        "shadow_offset": 2,
    },
    "title_black_yellow": {
        "outline_width": 4,
        "shadow_enabled": True,
        "shadow_color": "#000000",
        "shadow_opacity": 70,
        "shadow_offset": 2,
    },
    "title_gold_black": {
        "font_size": 60,
        "outline_width": 4,
        "shadow_opacity": 82,
        "shadow_offset": 4,
    },
    "title_purple": {
        "shadow_enabled": True,
        "shadow_color": "#2A1637",
        "shadow_opacity": 68,
        "shadow_offset": 2,
    },
    "title_orange_black": {
        "shadow_enabled": True,
        "shadow_color": "#8A480D",
        "shadow_opacity": 62,
        "shadow_offset": 2,
    },
    "title_white_red": {
        "outline_width": 3,
        "shadow_enabled": True,
        "shadow_color": "#9B1B1B",
        "shadow_opacity": 58,
        "shadow_offset": 2,
    },
}

for _template in SUBTITLE_STYLE_TEMPLATES:
    _template.update(_SUBTITLE_TEMPLATE_PATCHES.get(str(_template["id"]), {}))

for _template in SUBTITLE_STYLE_TEMPLATES:
    _strength_id = str(_template.get("strength_id", "")).strip() or "balanced"
    _template["strength_label"] = SUBTITLE_TEMPLATE_STRENGTH_LABEL_BY_ID.get(_strength_id, "标准")


def _normalize_color_code(value: object) -> str:
    text = str(value or "").strip().upper()
    if len(text) != 7 or not text.startswith("#"):
        return ""
    if not all(char in "0123456789ABCDEF" for char in text[1:]):
        return ""
    return text


def _extend_color_options_with_templates(
    options: list[tuple[str, str]],
    *,
    template_key: str,
) -> list[tuple[str, str]]:
    merged = list(options)
    existing = {_normalize_color_code(value) for _label, value in merged}
    existing.discard("")

    for template in SUBTITLE_STYLE_TEMPLATES:
        color = _normalize_color_code(template.get(template_key))
        if not color or color in existing:
            continue
        merged.append((f"模板色 {color}", color))
        existing.add(color)
    return merged


SUBTITLE_TEXT_COLOR_OPTIONS = _extend_color_options_with_templates(
    SUBTITLE_TEXT_COLOR_OPTIONS,
    template_key="text_color",
)
SUBTITLE_OUTLINE_COLOR_OPTIONS = _extend_color_options_with_templates(
    SUBTITLE_OUTLINE_COLOR_OPTIONS,
    template_key="outline_color",
)
SUBTITLE_BACKGROUND_COLOR_OPTIONS = _extend_color_options_with_templates(
    SUBTITLE_BACKGROUND_COLOR_OPTIONS,
    template_key="background_color",
)
SUBTITLE_SHADOW_COLOR_OPTIONS = _extend_color_options_with_templates(
    list(SUBTITLE_OUTLINE_COLOR_OPTIONS),
    template_key="shadow_color",
)

SUBTITLE_TEMPLATE_CATEGORIES = [
    (category_id, label)
    for category_id, label in _SUBTITLE_TEMPLATE_CATEGORY_PAIRS
    if any(str(template["category_id"]) == category_id for template in SUBTITLE_STYLE_TEMPLATES)
]
SUBTITLE_TEMPLATE_CATEGORY_OPTIONS = [("全部模板", "all")] + [
    (label, category_id) for category_id, label in SUBTITLE_TEMPLATE_CATEGORIES
]

SUBTITLE_TEMPLATE_OPTIONS = [("自定义", DEFAULT_SUBTITLE_TEMPLATE_ID)] + [
    (f"[{template['category_label']}] {template['label']}", template["id"]) for template in SUBTITLE_STYLE_TEMPLATES
]
SUBTITLE_TEMPLATE_MAP = {template["id"]: template for template in SUBTITLE_STYLE_TEMPLATES}
SUBTITLE_TEMPLATE_STRENGTH_OPTIONS = [("全部强度", "all")] + [
    (label, strength_id)
    for strength_id, label in _SUBTITLE_TEMPLATE_STRENGTH_PAIRS
    if any(str(template["strength_id"]) == strength_id for template in SUBTITLE_STYLE_TEMPLATES)
]

STICKER_ANIMATION_OPTIONS = [
    ("无动效", "none"),
    ("淡入", "fade"),
    ("上浮入场", "slideup"),
]
