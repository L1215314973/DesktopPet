# AI聊天对话框

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTextEdit,
                              QLineEdit, QPushButton, QLabel, QScrollArea,
                              QWidget)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QTextCursor


class ChatWorker(QThread):
    """聊天工作线程"""
    response_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, ai_chat, message):
        super().__init__()
        self.ai_chat = ai_chat
        self.message = message

    def run(self):
        try:
            response = self.ai_chat.chat(self.message)
            self.response_ready.emit(response)
        except Exception as e:
            self.error_occurred.emit(str(e))


class ChatDialog(QDialog):
    """聊天对话框"""

    def __init__(self, parent=None, ai_chat=None):
        super().__init__(parent)
        self.ai_chat = ai_chat
        self.worker = None

        self.setWindowTitle("和小黑聊天")
        self.resize(400, 500)
        self.setMinimumSize(300, 350)
        self.init_ui()
        self._load_background()

    def _load_background(self):
        """加载背景图"""
        try:
            from src.theme import load_theme, set_background_image
            theme = load_theme()
            bg_image = theme.get("chat_bg_image", "")
            if bg_image:
                set_background_image(self, bg_image, opacity=0.60)
        except Exception:
            pass

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()

        # 聊天记录显示区
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setFont(QFont("Microsoft YaHei", 10))
        layout.addWidget(self.chat_display)

        # 输入区域
        input_layout = QHBoxLayout()

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("输入你想说的话...")
        self.input_field.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_field)

        send_btn = QPushButton("发送")
        send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(send_btn)

        layout.addLayout(input_layout)

        # 清空历史按钮
        clear_btn = QPushButton("清空聊天记录")
        clear_btn.clicked.connect(self.clear_history)
        layout.addWidget(clear_btn)

        self.setLayout(layout)

        # 显示欢迎消息
        self.append_message("小黑", "你好呀主人！今天想聊什么呢？", is_user=False)

    def append_message(self, sender, message, is_user=True):
        """添加消息到聊天记录"""
        cursor = self.chat_display.textCursor()
        cursor.movePosition(QTextCursor.End)

        # 如果不是第一条消息，先换行
        if not cursor.atBlockStart():
            cursor.insertBlock()

        # 设置格式
        if is_user:
            color = "#0066CC"
            prefix = "你"
        else:
            color = "#CC6600"
            prefix = "小黑"

        # 插入消息
        html = f'<span style="color: {color};"><b>{prefix}:</b> {message}</span>'
        cursor.insertHtml(html)

        # 滚动到底部
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()

    def send_message(self):
        """发送消息"""
        message = self.input_field.text().strip()
        if not message:
            return

        # 显示用户消息
        self.append_message("你", message, is_user=True)
        self.input_field.clear()

        # 禁用输入
        self.input_field.setEnabled(False)

        # 如果有AI接口，调用AI回复
        if self.ai_chat:
            self.worker = ChatWorker(self.ai_chat, message)
            self.worker.response_ready.connect(self.on_response)
            self.worker.error_occurred.connect(self.on_error)
            self.worker.start()
        else:
            # 没有AI接口时的默认回复
            self.append_message("小黑", "主人还没有设置API呢，在设置里配置一下吧~", is_user=False)
            self.input_field.setEnabled(True)

    def on_response(self, response):
        """收到AI回复"""
        self.append_message("小黑", response, is_user=False)
        self.input_field.setEnabled(True)
        self.input_field.setFocus()

        # 聊天互动影响宠物状态
        parent = self.parent()
        if parent and hasattr(parent, 'pet_stats'):
            parent.pet_stats.mood = min(100, parent.pet_stats.mood + 3)
            parent.pet_stats.affection = min(100, parent.pet_stats.affection + 0.5)

    def on_error(self, error):
        """处理错误"""
        self.append_message("小黑", f"呜...出了点问题: {error}", is_user=False)
        self.input_field.setEnabled(True)
        self.input_field.setFocus()

    def clear_history(self):
        """清空聊天记录"""
        self.chat_display.clear()
        if self.ai_chat:
            self.ai_chat.clear_history()
        self.append_message("小黑", "聊天记录已清空，我们重新开始吧！", is_user=False)
