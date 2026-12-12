"""第 7 步 出图和检查页：按 plan.json 把配图裁成 1080×1440 存到 交付/配图/NN/，
做 交付/检查页/index.html（左改写、右对标、下配图），再出 交付/品宣N篇.xlsx。
用法：python3 build_review.py <客户文件夹>
"""
import os, sys, glob, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, brief, work, out, load_json, save_json, open_image, die

W, H = 1080, 1440


def crop34(im):
    from PIL import Image
    r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((l, t, l + W, t + H))


def main():
    d = client_dir()
    b = brief(d)
    allf = sorted(glob.glob(out(d) + "/全部*篇.json"))
    if not allf:
        die("先跑 merge_check.py")
    P = load_json(allf[-1])
    plan = load_json(work(d, "plan.json"), {})
    photos = load_json(work(d, "photos.json"), {})
    ref = {}
    if os.path.exists(work(d, "对标编号.txt")):
        ref = dict(l.rstrip("\n").split("\t", 1) for l in open(work(d, "对标编号.txt"), encoding="utf-8") if "\t" in l)
    cache = work(d, "heic_jpg")
    page_dir = out(d, "检查页")
    os.makedirs(os.path.join(page_dir, "t"), exist_ok=True)

    E = html.escape
    cards = []
    for p in P:
        no = p["no"]
        pd = out(d, "配图", no)
        os.makedirs(pd, exist_ok=True)
        for f in glob.glob(pd + "/*.jpg"):
            os.remove(f)
        ths = []
        for i, s in enumerate(plan.get(no, []), 1):
            im = crop34(open_image(photos[s["img"]], cache))
            im.save(f"{pd}/{i:02d}.jpg", quality=88, optimize=True)
            t = im.copy(); t.thumbnail((240, 320))
            tn = f"t/{no}_{i}.jpg"; t.save(os.path.join(page_dir, tn), quality=75)
            ths.append((tn, s, i))
        p["配图"] = [{"文件": f"配图/{no}/{i:02d}.jpg", "图片编号": s["img"], "图里是": s["tag"], "要的图": s["need"], "替代": not s.get("exact", True)} for tn, s, i in ths]
        rn = ""
        if ref.get(no) and os.path.exists(ref[no]):
            r = open_image(ref[no], cache); r.thumbnail((900, 900)); rn = f"t/ref_{no}.jpg"; r.save(os.path.join(page_dir, rn), quality=80)
        imgs = "".join(f'<figure><a href="../配图/{no}/{i:02d}.jpg" target="_blank"><img src="{tn}" loading="lazy"></a><figcaption>{"封面 · " if i == 1 else ""}{E(str(s["tag"] or ""))}{" <b class=sub>替代</b>" if not s.get("exact", True) else ""}<br><span>{E(s["need"][:26])}</span><br><span class="id">#{s["img"]}</span></figcaption></figure>' for tn, s, i in ths)
        note = E(p.get("备注", "") or "").replace("\n", "<br>")
        cards.append(f'''<section class="card" id="p{no}"><header><b>{no}</b><h2>{E(p.get("改写标题", ""))}</h2><label><input type="checkbox" data-no="{no}"> 没问题</label></header>
<div class="cols"><div><pre>{E(p.get("改写正文", ""))}</pre><p class="tags">{" ".join("#" + E(str(t).lstrip("#")) for t in p.get("话题", []))}</p><p class="meta">用到的菜：{E("、".join(p.get("用到的菜", []) or []))}</p>{f'<p class="note">备注：{note}</p>' if note else ""}</div>
<details class="old"><summary>对标：{E(p.get("对标标题", ""))}　<small>{E(p.get("对标数据", ""))} · {E(p.get("对标类型", ""))}</small></summary>{f'<img src="{rn}" loading="lazy">' if rn else ""}<pre>{E(p.get("对标正文", ""))}</pre></details></div>
<div class="imgs">{imgs}</div></section>''')
    save_json(allf[-1], P)
    store = b.get("short") or b.get("store", "")
    page = f'''<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(store)}品宣检查</title><style>
:root{{--bg:#f6f5f2;--card:#fff;--ink:#222;--mute:#777;--line:#e4e1da;--acc:#c0392b}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1b1b1a;--card:#262624;--ink:#eee;--mute:#999;--line:#3a3936}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
.top{{position:sticky;top:0;background:var(--bg);padding:12px 16px;border-bottom:1px solid var(--line);z-index:2;display:flex;gap:12px;flex-wrap:wrap;align-items:center}}
.top h1{{font-size:18px;margin:0}}.top span{{color:var(--mute);font-size:13px}}
main{{max-width:1100px;margin:auto;padding:16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:18px}}
.card header{{display:flex;gap:10px;align-items:baseline}}.card header b{{color:var(--acc);font-size:20px}}h2{{font-size:17px;margin:0;flex:1}}
.cols{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;margin-top:8px}}@media(max-width:760px){{.cols{{grid-template-columns:minmax(0,1fr)}}}}
pre{{white-space:pre-wrap;font:inherit;margin:0}}.tags{{color:#2a6fb0;font-size:13px}}.meta{{font-size:13px;color:var(--mute)}}
.note{{font-size:13px;background:rgba(192,57,43,.08);padding:6px 8px;border-radius:6px}}
.old{{font-size:13px;color:var(--mute)}}.old img{{max-width:100%;border-radius:6px;margin:6px 0}}
.imgs{{display:flex;gap:8px;overflow-x:auto;margin-top:12px}}figure{{margin:0;flex:0 0 150px}}figure img{{width:150px;height:200px;object-fit:cover;border-radius:6px;display:block}}
figcaption{{font-size:12px}}figcaption span{{color:var(--mute)}}.id{{font-family:monospace}}.sub{{color:var(--acc);font-weight:500}}
</style></head><body><div class="top"><h1>{E(store)} 品宣 {len(P)} 篇 · 检查</h1><span>左：改写稿　右：对标（点开看原图）　下：配图（第 1 张是封面；灰字是稿子要的图，标「替代」的是没有对应菜图、用了别的图）</span><span id="cnt"></span></div><main>{"".join(cards)}</main>
<script>const K="rv_{E(store)}";let ok={{}};try{{ok=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const cnt=()=>document.getElementById("cnt").textContent="已勾 "+Object.values(ok).filter(Boolean).length+" / {len(P)}";
document.querySelectorAll("input[data-no]").forEach(c=>{{c.checked=!!ok[c.dataset.no];c.onchange=()=>{{ok[c.dataset.no]=c.checked;try{{localStorage.setItem(K,JSON.stringify(ok))}}catch(e){{}}cnt()}}}});cnt();</script></body></html>'''
    open(os.path.join(page_dir, "index.html"), "w", encoding="utf-8").write(page)

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        wb = Workbook(); ws = wb.active; ws.title = "品宣稿"
        head = ["编号", "对标标题", "改写标题", "改写正文", "话题", "完整文案（复制用）", "需要的图", "配图", "备注"]
        ws.append(head)
        for p in P:
            tags = " ".join("#" + str(t).lstrip("#") for t in p.get("话题", []))
            ws.append([p["no"], p.get("对标标题", ""), p.get("改写标题", ""), p.get("改写正文", ""), tags,
                       f'{p.get("改写标题", "")}\n\n{p.get("改写正文", "")}\n\n{tags}', "\n".join(p.get("需要的图", []) or []),
                       "\n".join(x["文件"] for x in p.get("配图", [])), p.get("备注", "")])
        for c, w in zip("ABCDEFGHI", (6, 28, 28, 60, 30, 60, 30, 20, 30)):
            ws.column_dimensions[c].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for c in ws[1]:
            c.font = Font(bold=True)
        ws.freeze_panes = "A2"
        xp = out(d, f"品宣{len(P)}篇.xlsx"); wb.save(xp)
        print(f"→ {xp}")
    except ImportError:
        print("（没装 openpyxl，跳过 xlsx）")
    n_sub = sum(1 for p in P for x in p.get("配图", []) if x["替代"])
    print(f"→ 交付/配图/（{sum(len(p.get('配图', [])) for p in P)} 张）、交付/检查页/index.html；用替代图 {n_sub} 处（检查页标红）")


if __name__ == "__main__":
    main()
