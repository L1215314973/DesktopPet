# 设置界面

import json
import os
import sys
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                              QLineEdit, QSlider, QComboBox, QPushButton,
                              QGroupBox, QFormLayout, QCheckBox,
                              QScrollArea, QWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFontDatabase, QKeySequence
from config import DATA_DIR, PROJECT_ROOT


class _NoCopyLineEdit(QLineEdit):
    """禁止复制/剪切的输入框，用于 API Key 等敏感信息"""
    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Copy) or event.matches(QKeySequence.Cut):
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        pass  # 阻止右键菜单（含复制/粘贴/剪切等）

APP_NAME = "DesktopPet"
REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


class SettingsDialog(QDialog):
    """设置对话框"""

    def __init__(self, parent=None, config_file=None):
        super().__init__(parent)
        self.config_file = config_file or os.path.join(DATA_DIR, "settings.json")
        self.settings = self.load_settings()

        self.setWindowTitle("设置")
        self.resize(420, 550)
        self.setMinimumSize(350, 400)
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        # 内容布局
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)

        # AI设置组
        ai_group = QGroupBox("AI聊天设置")
        ai_layout = QFormLayout()

        # AI模型选择
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["deepseek", "groq", "mimo", "github"])
        self.provider_combo.setCurrentText(self.settings.get("ai_provider", "deepseek"))
        ai_layout.addRow("AI模型:", self.provider_combo)

        # API Key 输入（加密存储）
        from src.crypto_utils import load_api_keys
        stored_keys = load_api_keys()
        self.api_key_input = _NoCopyLineEdit()
        current_provider = self.provider_combo.currentText()
        self.api_key_input.setText(stored_keys.get(current_provider, ""))
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setPlaceholderText("输入API Key（自动加密保存）")
        ai_layout.addRow("API Key:", self.api_key_input)

        # 切换模型时更新 Key 输入框
        self.provider_combo.currentTextChanged.connect(self._on_provider_changed)

        ai_group.setLayout(ai_layout)
        content_layout.addWidget(ai_group)

        # 显示设置组
        display_group = QGroupBox("显示设置")
        display_layout = QFormLayout()

        # 桌宠大小
        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(50, 200)
        self.size_slider.setValue(self.settings.get("pet_size", 100))
        self.size_label = QLabel(f"{self.size_slider.value()}%")
        size_layout = QHBoxLayout()
        size_layout.addWidget(self.size_slider)
        size_layout.addWidget(self.size_label)
        self.size_slider.valueChanged.connect(lambda v: self.size_label.setText(f"{v}%"))
        display_layout.addRow("桌宠大小:", size_layout)

        # 角色选择
        self.char_combo = QComboBox()
        current_char = ""
        p = self.parent()
        if p and hasattr(p, 'get_current_character'):
            current_char = p.get_current_character()
        if p and hasattr(p, 'get_available_anim_characters') and hasattr(p, 'get_anim_character_display_name'):
            for char_name in p.get_available_anim_characters():
                display = p.get_anim_character_display_name(char_name)
                self.char_combo.addItem(display, char_name)
        idx = self.char_combo.findData(current_char)
        if idx >= 0:
            self.char_combo.setCurrentIndex(idx)
        display_layout.addRow("角色:", self.char_combo)

        # 字体选择（扫描 assets/fonts/ 目录）
        self.font_combo = QComboBox()
        self._load_font_list()
        display_layout.addRow("字体:", self.font_combo)

        # 字体大小
        self.font_size_combo = QComboBox()
        sizes = ["9", "10", "11", "12", "14", "16", "18", "20", "24"]
        self.font_size_combo.addItems(sizes)
        self.font_size_combo.setCurrentText(str(self.settings.get("font_size", 11)))
        display_layout.addRow("字号:", self.font_size_combo)

        # 开机自启
        self.auto_start_check = QCheckBox("开机自动启动")
        self.auto_start_check.setChecked(self.settings.get("auto_start", False))
        display_layout.addRow(self.auto_start_check)

        display_group.setLayout(display_layout)
        content_layout.addWidget(display_group)

        # 文件设置组
        file_group = QGroupBox("文件设置")
        file_layout = QFormLayout()

        # 笔记保存路径
        self.notes_dir_input = QLineEdit()
        self.notes_dir_input.setText(self.settings.get("notes_dir", os.path.join(DATA_DIR, "notes")))
        notes_dir_layout = QHBoxLayout()
        notes_dir_layout.addWidget(self.notes_dir_input)
        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self.browse_notes_dir)
        notes_dir_layout.addWidget(browse_btn)
        file_layout.addRow("笔记保存路径:", notes_dir_layout)

        file_group.setLayout(file_layout)
        content_layout.addWidget(file_group)

        # 按钮
        button_layout = QHBoxLayout()
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_and_close)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        content_layout.addLayout(button_layout)

        # 包裹到滚动区域
        container = QWidget()
        container.setLayout(content_layout)

        scroll = QScrollArea()
        scroll.setWidget(container)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def load_settings(self):
        """加载设置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _load_font_list(self):
        """扫描 assets/fonts/ 加载字体列表（显示文件名）"""
        fonts_dir = os.path.join(PROJECT_ROOT, "assets", "fonts")
        current_font = self.settings.get("font_family", "")

        # 添加默认选项
        self.font_combo.addItem("默认", "Microsoft YaHei")

        # 扫描本地字体文件
        if os.path.isdir(fonts_dir):
            for filename in sorted(os.listdir(fonts_dir)):
                if filename.lower().endswith(('.ttf', '.otf')):
                    filepath = os.path.join(fonts_dir, filename)
                    font_id = QFontDatabase.addApplicationFont(filepath)
                    if font_id >= 0:
                        # 显示名用文件名（去掉扩展名）
                        display_name = os.path.splitext(filename)[0]
                        # 实际字体名从文件中读取
                        families = QFontDatabase.applicationFontFamilies(font_id)
                        family = families[0] if families else display_name
                        self.font_combo.addItem(display_name, family)

        # 选中当前字体
        if current_font:
            idx = self.font_combo.findData(current_font)
            if idx >= 0:
                self.font_combo.setCurrentIndex(idx)

    def _on_provider_changed(self, provider):
        """切换AI模型时更新Key输入框"""
        from src.crypto_utils import load_api_keys
        stored_keys = load_api_keys()
        self.api_key_input.setText(stored_keys.get(provider, ""))

    def save_settings(self):
        """保存设置"""
        settings = self.load_settings()
        settings.update({
            "ai_provider": self.provider_combo.currentText(),
            "pet_size": self.size_slider.value(),
            "character": self.char_combo.currentData(),
            "font_family": self.font_combo.currentData(),
            "font_size": int(self.font_size_combo.currentText()),
            "auto_start": self.auto_start_check.isChecked(),
            "notes_dir": self.notes_dir_input.text()
        })

        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

        # 加密保存 API Key
        from src.crypto_utils import load_api_keys, save_api_keys
        stored_keys = load_api_keys()
        provider = self.provider_combo.currentText()
        api_key = self.api_key_input.text().strip()
        if api_key:
            stored_keys[provider] = api_key
        elif provider in stored_keys:
            del stored_keys[provider]
        save_api_keys(stored_keys)

        return settings

    def browse_notes_dir(self):
        """浏览选择笔记保存目录"""
        from PyQt5.QtWidgets import QFileDialog
        dir_path = QFileDialog.getExistingDirectory(self, "选择笔记保存目录")
        if dir_path:
            self.notes_dir_input.setText(dir_path)

    def save_and_close(self):
        """保存并关闭"""
        self.settings = self.save_settings()
        self._apply_auto_start(self.auto_start_check.isChecked())
        self.accept()

    def get_settings(self):
        """获取设置"""
        return self.settings

    def _apply_auto_start(self, enabled):
        """设置或取消开机自启"""
        try:
            import winreg
            if enabled:
                # 获取启动命令
                main_py = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
                python_exe = sys.executable
                cmd = f'"{python_exe}" "{main_py}"'
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_SET_VALUE)
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
                winreg.CloseKey(key)
            else:
                try:
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_SET_VALUE)
                    winreg.DeleteValue(key, APP_NAME)
                    winreg.CloseKey(key)
                except FileNotFoundError:
                    pass
        except Exception as e:
            print(f"[Settings] 开机自启设置失败: {e}")
