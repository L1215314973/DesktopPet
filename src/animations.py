# 动画状态机系统

import random
from enum import Enum, auto
from PyQt5.QtCore import QTimer


class PetState(Enum):
    """桌宠状态枚举"""
    # 基础状态（4个）
    IDLE = auto()       # 静止待机（循环）
    CLICKED = auto()    # 被点击（播完结束）
    DRAGGING = auto()   # 被拖拽（拖拽期间循环）
    EATING = auto()     # 吃东西（播完结束）

    # 动作栏状态（5个）
    ACTION1 = auto()    # 动作1（循环，被基础状态打断）
    ACTION2 = auto()    # 动作2
    ACTION3 = auto()    # 动作3
    ACTION4 = auto()    # 动作4
    ACTION5 = auto()    # 动作5

    # 隐藏动作（4个，条件触发，不在菜单显示）
    YINCANG1 = auto()   # 隐藏1（30分钟不动触发）
    YINCANG2 = auto()   # 隐藏2（饱食>60喂食触发）
    YINCANG3 = auto()   # 隐藏3（心情<50触发）
    YINCANG4 = auto()   # 隐藏4（10%<饱食<40%触发）

    # 特殊状态
    SLEEP = auto()      # 睡觉（饱食度<10时触发）


# 动作栏状态列表（用于随机选择，不包含隐藏）
ACTION_STATES = [PetState.ACTION1, PetState.ACTION2, PetState.ACTION3,
                 PetState.ACTION4, PetState.ACTION5]

# 隐藏动作状态列表
HIDDEN_STATES = [PetState.YINCANG1, PetState.YINCANG2, PetState.YINCANG3, PetState.YINCANG4]


class AnimationFSM:
    """动画有限状态机"""

    # 状态优先级（数字越小优先级越高）
    PRIORITY = {
        PetState.DRAGGING: 0,    # 拖拽最高优先
        PetState.CLICKED: 1,     # 点击
        PetState.EATING: 2,      # 吃东西
        PetState.SLEEP: 3,       # 睡觉
        PetState.YINCANG1: 3,    # 隐藏动作（和睡觉同级，可被基础状态打断）
        PetState.YINCANG2: 3,
        PetState.YINCANG3: 3,
        PetState.YINCANG4: 3,
        PetState.ACTION1: 4,     # 动作栏（可被基础状态打断）
        PetState.ACTION2: 4,
        PetState.ACTION3: 4,
        PetState.ACTION4: 4,
        PetState.ACTION5: 4,
        PetState.IDLE: 5,        # 待机最低优先
    }

    # 状态持续时间（毫秒），0表示无限（循环直到被打断）
    DURATION = {
        PetState.IDLE: 0,           # 待机无限循环
        PetState.CLICKED: 1000,     # 被点击1秒
        PetState.DRAGGING: 0,       # 拖拽期间持续
        PetState.EATING: 2000,      # 吃东西2秒
        PetState.ACTION1: 0,        # 动作栏：无限循环（被基础状态打断）
        PetState.ACTION2: 0,
        PetState.ACTION3: 0,
        PetState.ACTION4: 0,
        PetState.ACTION5: 0,
        PetState.YINCANG1: 3000,    # 隐藏动作：播3秒后回idle
        PetState.YINCANG2: 3000,
        PetState.YINCANG3: 3000,
        PetState.YINCANG4: 3000,
        PetState.SLEEP: 0,          # 睡觉无限循环
    }

    # 状态转移表
    TRANSITIONS = {
        PetState.IDLE: [PetState.IDLE],
        PetState.CLICKED: [PetState.IDLE],
        PetState.DRAGGING: [PetState.IDLE],
        PetState.EATING: [PetState.IDLE],
        PetState.ACTION1: [PetState.IDLE],
        PetState.ACTION2: [PetState.IDLE],
        PetState.ACTION3: [PetState.IDLE],
        PetState.ACTION4: [PetState.IDLE],
        PetState.ACTION5: [PetState.IDLE],
        PetState.YINCANG1: [PetState.IDLE],
        PetState.YINCANG2: [PetState.IDLE],
        PetState.YINCANG3: [PetState.IDLE],
        PetState.YINCANG4: [PetState.IDLE],
        PetState.SLEEP: [PetState.IDLE],
    }

    def __init__(self):
        self.current_state = PetState.IDLE
        self.state_timer = QTimer()
        self.state_timer.timeout.connect(self._on_state_timeout)
        self.state_change_callback = None
        self.frame_index = 0

        # 过渡动画相关
        self.transitioning = False
        self.transition_progress = 0.0
        self.transition_duration = 250  # 过渡时长（毫秒）
        self.transition_timer = QTimer()
        self.transition_timer.timeout.connect(self._update_transition)
        self.transition_timer.start(16)  # 约60fps

    def set_state_change_callback(self, callback):
        """设置状态变化回调"""
        self.state_change_callback = callback

    def change_state(self, new_state, force=False):
        """改变状态"""
        if new_state == self.current_state:
            return False

        # 检查优先级
        if not force:
            current_priority = self.PRIORITY.get(self.current_state, 99)
            new_priority = self.PRIORITY.get(new_state, 99)
            if new_priority > current_priority:
                return False

        old_state = self.current_state

        # 开始过渡动画
        if old_state != PetState.DRAGGING and new_state != PetState.DRAGGING:
            self.transitioning = True
            self.transition_progress = 0.0

        self.current_state = new_state
        self.frame_index = 0

        # 设置状态持续时间
        duration = self.DURATION.get(new_state, 0)
        self.state_timer.stop()
        if duration > 0:
            self.state_timer.start(duration)

        # 触发回调
        if self.state_change_callback:
            self.state_change_callback(old_state, new_state)

        return True

    def _on_state_timeout(self):
        """状态超时，自动转移到下一个状态"""
        next_states = self.TRANSITIONS.get(self.current_state, [PetState.IDLE])
        if next_states:
            next_state = random.choice(next_states)
            self.change_state(next_state, force=True)

    def get_next_frame(self):
        """获取下一帧索引"""
        self.frame_index += 1
        return self.frame_index

    def reset_frame(self):
        """重置帧索引"""
        self.frame_index = 0

    # ---- 基础状态触发 ----

    def trigger_click(self):
        """触发点击效果"""
        self.change_state(PetState.CLICKED)

    def trigger_eat(self):
        """触发吃东西"""
        self.change_state(PetState.EATING)

    def trigger_drag_start(self):
        """开始拖拽"""
        self.change_state(PetState.DRAGGING, force=True)

    def trigger_drag_end(self):
        """结束拖拽"""
        self.change_state(PetState.IDLE, force=True)

    # ---- 动作栏触发 ----

    def trigger_action(self, action_index):
        """触发作栏动作（1-5）"""
        if 1 <= action_index <= 5:
            state = ACTION_STATES[action_index - 1]
            self.change_state(state)

    def trigger_random_action(self):
        """随机触发作栏中的一个动作"""
        state = random.choice(ACTION_STATES)
        self.change_state(state)

    def is_action_state(self, state=None):
        """判断当前（或指定）状态是否为动作栏状态"""
        s = state or self.current_state
        return s in ACTION_STATES

    # ---- 隐藏动作触发 ----

    def trigger_hidden(self, hidden_index):
        """触发隐藏动作（1-4）"""
        if 1 <= hidden_index <= 4:
            state = HIDDEN_STATES[hidden_index - 1]
            self.change_state(state)

    # ---- 数值联动 ----

    def update_by_pet_state(self, hunger, mood):
        """根据宠物数值更新状态"""
        # 饱食度恢复后强制唤醒
        if self.current_state == PetState.SLEEP and hunger > 10:
            self.change_state(PetState.IDLE, force=True)
            return

        # 饱食度<10时想睡觉（只在idle时触发）
        if hunger < 10 and self.current_state == PetState.IDLE:
            if random.random() < 0.3:
                self.change_state(PetState.SLEEP)

    # ---- 过渡动画 ----

    def _update_transition(self):
        """更新过渡进度"""
        if self.transitioning:
            self.transition_progress += 16.0 / self.transition_duration
            if self.transition_progress >= 1.0:
                self.transitioning = False
                self.transition_progress = 0.0

    def get_transition_alpha(self):
        """获取过渡时新状态的透明度（0.0~1.0）"""
        if not self.transitioning:
            return 1.0
        t = self.transition_progress
        return t * t * (3 - 2 * t)  # smoothstep
