# 提醒气泡组件

import json
import os
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                              QDialog, QListWidget, QListWidgetItem, QMessageBox,
                              QInputDialog, QMenu, QTextEdit)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QFont, QPainterPath, QPen
from config import DATA_DIR


class ReminderListDialog(QDialog):
    """提醒列表管理对话框"""

    def __init__(self, reminder_file=None, parent=None):
        super().__init__(parent)
        self.reminder_file = reminder_file or os.path.join(DATA_DIR, "reminders.json")
        self.setWindowTitle("待办")
        self.resize(350, 400)
        self.setMinimumSize(280, 300)
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.init_ui()
        self.load_reminders()
        self._load_background()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)

        # 标题
        title = QLabel("待办提醒")
        title.setFont(QFont("Microsoft YaHei", 14))
        layout.addWidget(title)

        # 提醒列表
        self.list_widget = QListWidget()
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self.show_list_menu)
        layout.addWidget(self.list_widget)

        # 按钮区域
        btn_layout = QHBoxLayout()

        add_btn = QPushButton("新建提醒")
        add_btn.clicked.connect(self.add_simple_reminder)
        btn_layout.addWidget(add_btn)

        delete_btn = QPushButton("删除选中")
        delete_btn.clicked.connect(self.delete_selected)
        btn_layout.addWidget(delete_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def show_list_menu(self, pos):
        """列表右键菜单"""
        if not self.list_widget.currentItem():
            return
        menu = QMenu(self)
        delete_action = QAction("删除选中", self)
        delete_action.triggered.connect(self.delete_selected)
        menu.addAction(delete_action)
        menu.exec_(self.list_widget.mapToGlobal(pos))

    def add_simple_reminder(self):
        """新建简单提醒（无时间，纯待办）"""
        dialog = QDialog(self)
        dialog.setWindowTitle("新建提醒")
        dialog.setMinimumSize(280, 200)
        layout = QVBoxLayout()
        text_edit = QTextEdit()
        text_edit.setPlaceholderText("输入提醒内容（支持粘贴多行）...")
        layout.addWidget(text_edit)
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        dialog.setLayout(layout)

        if dialog.exec_() and text_edit.toPlainText().strip():
            reminders = []
            if os.path.exists(self.reminder_file):
                try:
                    with open(self.reminder_file, 'r', encoding='utf-8') as f:
                        reminders = json.load(f)
                except Exception:
                    pass

            reminders.append({
                "content": text_edit.toPlainText().strip(),
                "datetime": "",
                "time": "",
                "advance": 0,
                "date": "",
                "created": datetime.now().isoformat(),
                "triggered": False
            })

            os.makedirs(os.path.dirname(self.reminder_file), exist_ok=True)
            with open(self.reminder_file, 'w', encoding='utf-8') as f:
                json.dump(reminders, f, ensure_ascii=False, indent=2)

            self.list_widget.clear()
            self.load_reminders()

    def _load_background(self):
        """加载背景图"""
        try:
            from src.theme import load_theme, set_background_image
            theme = load_theme()
            bg_image = theme.get("reminder_bg_image", "")
            if bg_image:
                set_background_image(self, bg_image, opacity=0.60)
        except Exception:
            pass

    def load_reminders(self):
        """加载提醒列表"""
        if not os.path.exists(self.reminder_file):
            return

        try:
            with open(self.reminder_file, 'r', encoding='utf-8') as f:
                reminders = json.load(f)

            for i, reminder in enumerate(reminders):
                content = reminder.get("content", "")
                datetime_str = reminder.get("datetime", "")
                advance = reminder.get("advance", 0)

                # 如果没有完整日期时间，使用旧格式兼容
                if not datetime_str:
                    time_str = reminder.get("time", "")
                    date = reminder.get("date", "")
                    datetime_str = f"{date} {time_str}"

                # 显示格式
                display_text = f"{content}\n时间: {datetime_str} | 提前{advance}分钟"

                item = QListWidgetItem(display_text)
                item.setData(Qt.UserRole, i)  # 存储索引
                self.list_widget.addItem(item)

        except Exception:
            pass

    def delete_selected(self):
        """删除选中的提醒"""
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.information(self, "提示", "请先选择要删除的提醒")
            return

        reply = QMessageBox.question(self, "确认删除",
                                      "确定要删除这个提醒吗？",
                                      QMessageBox.Yes | QMessageBox.No)

        if reply == QMessageBox.Yes:
            index = current_item.data(Qt.UserRole)
            self.delete_reminder(index)
            self.list_widget.takeItem(self.list_widget.row(current_item))

    def delete_reminder(self, index):
        """从文件删除提醒"""
        if not os.path.exists(self.reminder_file):
            return

        try:
            with open(self.reminder_file, 'r', encoding='utf-8') as f:
                reminders = json.load(f)

            if 0 <= index < len(reminders):
                reminders.pop(index)

            with open(self.reminder_file, 'w', encoding='utf-8') as f:
                json.dump(reminders, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


class ReminderBubble(QWidget):
    """提醒气泡（显示在桌宠侧边）"""

    closed = pyqtSignal(int)  # 关闭信号，参数为提醒索引

    def __init__(self, content, reminder_index, parent=None):
        super().__init__(parent)
        self.content = content
        self.reminder_index = reminder_index

        # 设置窗口属性
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(200, 80)

        self.init_ui()
        self.resize(280, 120)

    def init_ui(self):
        """初始化界面"""
        # 主容器
        container = QWidget(self)
        container.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 230);
                border-radius: 10px;
                border: 2px solid #FFB6C1;
            }
        """)
        container.setGeometry(0, 0, self.width(), self.height())

        layout = QVBoxLayout(container)
        layout.setContentsMargins(12, 12, 12, 12)

        # 提醒内容
        content_label = QLabel(self.content)
        content_label.setWordWrap(True)
        content_label.setStyleSheet("color: #333; background: transparent; border: none;")
        layout.addWidget(content_label)

        # 按钮
        btn_layout = QHBoxLayout()

        know_btn = QPushButton("知道了")
        know_btn.setStyleSheet("""
            QPushButton {
                background-color: #87CEEB;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background-color: #6BB3D9;
            }
        """)
        know_btn.clicked.connect(self.on_know)
        btn_layout.addWidget(know_btn)

        done_btn = QPushButton("已完成")
        done_btn.setStyleSheet("""
            QPushButton {
                background-color: #98FB98;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background-color: #7BD97B;
            }
        """)
        done_btn.clicked.connect(self.on_done)
        btn_layout.addWidget(done_btn)

        layout.addLayout(btn_layout)

    def resizeEvent(self, event):
        """窗口大小变化时容器跟随"""
        if hasattr(self, 'children'):
            for child in self.findChildren(QWidget):
                if isinstance(child, QWidget) and child != self:
                    child.setGeometry(0, 0, event.size().width(), event.size().height())
        super().resizeEvent(event)

    def paintEvent(self, event):
        """绘制气泡三角形（指向桌宠）"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制三角形指示器
        painter.setBrush(QColor(255, 255, 255, 230))
        painter.setPen(QPen(QColor(255, 182, 193), 2))

        # 在左侧绘制三角形
        path = QPainterPath()
        path.moveTo(0, 40)
        path.lineTo(-10, 50)
        path.lineTo(0, 60)
        painter.drawPath(path)

    def on_know(self):
        """知道了 - 关闭气泡，保留提醒"""
        self.closed.emit(-1)  # -1表示只关闭，不删除
        self.close()

    def on_done(self):
        """已完成 - 关闭气泡，删除提醒"""
        self.closed.emit(self.reminder_index)
        self.close()


class ReminderManager(QWidget):
    """提醒管理器（检查提醒并显示气泡）"""

    def __init__(self, pet_window, reminder_file=None):
        super().__init__()
        self.pet_window = pet_window
        self.reminder_file = reminder_file or os.path.join(DATA_DIR, "reminders.json")
        self.active_bubbles = []

        # 检查定时器
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self.check_reminders)
        self.check_timer.start(10000)  # 10秒检查一次

    def check_reminders(self):
        """检查提醒"""
        if not os.path.exists(self.reminder_file):
            return

        try:
            with open(self.reminder_file, 'r', encoding='utf-8') as f:
                reminders = json.load(f)
        except Exception:
            return

        now = datetime.now()

        for i, reminder in enumerate(reminders):
            if reminder.get("triggered", False):
                continue

            # 获取提醒的完整日期时间（无时间的纯待办跳过）
            datetime_str = reminder.get("datetime", "")
            if not datetime_str:
                continue

            try:
                reminder_dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
            except ValueError:
                continue

            advance = reminder.get("advance", 0)

            # 计算实际提醒时间（提前提醒）
            trigger_dt = reminder_dt - timedelta(minutes=advance)

            # 检查是否到了提醒时间（当前时间 >= 触发时间 且 < 原定时间）
            if trigger_dt <= now < reminder_dt:
                self.show_bubble(reminder.get("content", ""), i)
                reminders[i]["triggered"] = True

        # 保存更新
        try:
            with open(self.reminder_file, 'w', encoding='utf-8') as f:
                json.dump(reminders, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def show_bubble(self, content, index):
        """显示提醒气泡"""
        bubble = ReminderBubble(content, index, self.pet_window)

        # 定位在桌宠人物左侧（人物偏移70像素）
        x = self.pet_window.x() + 70 - bubble.width() - 15
        y = self.pet_window.y() + 50
        bubble.move(x, y)

        bubble.closed.connect(self.on_bubble_closed)
        bubble.show()

        self.active_bubbles.append(bubble)

    def on_bubble_closed(self, index):
        """气泡关闭回调"""
        # 从活跃列表中移除
        bubble = self.sender()
        if bubble in self.active_bubbles:
            self.active_bubbles.remove(bubble)
        if index >= 0:
            # 删除提醒
            self.delete_reminder(index)

    def delete_reminder(self, index):
        """删除提醒"""
        if not os.path.exists(self.reminder_file):
            return

        try:
            with open(self.reminder_file, 'r', encoding='utf-8') as f:
                reminders = json.load(f)

            if 0 <= index < len(reminders):
                reminders.pop(index)

            with open(self.reminder_file, 'w', encoding='utf-8') as f:
                json.dump(reminders, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
