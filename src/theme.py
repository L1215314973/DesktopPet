# 主题系统 - 从 theme.json 读取配置生成 QSS 样式表

import os
import json
from config import DATA_DIR, PROJECT_ROOT


# 默认主题（清新浅绿色）
DEFAULT_THEME = {
    "name": "清新浅绿",

    # 全局
    "font_family": "Microsoft YaHei",
    "font_size": "13px",

    # 右键菜单
    "menu_bg": "#F0FFF0",
    "menu_border": "#90C695",
    "menu_text": "#4A6B4A",
    "menu_hover_bg": "#D4EDDA",
    "menu_hover_text": "#2D5A2D",
    "menu_separator": "#C8E6C9",
    "menu_radius": "8px",
    "menu_padding": "4px",

    # 对话框/弹窗
    "dialog_bg": "#F5FFF5",
    "dialog_border": "#A5D6A7",
    "dialog_title_bg": "#D4EDDA",
    "dialog_title_text": "#4A6B4A",
    "dialog_radius": "10px",

    # 输入框
    "input_bg": "#FFFFFF",
    "input_border": "#C8E6C9",
    "input_focus_border": "#81C784",
    "input_radius": "6px",

    # 按钮
    "btn_bg": "#81C784",
    "btn_text": "#FFFFFF",
    "btn_hover_bg": "#66BB6A",
    "btn_radius": "6px",

    # 次要按钮
    "btn_secondary_bg": "#F0F0F0",
    "btn_secondary_text": "#666666",
    "btn_secondary_hover_bg": "#E0E0E0",

    # 列表
    "list_bg": "#FFFFFF",
    "list_item_hover": "#F1F8E9",
    "list_item_selected": "#D4EDDA",

    # 滚动条
    "scrollbar_bg": "#F0FFF0",
    "scrollbar_handle": "#C8E6C9",
    "scrollbar_handle_hover": "#81C784",

    # 记事本
    "notepad_bg": "#F5FFF5",
    "notepad_text": "#4A6B4A",
    "notepad_bg_image": "",

    # 聊天窗口
    "chat_bg": "#FFFFFF",
    "chat_text_user": "#388E3C",
    "chat_text_pet": "#689F38",
    "chat_bg_image": "",

    # 待办窗口
    "reminder_bg": "#FFFFFF",
    "reminder_bg_image": "",

    # Tab/标签页
    "tab_bg": "#FFF0F5",
    "tab_selected_bg": "#FFFFFF",
    "tab_border": "#FFD1DC",

    # 状态栏/信息栏
    "info_bg": "#FFF5F9",
    "info_text": "#999999",
}


def load_theme():
    """加载主题配置"""
    theme_file = os.path.join(DATA_DIR, "theme.json")
    if os.path.exists(theme_file):
        try:
            with open(theme_file, 'r', encoding='utf-8') as f:
                user_theme = json.load(f)
            # 合并用户配置和默认值
            theme = DEFAULT_THEME.copy()
            theme.update(user_theme)
        except Exception:
            theme = DEFAULT_THEME.copy()
    else:
        theme = DEFAULT_THEME.copy()

    # 自动检测 backgrounds 目录下的图片
    bg_dir = os.path.join(DATA_DIR, "backgrounds")
    if os.path.isdir(bg_dir):
        auto_map = {
            "notepad_bg": "notepad_bg_image",
            "chat_bg": "chat_bg_image",
            "reminder_bg": "reminder_bg_image",
        }
        for filename in os.listdir(bg_dir):
            for prefix, key in auto_map.items():
                if filename.startswith(prefix) and not theme.get(key):
                    theme[key] = os.path.join(bg_dir, filename)

    return theme


def save_default_theme():
    """保存默认主题到文件（方便用户修改）"""
    theme_file = os.path.join(DATA_DIR, "theme.json")
    os.makedirs(os.path.dirname(theme_file), exist_ok=True)
    if not os.path.exists(theme_file):
        with open(theme_file, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_THEME, f, ensure_ascii=False, indent=2)


def generate_qss(theme):
    """根据主题配置生成 QSS 样式表"""
    t = theme

    # 记事本背景样式
    notepad_edit_style = f"background-color: {t['notepad_bg']}; color: {t['notepad_text']};"
    notepad_img = _resolve_path(t.get("notepad_bg_image", ""))
    if notepad_img:
        notepad_edit_style += f" background-image: url({notepad_img});"

    qss = f"""
    /* ========== 右键菜单 ========== */
    QMenu {{
        background-color: {t['menu_bg']};
        border: 1px solid {t['menu_border']};
        border-radius: {t['menu_radius']};
        padding: {t['menu_padding']};
        color: {t['menu_text']};
    }}
    QMenu::item {{
        padding: 8px 28px 8px 14px;
        border-radius: 4px;
        margin: 2px 4px;
    }}
    QMenu::item:selected {{
        background-color: {t['menu_hover_bg']};
        color: {t['menu_hover_text']};
    }}
    QMenu::separator {{
        height: 1px;
        background: {t['menu_separator']};
        margin: 4px 8px;
    }}

    /* ========== 对话框 ========== */
    QDialog {{
        background-color: {t['dialog_bg']};
        border: 1px solid {t['dialog_border']};
        border-radius: {t['dialog_radius']};
    }}

    /* ========== 输入框 ========== */
    QLineEdit {{
        background-color: {t['input_bg']};
        border: 1px solid {t['input_border']};
        border-radius: {t['input_radius']};
        padding: 4px 6px;
    }}
    QLineEdit:focus {{
        border: 1px solid {t['input_focus_border']};
    }}
    QTextEdit {{
        background-color: {t['input_bg']};
        border: 1px solid {t['input_border']};
        border-radius: {t['input_radius']};
        padding: 4px;
    }}

    /* ========== 按钮 ========== */
    QPushButton {{
        background-color: {t['btn_bg']};
        color: {t['btn_text']};
        border: none;
        border-radius: {t['btn_radius']};
        padding: 6px 16px;
    }}
    QPushButton:hover {{
        background-color: {t['btn_hover_bg']};
    }}

    /* ========== 列表 ========== */
    QListWidget {{
        background-color: {t['list_bg']};
        border: 1px solid {t['input_border']};
        border-radius: {t['input_radius']};
    }}
    QListWidget::item {{
        padding: 6px 8px;
    }}
    QListWidget::item:hover {{
        background-color: {t['list_item_hover']};
    }}
    QListWidget::item:selected {{
        background-color: {t['list_item_selected']};
    }}

    /* ========== 滚动条 ========== */
    QScrollBar:vertical {{
        background: {t['scrollbar_bg']};
        width: 8px;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {t['scrollbar_handle']};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {t['scrollbar_handle_hover']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    /* ========== 下拉框 ========== */
    QComboBox {{
        background-color: {t['input_bg']};
        border: 1px solid {t['input_border']};
        border-radius: {t['input_radius']};
        padding: 4px 6px;
    }}
    QComboBox:hover {{
        border: 1px solid {t['input_focus_border']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {t['menu_bg']};
        border: 1px solid {t['menu_border']};
        selection-background-color: {t['menu_hover_bg']};
    }}

    /* ========== 复选框 ========== */
    QCheckBox {{
        spacing: 6px;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border: 2px solid {t['input_border']};
        border-radius: 4px;
        background: {t['input_bg']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {t['btn_bg']};
        border-color: {t['btn_bg']};
    }}

    /* ========== 滑块 ========== */
    QSlider::groove:horizontal {{
        height: 6px;
        background: {t['input_border']};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {t['btn_bg']};
        width: 16px;
        height: 16px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {t['btn_hover_bg']};
    }}
    QSlider::sub-page:horizontal {{
        background: {t['btn_bg']};
        border-radius: 3px;
    }}

    /* ========== 记事本编辑区 ========== */
    Notepad QTextEdit {{
        {notepad_edit_style}
        border: none;
        padding: 10px;
        selection-background-color: {t['menu_hover_bg']};
    }}
    """

    return qss


def apply_theme(app):
    """应用主题到整个应用"""
    save_default_theme()  # 确保 theme.json 存在
    theme = load_theme()
    qss = generate_qss(theme)
    app.setStyleSheet(qss)
    return theme


def _resolve_path(path):
    """将相对路径解析为基于项目根目录的绝对路径"""
    if not path:
        return ""
    if os.path.isabs(path):
        return path if os.path.exists(path) else ""
    abs_path = os.path.join(PROJECT_ROOT, path)
    return abs_path if os.path.exists(abs_path) else ""


def set_background_image(widget, image_path, opacity=0.15):
    """为窗口设置半透明背景图，并让子控件背景透明

    Args:
        widget: QWidget/QDialog
        image_path: 图片路径（相对或绝对路径，支持 png，建议带透明通道）
        opacity: 背景图透明度 0.0~1.0，默认 0.15
    """
    resolved = _resolve_path(image_path)
    if not resolved:
        return

    from PyQt5.QtGui import QPixmap, QPainter
    from PyQt5.QtWidgets import QTextEdit, QListWidget, QLineEdit, QLabel, QPushButton

    pixmap = QPixmap(resolved)
    if pixmap.isNull():
        return

    # 保存原始 paintEvent
    original_paint = widget.paintEvent
    bg_opacity = opacity
    bg_pixmap = pixmap

    def new_paint(event):
        painter = QPainter(widget)
        painter.setOpacity(bg_opacity)
        painter.drawPixmap(0, 0, widget.width(), widget.height(), bg_pixmap)
        painter.end()
        original_paint(event)

    widget.paintEvent = new_paint

    # 让子控件背景透明（白色板子变透明，透出底图）
    transparent_style = "background: transparent; border: none;"
    opaque_style = "background: rgba(255,255,255,200);"  # 半透明白，保留可读性

    for child in widget.findChildren((QTextEdit, QListWidget)):
        child.setStyleSheet(opaque_style)

    for child in widget.findChildren(QLineEdit):
        child.setStyleSheet("background: rgba(255,255,255,230); border: 1px solid rgba(0,0,0,30); border-radius: 4px; padding: 4px 6px;")
