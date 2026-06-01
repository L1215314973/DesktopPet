# 桌宠主窗口

import sys
import os
import json
import random
import time
from PyQt5.QtWidgets import (QApplication, QWidget, QMenu, QAction,
                              QLabel, QVBoxLayout, QInputDialog)
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect
from PyQt5.QtGui import QPainter, QColor, QFont, QPixmap, QRegion

from src.animations import AnimationFSM, PetState as AnimState, ACTION_STATES
from src.pet_state import PetState as PetStats
from src.settings_dialog import SettingsDialog
from src.chat_dialog import ChatDialog
from src.notepad import Notepad
from src.reminder_bubble import ReminderManager
from src.speech_bubble import BubbleManager
from src.food_system import FoodManager
from src.ai_chat import AIChat
from config import DATA_DIR

class PetWindow(QWidget):
    """桌宠主窗口"""

    def __init__(self):
        super().__init__()
        self.pet_stats = PetStats()
        self.anim_fsm = AnimationFSM()

        # 动画图片相关
        self.sprites = {}
        self.use_sprite = False
        self.current_anim_character = "luoxiaohei"
        self.transition_from_pixmap = None
        self.load_sprites()

        # 桌宠缩放比例
        self.pet_scale = self.load_pet_scale()

        # 拖拽相关
        self.is_dragging = False
        self.drag_position = QPoint()

        # 空闲检测相关
        self.last_move_time = time.time()
        self.idle_threshold = 30.0  # 30秒不动触发随机动作

        # 隐藏动作冷却计时
        self.hidden_cooldowns = {
            1: 0,  # yincang1 最后触发时间
            2: 0,  # yincang2 最后触发时间
            3: 0,  # yincang3 最后触发时间
            4: 0,  # yincang4 最后触发时间
        }

        # 状态更新定时器
        self.state_timer = QTimer()
        self.state_timer.timeout.connect(self.update_pet_state)
        self.state_timer.start(100)

        # 动画定时器
        self.anim_timer = QTimer()
        self.anim_timer.timeout.connect(self.update_animation)
        self.anim_timer.start(100)

        # 初始化UI
        self.init_ui()
        self.setup_context_menu()

        # 气泡管理器
        self.bubble_manager = BubbleManager(self)

        # 食物管理器
        self.food_manager = FoodManager(self)
        self.food_manager.fed_signal.connect(self.on_fed)

        # 提醒管理器
        self.reminder_manager = ReminderManager(self)

        # AI聊天
        self.ai_chat = AIChat()

        # 设置状态变化回调
        self.anim_fsm.set_state_change_callback(self.on_state_change)

    def init_ui(self):
        """初始化界面"""
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        # 根据缩放比例计算窗口大小
        base_w, base_h = 220, 200
        w = int(base_w * self.pet_scale)
        h = int(base_h * self.pet_scale)
        self.resize(w, h)

        # 随机位置（屏幕任意区域）
        screen = QApplication.primaryScreen().geometry()
        x = random.randint(50, max(60, screen.width() - w - 50))
        y = random.randint(50, max(60, screen.height() - h - 50))
        self.move(x, y)

        self.show()

    def setup_context_menu(self):
        """设置右键菜单"""
        self.context_menu = QMenu(self)

        # 显示/隐藏数值
        self.show_stats_action = QAction("状态", self)
        self.show_stats_action.setCheckable(True)
        self.show_stats_action.setChecked(True)
        self.show_stats_action.triggered.connect(self.toggle_stats_display)
        self.context_menu.addAction(self.show_stats_action)

        self.context_menu.addSeparator()

        # 动作栏
        self.action_menu = QMenu("动作栏", self)
        self._update_action_menu()
        self.context_menu.addMenu(self.action_menu)

        self.context_menu.addSeparator()

        # 投喂（带子菜单选择食物）
        feed_menu = QMenu("投喂", self)
        from src.food_system import FOOD_TYPES
        for food_type, info in FOOD_TYPES.items():
            action = QAction(f"{info.get('emoji', '')} {info['name']}", feed_menu)
            action.triggered.connect(lambda checked, ft=food_type: self.feed_pet(ft))
            feed_menu.addAction(action)
        self.context_menu.addMenu(feed_menu)

        self.context_menu.addSeparator()

        # 聊天
        chat_action = QAction("聊天", self)
        chat_action.triggered.connect(self.start_chat)
        self.context_menu.addAction(chat_action)

        # 记事本
        notepad_action = QAction("记事本", self)
        notepad_action.triggered.connect(self.open_notepad)
        self.context_menu.addAction(notepad_action)

        # 待办
        reminder_action = QAction("待办", self)
        reminder_action.triggered.connect(self.open_reminders)
        self.context_menu.addAction(reminder_action)

        self.context_menu.addSeparator()

        # 设置
        settings_action = QAction("设置", self)
        settings_action.triggered.connect(self.open_settings)
        self.context_menu.addAction(settings_action)

        self.context_menu.addSeparator()

        # 退出
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.quit_app)
        self.context_menu.addAction(quit_action)

    # 动作名称映射
    ACTION_NAMES = {1: "数钱", 2: "贴贴", 3: "认真", 4: "招财", 5: "吃糖"}

    def _update_action_menu(self):
        """更新动作栏子菜单"""
        if not hasattr(self, 'action_menu'):
            return
        self.action_menu.clear()

        for i in range(1, 6):
            state = ACTION_STATES[i - 1]
            if self.use_sprite and state in self.sprites:
                name = self.ACTION_NAMES.get(i, f"动作{i}")
                action = QAction(name, self.action_menu)
                action.triggered.connect(lambda checked, idx=i: self.trigger_action(idx))
                self.action_menu.addAction(action)

    def trigger_action(self, action_index):
        """触发作栏动作"""
        self.anim_fsm.trigger_action(action_index)
        name = self.ACTION_NAMES.get(action_index, f"动作{action_index}")
        self.bubble_manager.show_bubble(f"{name}~", f"action{action_index}", "right")
        self.update()

    # ==================== 动画加载 ====================

    def load_sprites(self, character="luoxiaohei"):
        """加载动画图片（按角色）"""
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "animations")
        char_dir = os.path.join(assets_dir, character)

        # 状态名 → 目录名映射
        state_names = {
            AnimState.IDLE: "idle",
            AnimState.CLICKED: "clicked",
            AnimState.DRAGGING: "dragging",
            AnimState.EATING: "eating",
            AnimState.ACTION1: "action1",
            AnimState.ACTION2: "action2",
            AnimState.ACTION3: "action3",
            AnimState.ACTION4: "action4",
            AnimState.ACTION5: "action5",
            AnimState.YINCANG1: "yincang1",
            AnimState.YINCANG2: "yincang2",
            AnimState.YINCANG3: "yincang3",
            AnimState.YINCANG4: "yincang4",
            AnimState.SLEEP: "sleep",
        }

        self.sprites = {}
        self.use_sprite = False

        for state, name in state_names.items():
            state_dir = os.path.join(char_dir, name)
            if os.path.exists(state_dir):
                frames = []
                for file in sorted(os.listdir(state_dir)):
                    if file.endswith(".png"):
                        pixmap = QPixmap(os.path.join(state_dir, file))
                        if not pixmap.isNull():
                            frames.append(pixmap)
                if frames:
                    self.sprites[state] = frames
                    self.use_sprite = True

        self.current_anim_character = character
        # 更新动作栏菜单
        self._update_action_menu()

    def get_anim_character_display_name(self, character):
        """获取动画角色显示名"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets", "animations", character, "config.json"
        )
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get("name", character)
            except Exception:
                pass
        return character

    def get_available_anim_characters(self):
        """获取可用的动画角色列表"""
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "animations")
        if not os.path.exists(assets_dir):
            return []
        characters = []
        for name in sorted(os.listdir(assets_dir)):
            char_dir = os.path.join(assets_dir, name)
            if os.path.isdir(char_dir):
                if (os.path.exists(os.path.join(char_dir, "idle")) or
                    os.path.exists(os.path.join(char_dir, "config.json"))):
                    characters.append(name)
        return characters

    def switch_anim_character(self, character):
        """切换动画角色"""
        print(f"[Pet] 切换动画角色: {self.current_anim_character} -> {character}")
        self.load_sprites(character)
        self.anim_fsm.change_state(AnimState.IDLE, force=True)
        self.update()

    # ==================== 缩放 ====================

    def load_pet_scale(self):
        """加载桌宠缩放比例"""
        config_file = os.path.join(DATA_DIR, "settings.json")
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    return settings.get("pet_size", 100) / 100.0
            except Exception:
                pass
        return 1.0

    def apply_pet_scale(self):
        """应用桌宠缩放"""
        self.pet_scale = self.load_pet_scale()
        base_w, base_h = 220, 200
        new_w = int(base_w * self.pet_scale)
        new_h = int(base_h * self.pet_scale)
        self.resize(new_w, new_h)
        self.update()

    # ==================== 绘制 ====================

    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.pet_scale, self.pet_scale)

        self.draw_pet(painter)

        if self.show_stats_action.isChecked():
            self.draw_stats(painter)

    def draw_pet(self, painter):
        """绘制桌宠"""
        state = self.anim_fsm.current_state

        if self.use_sprite and state in self.sprites:
            frames = self.sprites[state]
            frame_index = self.anim_fsm.frame_index % len(frames)
            pixmap = frames[frame_index]

            # 使用基础尺寸（painter.scale 已经处理缩放）
            base_h = 200

            if self.anim_fsm.transitioning:
                alpha = self.anim_fsm.get_transition_alpha()

                if self.transition_from_pixmap is None:
                    self.transition_from_pixmap = pixmap

                painter.setOpacity(1.0 - alpha)
                painter.drawPixmap(70, 0, 150, base_h, self.transition_from_pixmap)

                painter.setOpacity(alpha)
                painter.drawPixmap(70, 0, 150, base_h, pixmap)

                painter.setOpacity(1.0)
            else:
                self.transition_from_pixmap = pixmap
                painter.drawPixmap(70, 0, 150, base_h, pixmap)
            return

        # 简笔画 fallback
        if self.anim_fsm.transitioning:
            alpha = self.anim_fsm.get_transition_alpha()
            painter.setOpacity(1.0 - alpha)
            self.draw_simple_pet(painter, AnimState.IDLE)
            painter.setOpacity(alpha)
            self.draw_simple_pet(painter, state)
            painter.setOpacity(1.0)
        else:
            self.draw_simple_pet(painter, state)

    def draw_simple_pet(self, painter, state):
        """使用简单图形绘制桌宠"""
        # 根据状态变色
        if state == AnimState.SLEEP:
            color = QColor(150, 150, 200, 200)
        elif state == AnimState.EATING:
            color = QColor(200, 255, 200, 200)
        elif state == AnimState.CLICKED:
            color = QColor(255, 200, 200, 200)
        elif state in AnimState.__members__.values() and state.name.startswith("YINCANG"):
            color = QColor(220, 200, 255, 200)  # 隐藏动作：淡紫色
        elif self.anim_fsm.is_action_state(state):
            color = QColor(255, 230, 180, 200)  # 动作栏：暖橙色
        else:
            color = QColor(255, 220, 180, 200)  # 默认

        ox = 70

        # 身体
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(35 + ox, 60, 80, 100)

        # 头部
        painter.drawEllipse(40 + ox, 10, 70, 70)

        # 眼睛
        painter.setBrush(QColor(50, 50, 50))
        frame = self.anim_fsm.frame_index % 10
        if state == AnimState.SLEEP:
            painter.drawLine(55 + ox, 45, 65 + ox, 45)
            painter.drawLine(85 + ox, 45, 95 + ox, 45)
        elif frame == 5:
            painter.drawLine(55 + ox, 45, 65 + ox, 45)
            painter.drawLine(85 + ox, 45, 95 + ox, 45)
        else:
            painter.drawEllipse(55 + ox, 40, 10, 10)
            painter.drawEllipse(85 + ox, 40, 10, 10)

        # 嘴巴
        if state == AnimState.EATING:
            painter.setBrush(QColor(200, 100, 100))
            painter.drawEllipse(70 + ox, 55, 10, 10)
        elif state == AnimState.CLICKED:
            painter.setPen(QColor(200, 100, 100))
            painter.drawArc(65 + ox, 55, 20, 10, 0, 180 * 16)

    def draw_stats(self, painter):
        """绘制数值显示（在窗口左侧）"""
        x = 5
        y = 70

        painter.setFont(QFont("Microsoft YaHei", 9))

        painter.setPen(QColor(255, 100, 100))
        hunger = int(self.pet_stats.hunger)
        painter.drawText(x, y, f"饱食: {hunger}%")

        painter.setPen(QColor(100, 100, 255))
        mood = int(self.pet_stats.mood)
        painter.drawText(x, y + 20, f"心情: {mood}%")

        painter.setPen(QColor(255, 150, 100))
        affection = int(self.pet_stats.affection)
        painter.drawText(x, y + 40, f"好感: {affection}%")

    def check_food_eaten(self, food):
        """检查食物是否在桌宠头部区域"""
        food_center = food.pos() + QPoint(food.width() // 2, food.height() // 2)
        head_rect = QRect(40 + 70, 10, 70, 70)
        return head_rect.contains(food_center)

    # ==================== 鼠标事件 ====================

    def mousePressEvent(self, event):
        """鼠标按下"""
        if event.button() == Qt.RightButton:
            self.context_menu.exec_(self.mapToGlobal(event.pos()))
        elif event.button() == Qt.LeftButton:
            self.press_pos = event.globalPos()
            self.press_time = time.time()
            self.drag_started = False
            self.drag_position = event.globalPos() - self.pos()

    def mouseMoveEvent(self, event):
        """鼠标移动"""
        if event.buttons() & Qt.LeftButton:
            distance = (event.globalPos() - self.press_pos).manhattanLength()
            if distance > 5 and not self.drag_started:
                self.drag_started = True
                self.is_dragging = True
                self.anim_fsm.trigger_drag_start()
                self.bubble_manager.show_bubble("放我下来~", "drag", "left")

            if self.is_dragging:
                self.move(event.globalPos() - self.drag_position)

    def mouseReleaseEvent(self, event):
        """鼠标释放"""
        if event.button() == Qt.LeftButton:
            if self.is_dragging:
                self.is_dragging = False
                self.anim_fsm.trigger_drag_end()
                self.last_move_time = time.time()
            else:
                self.pet_pet()

    # ==================== 状态更新 ====================

    def update_pet_state(self):
        """更新宠物状态"""
        if not self.is_dragging:
            self.pet_stats.update(0.1)

            idle_time = time.time() - self.last_move_time

            self.anim_fsm.update_by_pet_state(
                self.pet_stats.hunger,
                self.pet_stats.mood
            )

            # 隐藏动作检测
            if self.anim_fsm.current_state == AnimState.IDLE:
                self._check_hidden_actions(idle_time)

    def _try_trigger_hidden(self, index, probability):
        """尝试触发隐藏动作"""
        if random.random() < probability:
            self.anim_fsm.trigger_hidden(index)
            self.hidden_cooldowns[index] = time.time()
            return True
        return False

    def _check_hidden_actions(self, idle_time):
        """检查隐藏动作触发条件"""
        now = time.time()
        hunger = self.pet_stats.hunger
        mood = self.pet_stats.mood

        # 隐藏1：30分钟没动，50%概率，冷却30分钟
        if (idle_time >= 1800
                and now - self.hidden_cooldowns[1] >= 1800):
            if self._try_trigger_hidden(1, 0.5):
                return

        # 隐藏3：心情<50，50%概率，冷却30分钟
        if (mood < 50
                and now - self.hidden_cooldowns[3] >= 1800):
            if self._try_trigger_hidden(3, 0.5):
                return

        # 隐藏4：10%<饱食<40%，50%概率，冷却10分钟
        if (10 < hunger < 40
                and now - self.hidden_cooldowns[4] >= 600):
            if self._try_trigger_hidden(4, 0.5):
                return

    def update_animation(self):
        """更新动画"""
        self.anim_fsm.get_next_frame()
        self.update()

    def on_state_change(self, old_state, new_state):
        """状态变化回调"""
        # print(f"[Pet] 状态变化: {old_state.name} -> {new_state.name}")

    def toggle_stats_display(self):
        """切换数值显示"""
        self.update()

    # ==================== 交互 ====================

    def feed_pet(self, food_type=None):
        """喂食"""
        if food_type:
            from src.food_system import FOOD_TYPES
            info = FOOD_TYPES.get(food_type, {})
            self.pet_stats.feed(
                hunger=info.get("hunger", 20),
                mood=info.get("mood", 5),
                affection=info.get("affection", 2)
            )
        else:
            self.pet_stats.feed()

        hunger_after = self.pet_stats.hunger

        if hunger_after <= 60:
            # 饱食度≤60%：只出 eating
            self.anim_fsm.trigger_eat()
            self.bubble_manager.show_bubble("谢谢主人~", "feed", "right")
        else:
            # 饱食度>60%：eating 概率 = (100 - 饱食度) / 100，没出则出隐藏2
            eat_prob = (100 - hunger_after) / 100.0
            if random.random() < eat_prob:
                self.anim_fsm.trigger_eat()
                self.bubble_manager.show_bubble("谢谢主人~", "feed", "right")
            else:
                self._try_trigger_hidden(2, 1.0)
                self.bubble_manager.show_bubble("好饱呀~", "feed", "right")

        self.update()

    def on_fed(self):
        """被投喂成功"""
        self.feed_pet()

    def pet_pet(self):
        """抚摸/点击"""
        self.pet_stats.pet()
        self.anim_fsm.trigger_click()
        self.bubble_manager.show_bubble("好开心~", "click", "right")
        self.update()

    def start_chat(self):
        """开始聊天"""
        dialog = ChatDialog(self, ai_chat=self.ai_chat)
        dialog.exec_()

    def open_settings(self):
        """打开设置"""
        dialog = SettingsDialog(self)
        if dialog.exec_():
            settings = dialog.get_settings()
            self.ai_chat.reload_config()
            self.apply_pet_scale()
            # 应用全局字体
            font_family = settings.get("font_family", "")
            font_size = settings.get("font_size", 11)
            if font_family:
                from PyQt5.QtGui import QFont
                QApplication.instance().setFont(QFont(font_family, font_size))
            # 应用角色切换
            new_char = settings.get("character", "")
            if new_char and new_char != self.current_anim_character:
                self.switch_anim_character(new_char)
            print(f"设置已保存: {settings}")

    def open_notepad(self):
        """打开记事本"""
        notepad = Notepad(self)
        x = self.x() + self.width() + 10
        y = self.y()
        notepad.move(x, y)
        self.notepad = notepad
        self.notepad.show()

    def open_reminders(self):
        """打开提醒列表"""
        from src.reminder_bubble import ReminderListDialog
        dialog = ReminderListDialog(parent=self)
        dialog.exec_()

    def show_reminder(self, type_str, content):
        """显示提醒"""
        self.bubble_manager.show_bubble(f"{type_str}: {content}", "reminder", "left")

    def quit_app(self):
        """退出程序"""
        self.pet_stats.save()
        QApplication.quit()

    def closeEvent(self, event):
        """关闭事件"""
        self.pet_stats.save()
        event.accept()

    # ==================== 角色管理 ====================

    def get_current_character(self):
        """获取当前角色名"""
        return self.current_anim_character
