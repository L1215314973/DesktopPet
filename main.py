# 桌宠主程序入口

import sys
import os
import json

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont, QFontDatabase
from src.pet_window import PetWindow
from src.system_tray import assistantTray
from src.theme import apply_theme
from config import DATA_DIR, PROJECT_ROOT


def load_local_fonts():
    """加载 assets/fonts/ 目录下的本地字体到应用字体库"""
    fonts_dir = os.path.join(PROJECT_ROOT, "assets", "fonts")
    os.makedirs(fonts_dir, exist_ok=True)
    if not os.path.isdir(fonts_dir):
        return
    for filename in os.listdir(fonts_dir):
        if filename.lower().endswith(('.ttf', '.otf')):
            QFontDatabase.addApplicationFont(os.path.join(fonts_dir, filename))


def apply_global_font(app):
    """应用全局字体（从 settings.json 读取）"""
    config_file = os.path.join(DATA_DIR, "settings.json")
    font_family = "Microsoft YaHei"
    font_size = 11

    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                font_family = settings.get("font_family", font_family)
                font_size = settings.get("font_size", font_size)
        except Exception:
            pass

    app.setFont(QFont(font_family, font_size))


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 加载本地字体 → 应用主题 → 应用全局字体
    load_local_fonts()
    apply_theme(app)
    apply_global_font(app)

    # 创建桌宠窗口
    pet = PetWindow()

    # 创建系统托盘
    tray = assistantTray()

    # 连接托盘信号
    tray.show_pet.connect(pet.show)
    tray.hide_pet.connect(pet.hide)
    tray.quit_app.connect(lambda: (pet.pet_stats.save(), QApplication.quit()))

    # 运行程序
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
