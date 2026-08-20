---
name: 看图
description: >
  当用户需要分析/读懂/查看图片或截图时，必须使用此技能。
  触发场景：用户提供图片路径、说"看图"/"识别图片"/"分析截图"/
  "图片里有什么"/"帮我看看这张图"/"读一下这个截图"/"这是啥"/"看看这个图"。
  使用阿里百炼 Qwen-VL，约 0.5 分钱/张图，月免费额度内不要钱。
  不要用于：生成图片、编辑图片。
triggers:
  - image: 看图/识别图片/分析截图/图片分析/帮我看看/看看这张/读图/这张图/截图/图片里/这是啥图/看看图/图上/图中/图里/批量识图/分析这些图
  - vision: what's in this image/analyze this image/describe this picture/read screenshot
---

# 看图说话

用千问 Qwen-VL 看懂图片，零配置，Key 已内置。

## 怎么用

### 单张图片

```bash
python C:/Users/z1308/.claude/skills/看图/vision.py "<图片的绝对路径>" "[用户想问的]"
```

### 批量处理

用户说"帮我把这个文件夹里的图都分析一下"，就跑：

```bash
python C:/Users/z1308/.claude/skills/看图/vision.py --dir "<目录路径>" "[统一问题]"
```

自动扫描目录下所有 PNG/JPG/GIF/WebP/BMP，逐一分析并汇总。

### 切模型

默认 `qwen-vl-plus`（¥1.5/百万token），想用更强的：

```bash
# 方式一：命令行参数
python C:/Users/z1308/.claude/skills/看图/vision.py --model qwen-vl-max "图片.jpg"

# 方式二：环境变量（会话内全局生效）
export QWEN_MODEL=qwen-vl-max
```

切模型后每张图约 1 分钱（vs. plus 的 0.5 分钱）。

## 例子

```bash
# 就描述一下
python C:/Users/z1308/.claude/skills/看图/vision.py "D:/截图.png"

# 带着问题看
python C:/Users/z1308/.claude/skills/看图/vision.py "D:/照片.jpg" "图里有什么文字？逐条列出来"

# 批量分析
python C:/Users/z1308/.claude/skills/看图/vision.py --dir "D:/课程资料/课件截图/" "请提取每张图中的公式和关键定义"

# 用更强模型
python C:/Users/z1308/.claude/skills/看图/vision.py --model qwen-vl-max "D:/论文截图.png" "识别图中所有文字并翻译成中文"
```

## 支持的格式

PNG / JPG / JPEG / GIF / WebP / BMP

暂不支持 PDF——需要先把 PDF 页面截图或用其他工具转成图片。

## 模型和费用

| 模型 | 输入 ¥/千token | 输出 ¥/千token | 单图约 | 适用 |
|------|---------------|---------------|--------|------|
| `qwen-vl-plus` (默认) | 0.0015 | 0.006 | 0.5 分钱 | 日常看图、截图识别 |
| `qwen-vl-max` | 0.003 | 0.012 | 1 分钱 | 论文、复杂图表、精确 OCR |

阿里每月送 100 万 token，日常够用。每次调用自动打印实际 token 用量和费用。

### 设默认模型

在脚本同级目录的 `.env` 文件里加：

```
QWEN_MODEL=qwen-vl-max
```

或者在 bash 里 export（每次开新终端要重设）。
