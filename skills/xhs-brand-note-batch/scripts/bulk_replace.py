"""回改：整批换一个词（标题、正文、话题一起换），可以只换某个篇号范围。
用法：python3 bulk_replace.py <客户文件夹> 旧词 新词 [--from 16] [--to 50]
改的是 _工作区/parts/*.json（改稿的原件，改前每个文件备份一份 .bak）；改完跑 merge_check.py 重新合并检查。
换完超字数的标题会列出来，手动删标点或虚词。已经发布的篇（客户说不动的）用 --from/--to 排除。已经上传到外部派单系统的要另外同步（见 references/06）。
"""
import os, sys, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, brief, work, load_json, save_json, vis_len, die


def main():
    d = client_dir()
    if len(sys.argv) < 4:
        die("用法：bulk_replace.py <客户文件夹> 旧词 新词 [--from N] [--to N]")
    old, new = sys.argv[2], sys.argv[3]
    lo = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
    hi = int(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 10 ** 6
    b = brief(d)
    parts = sorted(glob.glob(work(d, "parts") + "/*.json"))
    if not parts:
        die("_工作区/parts/ 里没有改写稿")
    n_t = n_x = n_g = 0
    long_ = []
    for f in parts:
        P = load_json(f) or []
        ch = False
        for p in P:
            if not lo <= int(str(p.get("no", 0))) <= hi:
                continue
            if old in p.get("改写标题", ""):
                p["改写标题"] = p["改写标题"].replace(old, new); n_t += 1; ch = True
            if old in p.get("改写正文", ""):
                p["改写正文"] = p["改写正文"].replace(old, new); n_x += 1; ch = True
            tg = [new if str(t).lstrip("#") == old else t for t in p.get("话题", [])]
            if tg != p.get("话题", []):
                p["话题"] = tg; n_g += 1; ch = True
            if vis_len(p.get("改写标题", "")) > b["title_rule"]["max_len"]:
                long_.append(f'{p["no"]}（{vis_len(p["改写标题"])} 字）{p["改写标题"]}')
        if ch:
            shutil.copy(f, f + ".bak")
            save_json(f, P)
    print(f"第 {lo} 篇起到第 {hi if hi < 10 ** 6 else '最后'} 篇：标题换了 {n_t} 篇，正文 {n_x} 篇，话题 {n_g} 篇（改过的 part 文件都留了 .bak）")
    if long_:
        print("超字数的标题（手动改 parts 里对应那篇）：\n  " + "\n  ".join(long_))
    if old in b.get("topics_must", []):
        print(f"提醒：资料卡 topics_must 里还是「{old}」，记得改成「{new}」，不然 merge_check 会报缺话题。")
    print("下一步：python3 merge_check.py <客户文件夹>")


if __name__ == "__main__":
    main()
