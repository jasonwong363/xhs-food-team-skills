"""第 6 步 合并自检：把 _工作区/parts/*.json 合并成 交付/全部N篇.json，逐篇检查。
用法：python3 merge_check.py <客户文件夹>
检查：篇号齐不齐、对标原文抄了没有、标题字数和必带词、店名全称、正文关键词、话题（必带、个数、不重复）、禁用词、需要的图。
误报（比如「第一顿」里的「第一」）：在那篇「备注」里写「放行：第一 理由」，脚本就不再拦这个词。
"""
import os, sys, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, brief, work, out, load_json, save_json, vis_len, die

NEED = ["no", "对标标题", "对标正文", "改写标题", "改写正文", "话题", "需要的图"]


def check(p, b):
    iss = []
    note = p.get("备注", "") or ""
    allow = set(re.findall(r"放行[:：]\s*(\S+)", note))
    for k in NEED:
        if not p.get(k):
            iss.append(f"缺「{k}」")
    t, x, g = p.get("改写标题", ""), p.get("改写正文", ""), p.get("话题", []) or []
    tr = b["title_rule"]
    if t and vis_len(t) > tr["max_len"]:
        iss.append(f"标题 {vis_len(t)} 字，超过 {tr['max_len']}")
    for grp in tr.get("must_any", []):
        if t and not any(w in t for w in grp):
            iss.append("标题没有「" + "／".join(grp) + "」")
    if b.get("store") and x and b["store"] not in x:
        iss.append(f"正文没有店名全称「{b['store']}」")
    if b["body_keywords"] and x and not any(w in t + x for w in b["body_keywords"]):
        iss.append("正文没有关键词（" + "／".join(b["body_keywords"]) + "）")
    g2 = [str(s).lstrip("#").strip() for s in g]
    miss = [m for m in b["topics_must"] if m not in g2]
    if miss:
        iss.append("话题缺：" + "、".join(miss))
    if len(g2) != b["topics_total"]:
        iss.append(f"话题 {len(g2)} 个，要 {b['topics_total']} 个")
    if len(set(g2)) != len(g2):
        iss.append("话题有重复")
    if any(str(s).startswith("#") for s in g):
        iss.append("话题不要带 #")
    if re.search(r"(^|\n)\s*#\S", x):
        iss.append("正文里写了话题（话题放「话题」字段）")
    for w in b["banned"]:
        if w and w in t + x and w not in allow:
            iss.append(f"禁用词「{w}」")
    if len(p.get("需要的图") or []) < 3:
        iss.append("需要的图少于 3 行")
    return iss


def main():
    d = client_dir()
    b = brief(d)
    parts = sorted(glob.glob(work(d, "parts") + "/*.json"))
    if not parts:
        die("_工作区/parts/ 里还没有改写稿")
    P, dup = {}, []
    for f in parts:
        for p in load_json(f) or []:
            no = f"{int(str(p.get('no', '0'))):02d}"
            p["no"] = no
            if no in P:
                dup.append(no)
            P[no] = p
    want = [l.split("\t")[0] for l in open(work(d, "对标编号.txt"), encoding="utf-8") if l.strip()] if os.path.exists(work(d, "对标编号.txt")) else sorted(P)
    lack = [n for n in want if n not in P]
    extra = [n for n in P if n not in want]
    allp = [P[n] for n in sorted(P)]
    save_json(out(d, f"全部{len(allp)}篇.json"), allp)

    bad = 0
    for p in allp:
        iss = check(p, b)
        if iss:
            bad += 1
            print(f"{p['no']}：" + "；".join(iss))
    titles = [p.get("改写标题", "") for p in allp]
    same = sorted({t for t in titles if titles.count(t) > 1 and t})
    heads = {}
    for p in allp:
        h = (p.get("改写正文", "") or "")[:8]
        heads.setdefault(h, []).append(p["no"])
    print("\n—— 汇总 ——")
    print(f"合并 {len(allp)} 篇 → 交付/全部{len(allp)}篇.json")
    if lack: print("缺篇：" + "、".join(lack))
    if extra: print("对标编号里没有的篇：" + "、".join(extra))
    if dup: print("重复篇号（后面的覆盖前面的）：" + "、".join(dup))
    if same: print("标题重复：" + " ／ ".join(same))
    rep = {h: v for h, v in heads.items() if len(v) >= 3 and h.strip()}
    if rep: print("开头雷同（前 8 个字一样，≥3 篇）：" + "；".join(f"「{h}」{','.join(v)}" for h, v in rep.items()))
    n_issue = bad + len(lack) + len(dup) + len(same)
    print(f"{'✓ 0 个问题' if not n_issue else f'✗ {bad} 篇有问题，缺 {len(lack)} 篇'}")
    sys.exit(0 if not n_issue else 2)


if __name__ == "__main__":
    main()
