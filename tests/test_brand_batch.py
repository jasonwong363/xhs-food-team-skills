"""xhs-brand-note-batch 脚本的确定性测试：临时目录、程序生成的小图，不含客户数据。
运行：python -m unittest tests/test_brand_batch.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "xhs-brand-note-batch" / "scripts"

BRIEF = {
    "store": "老周家土菜馆", "short": "老周家", "city": "示例城",
    "dishes": [{"name": "红烧鱼头", "alias": ["鱼头"]}, {"name": "土鸡锅仔", "alias": ["锅仔"]}],
    "title_rule": {"max_len": 20, "must_any": [["示例城"], ["美食", "旅游"]]},
    "body_keywords": ["示例城美食"],
    "topics_must": ["示例城美食", "老周家土菜馆"], "topics_total": 3,
    "banned": ["最好吃", "第一"],
}


def post(no, title, body, tags, need=None, note=""):
    return {"no": no, "对标标题": "原题", "对标正文": "原文", "改写标题": title, "改写正文": body,
            "话题": tags, "用到的菜": ["红烧鱼头"], "备注": note,
            "需要的图": need or ["封面：门头", "红烧鱼头特写", "一桌菜全家福", "店内环境", "土鸡锅仔特写"]}


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True)


class BrandBatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "客户A"
        w = self.d / "_工作区"
        (w / "parts").mkdir(parents=True)
        (w / "tags").mkdir()
        (w / "brief.json").write_text(json.dumps(BRIEF, ensure_ascii=False), encoding="utf-8")
        good = "来示例城美食打卡，老周家土菜馆的红烧鱼头很香。\n📍老周家土菜馆"
        parts = [post("01", "示例城美食｜这家鱼头太香了", good, ["示例城美食", "老周家土菜馆", "城北聚餐"]),
                 post("02", "示例城美食第一顿就吃它", good, ["示例城美食", "老周家土菜馆", "城北聚餐"], note="放行：第一 顺序"),
                 post("03", "示例城旅游顺路吃的锅仔", good, ["示例城美食", "老周家土菜馆", "锅仔"])]
        (w / "parts" / "part_01.json").write_text(json.dumps(parts, ensure_ascii=False), encoding="utf-8")
        (w / "对标编号.txt").write_text("01\ta.png\n02\tb.png\n03\tc.png\n", encoding="utf-8")
        from PIL import Image
        img = self.d / "04_门店图片"
        img.mkdir()
        cats = ["门头", "门头", "环境", "环境", "全家福", "全家福", "全家福", "菜品", "菜品", "菜品", "菜品", "氛围", "氛围", "明档", "菜品", "菜品"]
        dish = {7: "红烧鱼头", 8: "红烧鱼头", 9: "土鸡锅仔", 10: "土鸡锅仔", 14: "干锅花菜", 15: "干锅花菜"}
        photos, tags = {}, {}
        for i, c in enumerate(cats, 1):
            n = f"{i:03d}"
            p = img / f"{n}.jpg"
            Image.new("RGB", (60, 80), (i * 13 % 255, i * 7 % 255, i * 29 % 255)).save(p)
            photos[n] = str(p)
            tags[n] = {"cat": c, "dish": dish.get(i - 1, ""), "hand": False, "grp": n, "q": ""}
        (w / "photos.json").write_text(json.dumps(photos), encoding="utf-8")
        (w / "tags" / "tags_all.json").write_text(json.dumps(tags, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_check_passes_and_allow(self):
        r = run("merge_check.py", self.d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 个问题", r.stdout)
        self.assertTrue((self.d / "交付" / "全部3篇.json").exists())

    def test_check_catches_problems(self):
        p = self.d / "_工作区" / "parts" / "part_01.json"
        posts = json.loads(p.read_text(encoding="utf-8"))
        posts[0]["改写标题"] = "这家鱼头最好吃了真的真的真的真的真的真的"
        posts[1]["备注"] = ""
        posts[2]["话题"] = ["示例城美食"]
        p.write_text(json.dumps(posts, ensure_ascii=False), encoding="utf-8")
        r = run("merge_check.py", self.d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("禁用词「最好吃」", r.stdout)
        self.assertIn("标题没有「示例城」", r.stdout)
        self.assertIn("禁用词「第一」", r.stdout)
        self.assertIn("话题缺：老周家土菜馆", r.stdout)

    def test_match_no_duplicates_and_review(self):
        self.assertEqual(run("merge_check.py", self.d).returncode, 0)
        r = run("match_images.py", self.d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        plan = json.loads((self.d / "_工作区" / "plan.json").read_text(encoding="utf-8"))
        used = [s["img"] for v in plan.values() for s in v]
        self.assertEqual(len(used), len(set(used)))
        for v in plan.values():
            cats = [s["tag"] for s in v if s["tag"] in ("门头", "环境", "明档")]
            self.assertEqual(len(cats), len(set(cats)))
        r = run("build_review.py", self.d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.d / "交付" / "检查页" / "index.html").exists())
        self.assertTrue((self.d / "交付" / "配图" / "01" / "01.jpg").exists())

    def test_bulk_replace_range(self):
        r = run("bulk_replace.py", self.d, "示例城美食", "示例城城北美食", "--from", "2", "--to", "3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        posts = json.loads((self.d / "_工作区" / "parts" / "part_01.json").read_text(encoding="utf-8"))
        self.assertIn("示例城美食", posts[0]["话题"])
        self.assertIn("示例城城北美食", posts[1]["话题"])
        self.assertIn("示例城城北美食", posts[1]["改写标题"])
        self.assertIn("topics_must", r.stdout)


if __name__ == "__main__":
    unittest.main()
