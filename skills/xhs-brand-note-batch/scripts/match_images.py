"""第 7 步 配图：按每篇「需要的图」从实拍里挑 5–6 张。
规则：全批一张图只用一次；同一篇不放同一连拍组的近似图；门头／环境／明档每篇最多各 1 张；
要某道菜时先找这道菜的单图，没有就找有这道菜的全家福，再没有就用别的菜图替代（会统计出来）。
用法：python3 match_images.py <客户文件夹> [--min 5] [--max 6] [--seed 7]
读：_工作区/tags/*.json、交付/全部N篇.json、brief.json　产出：_工作区/plan.json
"""
import os, sys, glob, re, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import client_dir, brief, work, out, load_json, save_json, die


def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


SCENE = ("门头", "环境", "明档")


def main():
    d = client_dir()
    b = brief(d)
    lo, hi, rnd = arg("--min", 5), arg("--max", 6), random.Random(arg("--seed", 7))
    T = {}
    for f in sorted(glob.glob(work(d, "tags") + "/*.json")):
        T.update(load_json(f) or {})
    if not T:
        die("_工作区/tags/ 里还没有图片标签（第 4 步）")
    allf = sorted(glob.glob(out(d) + "/全部*篇.json"))
    if not allf:
        die("先跑 merge_check.py")
    P = load_json(allf[-1])

    # 连拍组：打标签给的 grp ＋ 相邻 4 张以内、类别和菜都一样的也算一组
    ks = sorted(T)
    par = {k: (T[k].get("grp") if T[k].get("grp") in T else k) for k in ks}
    def fd(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    key = lambda v: v.get("cat", "") if v.get("cat") in SCENE else v.get("cat", "") + "|" + v.get("dish", "")
    for i, a in enumerate(ks):
        for c in ks[i + 1:i + 5]:
            if key(T[a]) == key(T[c]) and fd(a) != fd(c):
                par[fd(a)] = fd(c)
    G = {k: fd(k) for k in ks}

    names = [x["name"] for x in b["dishes"]] + list(b.get("other_dishes", []))
    alias = {}
    for x in b["dishes"]:
        for a in [x["name"]] + x.get("alias", []):
            if a:
                alias[a] = x["name"]
    for n in b.get("other_dishes", []):
        alias[n] = n
    AL = sorted(alias.items(), key=lambda kv: -len(kv[0]))

    def dishes_in(s):
        hit, o = [], []
        for a, n in AL:
            i = s.find(a)
            if i >= 0:
                hit.append((i, n))
        for _, n in sorted(hit):
            if n not in o:
                o.append(n)
        return o

    pool = collections.defaultdict(list)
    for n, v in T.items():
        c = v.get("cat", "其他")
        pool[c].append(n)
        for dn in names:
            if dn and dn in (v.get("dish") or ""):
                pool[("单:" if c == "菜品" else "含:") + dn].append(n)

    def kind(line):
        s = re.sub(r"^封面[:：]", "", line)
        ds = dishes_in(s)
        if re.search("全家福|一桌|满桌|摆满|俯拍一桌", s): return "全家福", ds
        if ds: return "菜", ds
        if re.search("明档|冰柜|点菜|黑板|菜单|现炒|后厨", s): return "明档", []
        if re.search("门头|招牌|店外|门口|景|塔|寺|岛|打包|街", s): return "门头", []
        if re.search("氛围|吃饭|人物|阿姨|端菜|朋友|有人|满座", s): return "氛围", []
        if re.search("环境|大厅|包厢|圆桌|店内|装修", s): return "环境", []
        return "全家福", []

    FALL = {"门头": ["门头", "环境", "明档", "氛围", "全家福", "菜品"], "环境": ["环境", "门头", "明档", "氛围", "全家福", "菜品"],
            "明档": ["明档", "环境", "门头", "氛围", "全家福", "菜品"], "氛围": ["氛围", "全家福", "环境", "菜品"],
            "全家福": ["全家福", "氛围", "菜品"], "菜": ["菜品", "全家福", "氛围"]}
    used = set()
    st = {p["no"]: {"grps": set(), "cats": set(), "slots": []} for p in P}

    def take(no, cands):
        s = st[no]
        c = [x for x in cands if x not in used and G[x] not in s["grps"] and not (T[x].get("cat") in SCENE and T[x]["cat"] in s["cats"])]
        good = [x for x in c if T[x].get("q") != "差"] or c
        if not good:
            return None
        x = rnd.choice(good)
        used.add(x); s["grps"].add(G[x]); s["cats"].add(T[x].get("cat"))
        return x

    def fill(no, line):
        k, ds = kind(line)
        if k == "菜":
            for dn in ds:
                x = take(no, pool["单:" + dn]) or take(no, pool["含:" + dn])
                if x: return dn, x, True
        if k == "全家福":
            for dn in ds:
                x = take(no, [n for n in pool["全家福"] if dn in (T[n].get("dish") or "")])
                if x: return "全家福", x, True
        for c in FALL[k]:
            x = take(no, pool[c])
            if x: return c, x, (c == k or (k == "全家福" and c == "全家福"))
        for c in ("全家福", "氛围", "菜品", "环境", "门头", "明档"):  # 兜底：对应的图用完了，剩下能用的都算（「其他」类不用）
            x = take(no, pool[c])
            if x: return c, x, False
        return None, None, False

    need = {}
    for p in P:
        L = [l for l in (p.get("需要的图") or []) if str(l).strip()]
        L += ["一桌菜全家福", "有人吃饭的氛围", "店内环境", "菜品特写", "菜品特写"][: max(0, lo - len(L))]
        need[p["no"]] = L[:hi]
    order_k = ["门头", "明档", "环境", "菜", "氛围", "全家福"]
    for i in range(hi):  # 一轮补一个位置，稀缺的类先挑，图少的菜分得开
        nos = [p["no"] for p in P if len(need[p["no"]]) > i]
        nos.sort(key=lambda no: (order_k.index(kind(need[no][i])[0]), rnd.random()))
        for no in nos:
            tag, img, exact = fill(no, need[no][i])
            st[no]["slots"].append({"need": need[no][i], "tag": tag, "img": img, "exact": exact})

    plan = {no: [s for s in v["slots"] if s["img"]] for no, v in st.items()}
    save_json(work(d, "plan.json"), plan)
    miss = sum(1 for v in st.values() for s in v["slots"] if not s["img"])
    sub = collections.Counter()
    for v in st.values():
        for s in v["slots"]:
            if s["img"] and not s["exact"]:
                k, ds = kind(s["need"])
                sub[(ds[0] if ds else k) + " → " + str(s["tag"])] += 1
    cnt = collections.Counter(len(v) for v in plan.values())
    print(f"{len(P)} 篇，用图 {len(used)} 张（共 {len(T)} 张，剩 {len(T) - len(used)}），每篇张数：" + "，".join(f"{k}张×{v}篇" for k, v in sorted(cnt.items())))
    if miss: print(f"有 {miss} 个位置没图可配（图不够），那几篇少于 {lo} 张")
    if sub: print("用替代图的：" + "；".join(f"{k} {v} 处" for k, v in sub.most_common()))
    print("→ _工作区/plan.json；下一步 build_review.py")


if __name__ == "__main__":
    main()
