# 记事本功能（简化版）

import json
import os
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QTextEdit, QMenu,
                              QAction, QInputDialog, QMessageBox,
                              QFileDialog, QDialog,
                              QFormLayout, QHBoxLayout,
                              QPushButton, QSpinBox,
                              QDateTimeEdit)
from PyQt5.QtCore import Qt, QTimer, QDateTime, pyqtSignal
from PyQt5.QtGui import QFont
from config import DATA_DIR


class Notepad(QWidget):
    """记事本窗口"""

    reminder_set = pyqtSignal(str, int)  # 提醒信号（内容，提前分钟数）

    def __init__(self, parent=None, config_file=None):
        super().__init__(parent)
        self.config_file = config_file or os.path.join(DATA_DIR, "settings.json")
        self.current_file = None
        self.notes_dir = self.load_notes_dir()

        # 创建目录
        os.makedirs(self.notes_dir, exist_ok=True)

        # 设置窗口属性
        self.setWindowTitle("记事本")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.resize(350, 450)

        self.init_ui()
        self.load_background_theme()
        self.load_last_note()

        # 第一次打开没有文件，询问笔记名称
        if not self.current_file:
            self._ask_and_create_note("新建笔记", "请输入笔记名称：")

    def load_notes_dir(self):
        """加载笔记保存目录"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    return settings.get("notes_dir", os.path.join(DATA_DIR, "notes"))
            except Exception:
                pass
        return os.path.join(DATA_DIR, "notes")

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        # 文本编辑区
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("在这里输入内容...")
        self.text_edit.setContextMenuPolicy(Qt.CustomContextMenu)
        self.text_edit.customContextMenuRequested.connect(self.show_context_menu)
        self.text_edit.textChanged.connect(self.auto_save)

        layout.addWidget(self.text_edit)
        self.setLayout(layout)

    def load_background_theme(self):
        """加载背景主题"""
        try:
            from src.theme import load_theme, set_background_image
            theme = load_theme()
            bg_image = theme.get("notepad_bg_image", "")
            if bg_image:
                set_background_image(self, bg_image, opacity=0.6)
        except Exception:
            pass

    def show_context_menu(self, pos):
        """显示右键菜单"""
        menu = QMenu(self)

        # 检查是否有选中的文本
        cursor = self.text_edit.textCursor()
        if cursor.hasSelection():
            selected_text = cursor.selectedText()

            # 设为提醒
            set_reminder_action = QAction("设为提醒", self)
            set_reminder_action.triggered.connect(lambda: self.set_reminder(selected_text))
            menu.addAction(set_reminder_action)
            menu.addSeparator()

        # 新建笔记
        new_action = QAction("新建笔记", self)
        new_action.triggered.connect(self.new_note)
        menu.addAction(new_action)

        # 保存笔记
        save_action = QAction("保存", self)
        save_action.triggered.connect(self.save_note)
        menu.addAction(save_action)

        # 另存为
        save_as_action = QAction("另存为...", self)
        save_as_action.triggered.connect(self.save_as)
        menu.addAction(save_as_action)

        # 打开其他笔记
        open_action = QAction("打开其他笔记", self)
        open_action.triggered.connect(self.open_other_note)
        menu.addAction(open_action)

        menu.addSeparator()

        # 导出
        export_action = QAction("导出TXT", self)
        export_action.triggered.connect(self.export_note)
        menu.addAction(export_action)

        menu.addSeparator()

        # 复制粘贴
        copy_action = QAction("复制", self)
        copy_action.triggered.connect(self.text_edit.copy)
        menu.addAction(copy_action)

        paste_action = QAction("粘贴", self)
        paste_action.triggered.connect(self.text_edit.paste)
        menu.addAction(paste_action)

        menu.exec_(self.text_edit.mapToGlobal(pos))

    def set_reminder(self, text):
        """设置提醒"""
        dialog = QDialog(self)
        dialog.setWindowTitle("设置提醒")
        dialog.setFixedSize(320, 180)

        layout = QFormLayout()

        # 日期时间选择（默认当前时间）
        datetime_edit = QDateTimeEdit()
        datetime_edit.setDateTime(QDateTime.currentDateTime())
        datetime_edit.setDisplayFormat("yyyy-MM-dd HH:mm")
        datetime_edit.setCalendarPopup(True)
        layout.addRow("提醒时间:", datetime_edit)

        # 提前提醒分钟数
        advance_spin = QSpinBox()
        advance_spin.setRange(0, 120)
        advance_spin.setValue(5)
        advance_spin.setSuffix(" 分钟")
        layout.addRow("提前:", advance_spin)

        # 按钮
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(dialog.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)

        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addRow(btn_layout)

        dialog.setLayout(layout)

        if dialog.exec_():
            reminder_datetime = datetime_edit.dateTime().toString("yyyy-MM-dd HH:mm")
            advance = advance_spin.value()
            content = text[:50]

            self.save_reminder(content, reminder_datetime, advance)
            QMessageBox.information(self, "提醒已设置",
                                    f"将在 {reminder_datetime} 前 {advance} 分钟提醒你")

    def save_reminder(self, content, datetime_str, advance):
        """保存提醒到文件"""
        reminder_file = os.path.join(DATA_DIR, "reminders.json")
        reminders = []

        if os.path.exists(reminder_file):
            try:
                with open(reminder_file, 'r', encoding='utf-8') as f:
                    reminders = json.load(f)
            except Exception:
                pass

        parts = datetime_str.split(" ")
        date_str = parts[0] if len(parts) > 1 else datetime.now().strftime("%Y-%m-%d")
        time_str = parts[1] if len(parts) > 1 else datetime_str

        reminders.append({
            "content": content,
            "datetime": datetime_str,
            "time": time_str,
            "advance": advance,
            "date": date_str,
            "created": datetime.now().isoformat(),
            "triggered": False
        })

        os.makedirs(os.path.dirname(reminder_file), exist_ok=True)
        with open(reminder_file, 'w', encoding='utf-8') as f:
            json.dump(reminders, f, ensure_ascii=False, indent=2)

    def load_last_note(self):
        """加载上次打开的笔记"""
        last_note_file = os.path.join(DATA_DIR, "last_note.txt")
        if os.path.exists(last_note_file):
            try:
                with open(last_note_file, 'r', encoding='utf-8') as f:
                    filepath = f.read().strip()
                    if os.path.exists(filepath):
                        with open(filepath, 'r', encoding='utf-8') as nf:
                            self.text_edit.blockSignals(True)
                            self.text_edit.setPlainText(nf.read())
                            self.text_edit.blockSignals(False)
                            self.current_file = filepath
                        return
            except Exception:
                pass

    def save_last_note_path(self):
        """保存当前笔记路径"""
        if self.current_file:
            last_note_file = os.path.join(DATA_DIR, "last_note.txt")
            os.makedirs(os.path.dirname(last_note_file), exist_ok=True)
            with open(last_note_file, 'w', encoding='utf-8') as f:
                f.write(self.current_file)

    def _ask_and_create_note(self, title, label):
        """询问笔记名称并创建文件"""
        name, ok = QInputDialog.getText(self, title, label)
        if ok and name.strip():
            name = name.strip()
            if not name.endswith(".txt"):
                name += ".txt"
            self.current_file = os.path.join(self.notes_dir, name)
            self.text_edit.clear()
            self.save_last_note_path()
        elif not self.current_file:
            # 取消且没有旧文件，给一个默认名
            self.current_file = os.path.join(self.notes_dir, "笔记.txt")
            self.save_last_note_path()

    def new_note(self):
        """新建笔记（询问名称）"""
        # 先保存当前内容
        self.auto_save()
        # 询问新笔记名称
        self._ask_and_create_note("新建笔记", "请输入新笔记名称：")

    def save_note(self):
        """保存笔记"""
        if not self.current_file:
            self.save_as()
            return

        content = self.text_edit.toPlainText()
        try:
            with open(self.current_file, 'w', encoding='utf-8') as f:
                f.write(content)
            self.save_last_note_path()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存失败: {e}")

    def save_as(self):
        """另存为"""
        filepath, _ = QFileDialog.getSaveFileName(
            self, "保存笔记",
            os.path.join(self.notes_dir, "笔记.txt"),
            "文本文件 (*.txt)"
        )

        if filepath:
            self.current_file = filepath
            self.save_note()

    def open_other_note(self):
        """打开其他笔记（先打开笔记文件夹，也可浏览其他位置）"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "打开笔记",
            self.notes_dir,  # 默认打开笔记保存文件夹
            "文本文件 (*.txt)"
        )

        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    self.text_edit.blockSignals(True)
                    self.text_edit.setPlainText(f.read())
                    self.text_edit.blockSignals(False)
                    self.current_file = filepath
                    self.save_last_note_path()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"打开失败: {e}")

    def auto_save(self):
        """自动保存"""
        if self.current_file:
            content = self.text_edit.toPlainText()
            try:
                with open(self.current_file, 'w', encoding='utf-8') as f:
                    f.write(content)
            except Exception:
                pass

    def export_note(self):
        """导出笔记"""
        content = self.text_edit.toPlainText()
        if not content:
            QMessageBox.warning(self, "提示", "没有内容可导出")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self, "导出笔记",
            "笔记.txt",
            "文本文件 (*.txt)"
        )

        if filepath:
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                QMessageBox.information(self, "导出成功", f"已导出到: {filepath}")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"导出失败: {e}")

    def closeEvent(self, event):
        """关闭时自动保存"""
        if not self.current_file:
            self.current_file = os.path.join(self.notes_dir, "笔记.txt")
        self.auto_save()
        self.save_last_note_path()
        event.accept()
