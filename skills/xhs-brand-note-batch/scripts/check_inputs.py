"""第 1 步 盘点：认出四个子文件夹，给对标截图编号，门店图片去重、编号、做联系表。
用法：python3 check_inputs.py <客户文件夹>
产出：_工作区/对标编号.txt、_工作区/photos.json、_工作区/sheets/sNN.jpg
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, subfolders, files_in, md5, work, save_json, open_image, IMG_EXT

PER_SHEET = 20


def main():
    d = client_dir()
    sub = subfolders(d)
    names = {"info": "商家资料", "bench": "对标笔记", "review": "客户评价", "photo": "门店图片"}
    for k, n in names.items():
        print(f"{n:6}：{os.path.basename(sub[k]) if k in sub else '没找到！'}")
    miss = [names[k] for k in names if k not in sub]
    if miss:
        print("✗ 缺：" + "、".join(miss) + "。请用户补齐再继续。")
        sys.exit(1)

    info = files_in(sub["info"], (".txt", ".md", ".docx", ".pdf", ".xlsx") + IMG_EXT)
    bench = files_in(sub["bench"])
    review = files_in(sub["review"])
    photos = files_in(sub["photo"])
    print(f"\n商家资料 {len(info)} 个文件 · 对标 {len(bench)} 张 · 评价 {len(review)} 张 · 门店图片 {len(photos)} 张")

    with open(work(d, "对标编号.txt"), "w", encoding="utf-8") as f:
        for i, p in enumerate(bench, 1):
            f.write(f"{i:02d}\t{p}\n")
    with open(work(d, "评价截图.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(review) + "\n")

    seen, idx, dup = {}, {}, 0
    for p in photos:
        h = md5(p)
        if h in seen:
            dup += 1
            continue
        seen[h] = p
        idx[f"{len(idx) + 1:03d}"] = p
    save_json(work(d, "photos.json"), idx)
    print(f"图片去重后 {len(idx)} 张（重复 {dup} 张）→ _工作区/photos.json")

    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
    except OSError:
        font = ImageFont.load_default()
    sheets = work(d, "sheets")
    cache = work(d, "heic_jpg")
    items = list(idx.items())
    for k in range(0, len(items), PER_SHEET):
        sheet = Image.new("RGB", (5 * 310, 4 * 340), "white")
        dr = ImageDraw.Draw(sheet)
        for j, (n, p) in enumerate(items[k:k + PER_SHEET]):
            try:
                im = open_image(p, cache)
            except Exception as e:  # 坏图也要占位，编号不能乱
                print(f"  ！{n} 打不开：{e}")
                continue
            im.thumbnail((300, 300))
            x, y = (j % 5) * 310, (j // 5) * 340
            sheet.paste(im, (x + 5 + (300 - im.width) // 2, y + 38 + (300 - im.height) // 2))
            dr.text((x + 8, y), n, fill="red", font=font)
        sheet.save(os.path.join(sheets, f"s{k // PER_SHEET + 1:02d}.jpg"), quality=85)
    ns = (len(items) + PER_SHEET - 1) // PER_SHEET
    print(f"联系表 {ns} 张 → _工作区/sheets/（每张 {PER_SHEET} 个，左上角红字是图片编号）")
    print(f"\n下一步：按 references/01 填 _工作区/brief.json；做 {len(bench)} 篇（对标有几张就做几篇）。")


if __name__ == "__main__":
    main()
