# -*- coding: utf-8 -*-
"""
看图 AI 助手 -- Qwen-VL via 阿里百炼
用法:
  python vision.py <图片路径> [可选的问题]            # 单张
  python vision.py --dir <目录> [可选的问题]           # 批量
  python vision.py --model qwen-vl-max <图片路径>     # 指定模型

环境变量:
  DASHSCOPE_API_KEY  阿里百炼 API Key
  QWEN_MODEL         模型选择 (qwen-vl-plus 默认 | qwen-vl-max 更强)
"""
import sys, os, base64, json, io, glob as glob_mod
import requests

# 解决 Windows GBK 终端乱码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ── 读 API Key（优先级: 环境变量 > .env 文件）──
API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")

if not API_KEY:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    env_file = os.path.join(script_dir, ".env")
    if os.path.exists(env_file):
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line.startswith("DASHSCOPE_API_KEY="):
                    API_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break

if not API_KEY:
    print("[ERROR] 未找到 API Key，请在 .env 文件中设置 DASHSCOPE_API_KEY")
    sys.exit(1)

# ── 模型选择（环境变量 > 命令行 --model > 默认） ──
MODEL = os.environ.get("QWEN_MODEL", "qwen-vl-plus")
ENDPOINT = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

# 模型价格 (RMB / 1000 tokens)
PRICING = {
    "qwen-vl-plus": {"input": 0.0015, "output": 0.006},
    "qwen-vl-max":  {"input": 0.003,  "output": 0.012},
}

MIME_MAP = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp",
}

def get_mime(ext):
    return MIME_MAP.get(ext.lower(), "image/png")

def encode_image(filepath):
    """读取并 base64 编码图片"""
    img_bytes = open(filepath, "rb").read()
    img_b64 = base64.b64encode(img_bytes).decode()
    ext = os.path.splitext(filepath)[1]
    mime = get_mime(ext)
    return img_b64, mime, len(img_bytes)

def ask_vision(image_path, question, model):
    """调用千问 VL API 分析单张图"""
    img_b64, mime_type, file_size = encode_image(image_path)

    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{img_b64}"}},
                {"type": "text", "text": question}
            ]
        }]
    }

    session = requests.Session()
    session.trust_env = False  # 国内地址不走代理
    resp = session.post(ENDPOINT, json=payload, headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }, timeout=120)

    if resp.status_code == 200:
        data = resp.json()
        answer = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return answer, usage, file_size
    else:
        return f"[ERROR] HTTP {resp.status_code}: {resp.text[:300]}", None, file_size

def print_cost(usage, model, label=""):
    """打印 token 用量和费用"""
    if not usage:
        return
    in_tok = usage.get("prompt_tokens", 0)
    out_tok = usage.get("completion_tokens", 0)
    price = PRICING.get(model, PRICING["qwen-vl-plus"])
    cost_yuan = (in_tok * price["input"] + out_tok * price["output"]) / 1000
    prefix = f"[{label}] " if label else ""
    print(f"{prefix}入{in_tok} 出{out_tok} tokens | ¥{cost_yuan:.6f} (约 {cost_yuan*100:.2f} 分钱)")

# ── 参数解析 ──
if len(sys.argv) < 2:
    print("用法:")
    print("  python vision.py <图片路径> [问题]")
    print("  python vision.py --dir <目录> [问题]        批量处理")
    print("  python vision.py --model qwen-vl-max <图片> [问题]")
    print()
    print("环境变量:")
    print("  QWEN_MODEL=qwen-vl-max  默认用更强的模型")
    print()
    print("示例:")
    print('  python vision.py screenshot.png')
    print('  python vision.py photo.jpg "图片里有什么文字？"')
    print("  python vision.py --dir ./screenshots/")
    sys.exit(1)

# 检查 --model 参数
model_override = None
args = sys.argv[1:]
if args[0] == "--model":
    if len(args) < 2:
        print("[ERROR] --model 后面需要模型名 (qwen-vl-plus | qwen-vl-max)")
        sys.exit(1)
    model_override = args[1]
    args = args[2:]

if model_override:
    MODEL = model_override

# 检查 --dir 参数
batch_mode = False
if args and args[0] == "--dir":
    if len(args) < 2:
        print("[ERROR] --dir 后面需要目录路径")
        sys.exit(1)
    dir_path = args[1]
    question = args[2] if len(args) > 2 else "请详细描述这张图片里的内容"
    batch_mode = True

if not batch_mode:
    if not args:
        print("[ERROR] 需要图片路径")
        sys.exit(1)
    image_path = args[0]
    question = args[1] if len(args) > 1 else "请详细描述这张图片里的内容"

# ── 批量模式 ──
if batch_mode:
    if not os.path.isdir(dir_path):
        print(f"[ERROR] 目录不存在: {dir_path}")
        sys.exit(1)

    patterns = ["*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "*.bmp"]
    image_files = []
    for pat in patterns:
        image_files.extend(glob_mod.glob(os.path.join(dir_path, pat), recursive=False))
        image_files.extend(glob_mod.glob(os.path.join(dir_path, pat.upper()), recursive=False))

    image_files = sorted(set(image_files))
    if not image_files:
        print(f"[ERROR] 目录里没找到图片: {dir_path}")
        sys.exit(1)

    print(f"[BATCH] 找到 {len(image_files)} 张图片，模型: {MODEL}")
    total_cost = 0.0
    total_in = 0
    total_out = 0

    for i, img in enumerate(image_files, 1):
        fname = os.path.basename(img)
        print(f"\n{'─' * 60}")
        print(f"[{i}/{len(image_files)}] {fname}")
        print(f"{'─' * 60}")

        answer, usage, fsize = ask_vision(img, question, MODEL)
        print(answer)

        if usage:
            print_cost(usage, MODEL, label=f"{i}/{len(image_files)}")
            in_tok = usage.get("prompt_tokens", 0)
            out_tok = usage.get("completion_tokens", 0)
            total_in += in_tok
            total_out += out_tok
            price = PRICING.get(MODEL, PRICING["qwen-vl-plus"])
            total_cost += (in_tok * price["input"] + out_tok * price["output"]) / 1000

    print(f"\n{'=' * 60}")
    print(f"[批量完成] {len(image_files)} 张图 | 合计入{total_in} 出{total_out} tokens | ¥{total_cost:.6f}")
    print(f"{'=' * 60}")
    sys.exit(0)

# ── 单张模式 ──
if not os.path.exists(image_path):
    print(f"[ERROR] 文件不存在: {image_path}")
    sys.exit(1)

print(f"[LOAD] {image_path}  |  模型: {MODEL}")
print(f"[ASK] {question[:80]}...")

answer, usage, fsize = ask_vision(image_path, question, MODEL)

print("\n" + "=" * 60)
print(answer)
print("=" * 60)

if usage:
    print_cost(usage, MODEL)
