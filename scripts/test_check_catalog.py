"""Run from the repository root with python3 -m unittest discover -s scripts."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class CatalogTest(unittest.TestCase):
    link = "[《信》](./信.md)"

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.script = self.root / "scripts" / "check_catalog.py"
        self.script.parent.mkdir()
        self.script.write_bytes(Path(__file__).with_name(self.script.name).read_bytes())
        (self.root / "信.md").write_text("# 信\n\n今天收到一封信。\n", encoding="utf-8")

    def check(self, body, error=None):
        (self.root / "README.md").write_text("## 阅读\n" + body + "\n", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(self.script)],
            cwd=self.script.parent, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0 if error is None else 1, result.stderr)
        if error is not None:
            self.assertIn(error, result.stderr)

    def test_visible_link_with_note(self):
        self.check(self.link + " · 微小说")

    def test_indented_links(self):
        for spaces in range(4):
            with self.subTest(spaces=spaces):
                indent = " " * spaces
                self.check("\n" + indent + self.link)
                self.check("\n" + indent + "[《信》](旧.md)", "README.md:3: 请使用")

    def test_indented_code_is_not_an_entry(self):
        self.check("\n    " + self.link, "目录缺少 信.md")
        self.check("\n    " + self.link + "\n\n" + self.link)

    def test_hidden_links(self):
        for start, end in [("~~~md", "~~~"), ("````md\n```", "````"), ("<!--", "-->")]:
            with self.subTest(start=start):
                hidden = f"{start}\n{self.link}\n{end}\n"
                self.check(hidden, "目录缺少 信.md")
                self.check(hidden + self.link)

    def test_markers_inside_examples(self):
        self.check("~~~\n<!--\n~~~\n" + self.link)
        self.check("<!--\n~~~\n## 示例\n-->\n" + self.link)

    def test_invalid_entries(self):
        self.check(self.link + "\n" + self.link, "重复收录 2 次")
        self.check("[《信》](./旧.md)", "找不到 旧.md")
        self.check("[《别名》](./信.md)", "一级标题不一致")
        self.check("## 其他\n" + self.link, "目录缺少 信.md")

    def test_excerpts(self):
        self.check(self.link + "\n\n> 今天收到一封信。")
        self.check(self.link + "\n\n> 这句不在正文里。", "摘录在正文里找不到")
        self.check(self.link + "\n\n" + "[《别名》](./旧.md)\n\n> 这句不在正文里。", "找不到 旧.md")

    def test_filename_matches_title(self):
        (self.root / "旧.md").write_text("# 新\n", encoding="utf-8")
        self.check(self.link + "\n[《新》](./旧.md)", "一级标题应为 # 旧")
