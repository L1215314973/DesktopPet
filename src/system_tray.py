# 系统托盘管理

from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt5.QtCore import pyqtSignal, QObject, Qt


class assistantTray(QObject):
    """系统托盘管理器"""

    # 信号
    show_pet = pyqtSignal()
    hide_pet = pyqtSignal()
    quit_app = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # 创建系统托盘图标
        self.tray_icon = QSystemTrayIcon(parent)

        # 创建托盘菜单
        self.tray_menu = QMenu()

        # 显示/隐藏桌宠
        self.show_action = QAction("显示桌宠", self)
        self.show_action.triggered.connect(self.on_show_pet)
        self.tray_menu.addAction(self.show_action)

        self.hide_action = QAction("隐藏桌宠", self)
        self.hide_action.triggered.connect(self.on_hide_pet)
        self.tray_menu.addAction(self.hide_action)

        self.tray_menu.addSeparator()

        # 退出
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.on_quit)
        self.tray_menu.addAction(quit_action)

        # 设置菜单
        self.tray_icon.setContextMenu(self.tray_menu)

        # 设置图标
        icon = self._create_tray_icon()
        self.tray_icon.setIcon(icon)

        # 连接双击事件
        self.tray_icon.activated.connect(self.on_tray_activated)

        # 显示托盘图标
        self.tray_icon.show()

    def _create_tray_icon(self):
        """绘制托盘图标"""
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # 圆脸背景
        painter.setBrush(QColor(255, 200, 150))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(1, 1, 14, 14)

        # 眼睛
        painter.setBrush(QColor(50, 50, 50))
        painter.drawEllipse(4, 5, 3, 3)
        painter.drawEllipse(9, 5, 3, 3)

        # 嘴巴
        painter.setPen(QColor(200, 100, 100))
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(5, 8, 6, 4, 0, 180 * 16)

        painter.end()
        return QIcon(pixmap)

    def on_tray_activated(self, reason):
        """托盘图标被激活"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.on_show_pet()

    def on_show_pet(self):
        """显示桌宠"""
        self.show_pet.emit()

    def on_hide_pet(self):
        """隐藏桌宠"""
        self.hide_pet.emit()

    def on_quit(self):
        """退出程序"""
        self.tray_icon.hide()
        self.quit_app.emit()

    def show_message(self, title, message):
        """显示托盘消息"""
        self.tray_icon.showMessage(title, message)
