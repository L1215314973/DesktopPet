# 桌宠状态管理系统

import json
import os
import time
from config import DATA_DIR

class PetState:
    """桌宠状态管理"""

    def __init__(self, save_file=None):
        self.save_file = save_file or os.path.join(DATA_DIR, "pet_state.json")
        # 基础属性
        self.hunger = 100.0      # 饱食度 (0-100)
        self.mood = 100.0        # 心情值 (0-100)
        self.affection = 0.0     # 好感度 (0-100)

        # 时间记录
        self.last_update_time = time.time()
        self.total_play_time = 0  # 总游玩时间（秒）

        # 加载存档
        self.load()

    def update(self, delta_time):
        """更新状态值"""
        # 饱食度消耗：1小时消耗20% (20/3600 ≈ 0.00556/秒)
        hunger_decay = 20.0 / 3600.0
        self.hunger = max(0, self.hunger - hunger_decay * delta_time)

        # 心情值消耗：1小时消耗30% (30/3600 ≈ 0.00833/秒)
        mood_decay = 30.0 / 3600.0
        self.mood = max(0, self.mood - mood_decay * delta_time)

        # 好感度衰减（饱食度越低衰减越快）
        hunger = self.hunger
        if hunger < 10:
            affection_decay = 3.0 / 60.0 * delta_time      # 每分钟 -3
        elif hunger < 30:
            affection_decay = 2.0 / 60.0 * delta_time      # 每分钟 -2
        elif hunger < 50:
            affection_decay = 1.0 / 60.0 * delta_time      # 每分钟 -1
        else:
            affection_decay = 0
        self.affection = max(0, self.affection - affection_decay)

        self.total_play_time += delta_time
        self.last_update_time = time.time()

    def feed(self, hunger=20, mood=5, affection=2):
        """喂食"""
        self.hunger = min(100, self.hunger + hunger)
        self.mood = min(100, self.mood + mood)
        self.affection = min(100, self.affection + affection)

    def pet(self):
        """抚摸"""
        self.mood = min(100, self.mood + 10)
        self.affection = min(100, self.affection + 1)

    def play(self):
        """玩耍"""
        self.mood = min(100, self.mood + 15)
        self.hunger = max(0, self.hunger - 5)
        self.affection = min(100, self.affection + 3)

    def get_mood_name(self):
        """获取当前心情描述"""
        if self.mood >= 80:
            return "开心"
        elif self.mood >= 60:
            return "一般"
        elif self.mood >= 40:
            return "无聊"
        elif self.mood >= 20:
            return "难过"
        else:
            return "生气"

    def save(self):
        """保存状态"""
        data = {
            "hunger": self.hunger,
            "mood": self.mood,
            "affection": self.affection,
            "last_update_time": self.last_update_time,
            "total_play_time": self.total_play_time
        }
        os.makedirs(os.path.dirname(self.save_file), exist_ok=True)
        with open(self.save_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self):
        """加载状态"""
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.hunger = data.get("hunger", 100.0)
                    self.mood = data.get("mood", 100.0)
                    self.affection = data.get("affection", 0.0)
                    self.total_play_time = data.get("total_play_time", 0)

                    # 计算离线时间的消耗（最多按1天计算，避免长时间离线后归零）
                    offline_time = time.time() - data.get("last_update_time", time.time())
                    offline_time = min(offline_time, 86400)  # 上限24小时
                    # 离线时消耗减半
                    if offline_time > 0:
                        self.hunger = max(0, self.hunger - 0.01 * offline_time)
                        self.mood = max(0, self.mood - 0.005 * offline_time)

                        # 离线好感度衰减（根据存档时的饱食度）
                        hunger_saved = data.get("hunger", 100.0)
                        if hunger_saved < 10:
                            offline_affection_rate = 0.02 / 60.0
                        elif hunger_saved < 30:
                            offline_affection_rate = 0.015 / 60.0
                        elif hunger_saved < 50:
                            offline_affection_rate = 0.01 / 60.0
                        else:
                            offline_affection_rate = 0
                        self.affection = max(0, self.affection - offline_affection_rate * offline_time)
            except Exception as e:
                print(f"加载存档失败: {e}")
