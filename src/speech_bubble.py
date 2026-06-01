# 气泡组件（跟随桌宠移动）

from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QFont, QPainterPath


class SpeechBubble(QWidget):
    """说话气泡（点击或3秒自动消失，跟随桌宠）"""

    closed = pyqtSignal(str)

    def __init__(self, text, bubble_type, pet_window, position="right"):
        super().__init__(None)  # 不作为子窗口，独立窗口
        self.text = text
        self.bubble_type = bubble_type
        self.pet_window = pet_window
        self.position = position

        # 设置窗口属性
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.PointingHandCursor)

        self.init_ui()
        self.update_position()

        # 跟随定时器
        self.follow_timer = QTimer()
        self.follow_timer.timeout.connect(self.update_position)
        self.follow_timer.start(50)

        # 3秒后自动消失
        self.auto_close_timer = QTimer()
        self.auto_close_timer.timeout.connect(self.close_bubble)
        self.auto_close_timer.start(3000)

    def init_ui(self):
        """初始化界面"""
        char_width = 12
        text_width = len(self.text) * char_width + 30
        text_width = max(80, min(text_width, 200))
        self.setFixedSize(text_width + 30, 50)

    def update_position(self):
        """更新位置（跟随桌宠）"""
        pet_x = self.pet_window.x()
        pet_y = self.pet_window.y()

        # 动画模式：人物在窗口右侧（偏移70像素）
        if self.position == "right":
            x = pet_x + self.pet_window.width() + 5
        else:
            x = pet_x + 70 - self.width() - 5  # 人物左侧

        y = pet_y + 20
        self.move(x, y)

    def paintEvent(self, event):
        """绘制气泡（尖指向桌宠）"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 气泡背景区域
        if self.position == "right":
            bubble_rect = self.rect().adjusted(0, 5, -10, -5)
        else:
            bubble_rect = self.rect().adjusted(10, 5, 0, -5)

        # 绘制圆角矩形
        painter.setBrush(QColor(255, 255, 255, 240))
        painter.setPen(QColor(255, 182, 193))
        painter.drawRoundedRect(bubble_rect, 10, 10)

        # 绘制三角形指示器（尖指向桌宠）
        painter.setBrush(QColor(255, 255, 255, 240))
        path = QPainterPath()

        if self.position == "right":
            # 三角形在左侧（指向左边的桌宠）
            tri_x = bubble_rect.left()
            tri_y = bubble_rect.center().y()
            path.moveTo(tri_x, tri_y - 8)
            path.lineTo(tri_x - 10, tri_y)
            path.lineTo(tri_x, tri_y + 8)
        else:
            # 三角形在右侧（指向右边的桌宠）
            tri_x = bubble_rect.right()
            tri_y = bubble_rect.center().y()
            path.moveTo(tri_x, tri_y - 8)
            path.lineTo(tri_x + 10, tri_y)
            path.lineTo(tri_x, tri_y + 8)

        painter.drawPath(path)

        # 绘制文字
        painter.setPen(QColor(80, 80, 80))
        painter.setFont(QFont("Microsoft YaHei", 10))
        painter.drawText(bubble_rect, Qt.AlignCenter, self.text)

    def mousePressEvent(self, event):
        """点击关闭"""
        self.close_bubble()

    def close_bubble(self):
        """关闭气泡"""
        self.auto_close_timer.stop()
        self.follow_timer.stop()
        self.closed.emit(self.bubble_type)
        self.close()


class BubbleManager:
    """气泡管理器"""

    def __init__(self, pet_window):
        self.pet_window = pet_window
        self.active_bubbles = {}

    def show_bubble(self, text, bubble_type, position="right"):
        """显示气泡（同一类型不重复显示）"""
        # 如果该类型气泡已存在，不重复创建
        if bubble_type in self.active_bubbles:
            return

        bubble = SpeechBubble(text, bubble_type, self.pet_window, position)
        bubble.closed.connect(self.on_bubble_closed)
        bubble.show()
        bubble.raise_()

        self.active_bubbles[bubble_type] = bubble

    def on_bubble_closed(self, bubble_type):
        """气泡关闭回调"""
        if bubble_type in self.active_bubbles:
            del self.active_bubbles[bubble_type]

    def clear_all(self):
        """清除所有气泡"""
        for bubble in self.active_bubbles.values():
            bubble.close()
        self.active_bubbles.clear()
