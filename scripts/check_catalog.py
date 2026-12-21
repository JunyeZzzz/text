"""Check the reading index in README.md. Run with Python 3 from any directory."""

import re
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}(?!`)|~{3,})(.*)$")
ENTRY = re.compile(r"^\[《([^》]+)》\]\(\./([^/()]+\.md)\)")


def main():
    stories = {path.name: path for path in ROOT.glob("*.md") if path.name != "README.md"}
    entries = defaultdict(list)
    errors = []
    in_comment = False
    reading = False
    open_fence = ""
    pending = None  # (number, title, story text) waiting for its excerpt

    for number, line in enumerate((ROOT / "README.md").read_text(encoding="utf-8").splitlines(), 1):
        fence = FENCE.match(line)
        if open_fence:
            if fence:
                marker, suffix = fence.groups()
                if marker.startswith(open_fence) and not suffix.strip():
                    open_fence = ""
            continue
        if in_comment or re.match(r"^ {0,3}<!--", line):
            in_comment = "-->" not in line
            continue
        if fence:
            marker, suffix = fence.groups()
            if marker[0] == "~" or "`" not in suffix:
                open_fence = marker
                continue

        if line.startswith("## ") or line == "---":
            reading = line == "## 阅读"
        if pending and line.startswith(">"):
            _, title_, text = pending
            pending = None
            excerpt = line.lstrip(">").strip()
            if excerpt and excerpt not in text:
                errors.append(f"README.md:{number}: 《{title_}》的摘录在正文里找不到")
            continue
        if line.strip():
            pending = None
        if not reading or not line.startswith("[《"):
            continue
        match = ENTRY.match(line)
        if not match:
            errors.append(f"README.md:{number}: 请使用 [《篇名》](./文件名.md)")
            continue

        title, filename = match.groups()
        entries[filename].append(number)
        if filename not in stories:
            errors.append(f"README.md:{number}: 找不到 {filename}")
            continue

        text = stories[filename].read_text(encoding="utf-8")
        if text.splitlines()[:1] != [f"# {title}"]:
            errors.append(f"README.md:{number}: 《{title}》与 {filename} 的一级标题不一致")
        pending = (number, title, text)

    for filename, path in sorted(stories.items()):
        first = path.read_text(encoding="utf-8").splitlines()[:1]
        if first != [f"# {path.stem}"]:
            errors.append(f"{filename}: 一级标题应为 # {path.stem}，与文件名一致")

    for filename in sorted(stories.keys() - entries.keys()):
        errors.append(f"README.md: 目录缺少 {filename}")
    for filename, lines in entries.items():
        if len(lines) > 1:
            numbers = "、".join(map(str, lines))
            errors.append(f"README.md: {filename} 重复收录 {len(lines)} 次（第 {numbers} 行）")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"阅读目录校验通过（{len(stories)} 个文件）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
