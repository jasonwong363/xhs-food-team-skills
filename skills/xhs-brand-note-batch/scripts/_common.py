"""品宣贴整批改写：脚本共用的小工具（找文件夹、读资料卡、读写 JSON）。只依赖 Pillow 和标准库；xlsx 用 openpyxl（没有就跳过）。"""
import json, os, re, sys, glob, subprocess, hashlib

IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif")
SUB_KEYS = [("info", ("资料", "需求", "brief", "info")), ("bench", ("对标", "爆文", "bench")),
            ("review", ("评价", "评论", "点评", "review")), ("photo", ("图片", "实拍", "修图", "素材", "photo"))]


def die(msg):
    print("✗ " + msg)
    sys.exit(1)


def client_dir():
    if len(sys.argv) < 2:
        die("用法：python3 脚本.py <客户文件夹>")
    d = os.path.abspath(os.path.expanduser(sys.argv[1]))
    if not os.path.isdir(d):
        die(f"找不到文件夹：{d}")
    return d


def work(d, *p):
    x = os.path.join(d, "_工作区", *p)
    os.makedirs(os.path.dirname(x) if p and "." in p[-1] else x, exist_ok=True)
    return x


def out(d, *p):
    x = os.path.join(d, "交付", *p)
    os.makedirs(os.path.dirname(x) if p and "." in p[-1] else x, exist_ok=True)
    return x


def subfolders(d):
    """认出四个子文件夹：先按名字里的关键词，认不出的按排序顺序补。"""
    subs = sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)) and x not in ("_工作区", "交付") and not x.startswith("."))
    found = {}
    for key, words in SUB_KEYS:
        for s in subs:
            if s not in found.values() and any(w.lower() in s.lower() for w in words):
                found[key] = s
                break
    rest = [s for s in subs if s not in found.values()]
    for key, _ in SUB_KEYS:
        if key not in found and rest:
            found[key] = rest.pop(0)
    return {k: os.path.join(d, v) for k, v in found.items()}


def files_in(folder, exts=IMG_EXT):
    """递归找文件（网盘下载常多套一层同名文件夹）。按路径排序。"""
    out_ = []
    for root, _, fs in os.walk(folder):
        for f in fs:
            if f.lower().endswith(exts) and not f.startswith("."):
                out_.append(os.path.join(root, f))
    return sorted(out_)


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_json(p, default=None):
    if not os.path.exists(p):
        return default
    t = open(p, encoding="utf-8").read()
    try:
        return json.loads(t)
    except ValueError:
        t2 = re.sub(r"(?<![:\"'])//[^\n]*", "", t)  # 模板里的 // 注释（网址里的 :// 不动）
        return json.loads(t2)


def save_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def brief(d):
    b = load_json(work(d, "brief.json"))
    if not b:
        die("还没有 _工作区/brief.json：先按 references/01-商家资料卡模板.md 填好商家资料卡")
    b.setdefault("title_rule", {})
    b["title_rule"].setdefault("max_len", 20)
    b.setdefault("banned", ["最好吃", "第一名", "天花板", "全网最", "必吃榜"])
    for k in ("dishes", "topics_must", "body_keywords", "stores", "spots"):
        b.setdefault(k, [])
    b.setdefault("topics_total", 10)
    for x in b["dishes"]:
        x.setdefault("alias", [])
    return b


def vis_len(s):
    """标题字数：一个 emoji 算 1 个（去掉变体选择符和连接符），小红书表情码 [强] 算 1 个。"""
    s = re.sub(r"\[[^\[\]]{1,4}\]", "#", s)
    s = re.sub("[︎️‍]", "", s)
    s = re.sub("[\U0001F3FB-\U0001F3FF]", "", s)
    return len(s)


def open_image(p, cache_dir=None):
    """打开图片并按 EXIF 转正；heic 先用 macOS 自带 sips 转 jpg（装了 pillow-heif 也行）。"""
    from PIL import Image, ImageOps
    if p.lower().endswith((".heic", ".heif")):
        try:
            import pillow_heif  # noqa
            pillow_heif.register_heif_opener()
        except ImportError:
            cache_dir = cache_dir or os.path.join(os.path.dirname(p), "_heic_jpg")
            os.makedirs(cache_dir, exist_ok=True)
            jp = os.path.join(cache_dir, os.path.splitext(os.path.basename(p))[0] + ".jpg")
            if not os.path.exists(jp):
                subprocess.run(["sips", "-s", "format", "jpeg", p, "--out", jp], check=True, capture_output=True)
            p = jp
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")
