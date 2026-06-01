# 食物系统

import os
import random
from PyQt5.QtWidgets import QWidget, QMenu, QAction
from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPixmap, QFont


# 食物类型定义
FOOD_TYPES = {
    "apple": {"name": "苹果", "color": QColor(255, 0, 0), "emoji": "\U0001F34E", "hunger": 15, "mood": 3, "affection": 1},
    "hamburger": {"name": "汉堡", "color": QColor(210, 180, 100), "emoji": "\U0001F354", "hunger": 20, "mood": 2, "affection": 1},
    "cake": {"name": "蛋糕", "color": QColor(255, 182, 193), "emoji": "\U0001F370", "hunger": 10, "mood": 10, "affection": 3},
    "fish": {"name": "小鱼", "color": QColor(135, 206, 235), "emoji": "\U0001F41F", "hunger": 18, "mood": 5, "affection": 2},
    "meat": {"name": "肉", "color": QColor(205, 133, 63), "emoji": "\U0001F356", "hunger": 25, "mood": 3, "affection": 1},
    "cola": {"name": "可乐", "color": QColor(220, 50, 50), "emoji": "\U0001F964", "hunger": 22, "mood": 2, "affection": 1},
}


class Food(QWidget):
    """食物组件（可拖动）"""

    eaten = pyqtSignal()  # 被吃掉信号

    def __init__(self, food_type, parent=None):
        super().__init__(parent)
        self.food_type = food_type
        self.food_info = FOOD_TYPES.get(food_type, FOOD_TYPES["apple"])

        # 拖动相关
        self.is_dragging = False
        self.drag_position = QPoint()

        # 设置属性
        self.setFixedSize(40, 40)
        self.setCursor(Qt.OpenHandCursor)

        # 浮动动画
        self.float_offset = 0
        self.float_direction = 1
        self.float_timer = QTimer()
        self.float_timer.timeout.connect(self.float_animation)
        self.float_timer.start(100)

        # 尝试加载图片
        self.pixmap = self.load_pixmap()

    def load_pixmap(self):
        """加载食物图片"""
        img_dir = "assets/foods"
        if os.path.exists(img_dir):
            img_path = os.path.join(img_dir, f"{self.food_type}.png")
            if os.path.exists(img_path):
                pixmap = QPixmap(img_path)
                if not pixmap.isNull():
                    return pixmap.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return None

    def paintEvent(self, event):
        """绘制食物"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if self.pixmap:
            painter.drawPixmap(0, 0, self.pixmap)
        else:
            # 绘制 emoji 表情
            emoji = self.food_info.get("emoji", "")
            if emoji:
                font = QFont("Segoe UI Emoji", 28)
                painter.setFont(font)
                painter.drawText(0, 3 + self.float_offset, 40, 40,
                                 Qt.AlignCenter, emoji)

    def float_animation(self):
        """浮动动画"""
        self.float_offset += self.float_direction
        if abs(self.float_offset) >= 3:
            self.float_direction *= -1
        self.update()

    def mousePressEvent(self, event):
        """鼠标按下"""
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_position = event.globalPos() - self.pos()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        """鼠标移动"""
        if self.is_dragging:
            self.move(event.globalPos() - self.drag_position)

    def mouseReleaseEvent(self, event):
        """鼠标释放"""
        if event.button() == Qt.LeftButton:
            self.is_dragging = False
            self.setCursor(Qt.OpenHandCursor)

            # 检查是否在桌宠头部区域
            if hasattr(self.parent(), 'check_food_eaten'):
                if self.parent().check_food_eaten(self):
                    self.eaten.emit()
                    self.close()


class FoodManager(QWidget):
    """食物管理器"""

    fed_signal = pyqtSignal()  # 投喂成功信号

    def __init__(self, pet_window):
        super().__init__(pet_window)
        self.pet_window = pet_window
        self.foods = []
        self.foods_visible = False

        # 检查定时器
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self.check_visibility)
        self.check_timer.start(1000)

    def check_visibility(self):
        """检查食物可见性"""
        hunger = self.pet_window.pet_stats.hunger

        if hunger < 10:
            # 饱食度<10，睡觉，食物消失
            self.hide_foods()
        elif hunger < 30 and not self.foods_visible:
            # 饱食度<30，显示食物
            self.show_random_foods()
        elif hunger >= 30 and self.foods_visible:
            # 饱食度>=30，食物消失
            self.hide_foods()

    def show_random_foods(self):
        """随机显示2种食物"""
        self.clear_foods()

        # 随机选择2种食物
        food_types = list(FOOD_TYPES.keys())
        selected = random.sample(food_types, 2)

        # 在桌宠人物周围显示（人物偏移70像素，宽度约150）
        pet_left = 70
        pet_right = 70 + 150

        for i, food_type in enumerate(selected):
            food = Food(food_type, self.pet_window)

            # 随机位置（人物周围，确保不超出窗口）
            x = random.randint(max(0, pet_left - 30), min(self.pet_window.width() - 40, pet_right + 30))
            y = random.randint(max(0, self.pet_window.height() - 60), self.pet_window.height() - 40)

            food.move(x, y)
            food.eaten.connect(lambda ft=food_type: self.on_food_eaten(ft))
            food.show()

            self.foods.append(food)

        self.foods_visible = True

    def hide_foods(self):
        """隐藏食物"""
        self.clear_foods()
        self.foods_visible = False

    def clear_foods(self):
        """清除所有食物"""
        for food in self.foods:
            food.close()
        self.foods.clear()

    def on_food_eaten(self, food_type):
        """食物被吃掉"""
        self.fed_signal.emit()

    def show_food_menu(self, pos):
        """显示食物选择菜单"""
        menu = QMenu(self.pet_window)

        for food_type, info in FOOD_TYPES.items():
            action = QAction(f"{info['name']}", menu)
            action.triggered.connect(lambda checked, ft=food_type: self.feed_specific(ft))
            menu.addAction(action)

        menu.exec_(self.pet_window.mapToGlobal(pos))

    def feed_specific(self, food_type):
        """投喂特定食物"""
        self.pet_window.feed_pet(food_type)
