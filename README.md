# DesktopPet - 罗小黑桌宠

基于 PyQt5 的 Windows 桌面宠物，角色为罗小黑。

## 功能

| 功能 | 说明 |
|------|------|
| 桌宠显示 | 透明无边框、置顶、拖拽移动、随机位置出现 |
| 动画系统 | PNG 序列帧，14 个状态（idle/clicked/dragging/eating/5动作/4隐藏/sleep） |
| 动作栏 | 右键触发：数钱/贴贴/认真/招财/吃糖 |
| 隐藏动作 | 条件触发（长时间不动/饱食度/心情等），菜单不显示 |
| 喂食系统 | 6 种食物，emoji 显示，拖拽投喂 |
| 数值系统 | 饱食度/心情/好感度，在线离线衰减，保留 24 小时 |
| AI 聊天 | 支持 DeepSeek/Groq/Mimo/GitHub Models |
| 记事本 | 自动保存、背景图、字体选择 |
| 待办提醒 | 增删改查、定时弹窗 |
| 主题系统 | 清新浅绿配色，可自定义（`data/theme.json`） |
| 背景图 | 记事本/聊天/待办支持半透明背景（`data/backgrounds/`） |
| 全局字体 | 设置中选择 `assets/fonts/` 中的字体 |
| API Key 加密 | 私密信息加密存储于 `data/ai_config.json` |

## 安装运行

```bash
pip install -r requirements.txt
python main.py
```

## 右键菜单

```
右键菜单
├── 状态 ✓（显示/隐藏数值）
├── 动作栏 → 数钱/贴贴/认真/招财/吃糖
├── 投喂 → 6 种食物
├── 聊天
├── 记事本
├── 待办
├── 设置
└── 退出
```

## 角色素材

`assets/animations/{角色名}/` 下按状态建目录，放逐帧 PNG：

```
luoxiaohei/
├── config.json
├── idle/          # 待机（循环）
├── clicked/       # 点击（播完）
├── dragging/      # 拖拽
├── eating/        # 吃东西
├── action1/       # 动作栏（循环）
├── action2/
├── action3/
├── action4/
├── action5/
├── yincang1/      # 隐藏动作（播完）
├── yincang2/
├── yincang3/
├── yincang4/
└── sleep/         # 睡觉
```

每帧命名 `001.png`、`002.png`...

## 自定义配置

| 配置项 | 文件 |
|--------|------|
| 主题颜色 | `data/theme.json` |
| 字体 | `assets/fonts/` + 设置中选择 |
| 背景图 | `data/backgrounds/` 放 notepad_bg.png、chat_bg.png、reminder_bg.png |
| API Key | 设置中填写，自动加密 |

## 工具脚本

| 脚本 | 用途 |
|------|------|
| `tools/video_to_frames.py` | 视频/GIF 转 PNG 帧 |
| `tools/remove_bg.py` | 批量 AI 抠图去背景 |
| `tools/normalize_frames.py` | 统一帧尺寸 |

## 依赖

```
PyQt5>=5.15.0
requests>=2.28.0
```
