"""第 2 步之后：给每篇定一道「主推菜」，按推荐菜轮换，避免几十篇扎堆写同一道菜。
用法：python3 assign_leads.py <客户文件夹> [--skip 菜名,菜名]   （--skip：没有实拍图的菜不当主推菜）
产出：_工作区/主推菜.txt（「01 红烧鱼头」一行一篇）
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, brief, work, die


def main():
    d = client_dir()
    b = brief(d)
    skip = set()
    if "--skip" in sys.argv:
        skip = set(sys.argv[sys.argv.index("--skip") + 1].replace("，", ",").split(","))
    dishes = [x["name"] for x in b["dishes"] if x["name"] not in skip]
    if not dishes:
        die("资料卡里没有推荐菜")
    p = work(d, "对标编号.txt")
    if not os.path.exists(p):
        die("先跑 check_inputs.py")
    nos = [l.split("\t")[0] for l in open(p, encoding="utf-8") if l.strip()]
    lines = [f"{no} {dishes[i % len(dishes)]}" for i, no in enumerate(nos)]
    open(work(d, "主推菜.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"{len(nos)} 篇，{len(dishes)} 道菜轮换 → _工作区/主推菜.txt")
    print("对标明显要别的菜（比如对标主打鱼）可以换，换了在那篇备注里写。")


if __name__ == "__main__":
    main()
