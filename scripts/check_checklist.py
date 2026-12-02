#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""极简校验脚本：解析 docs/reject-checklist.md，自证清单满足验收标准。

断言：
1) 驳回类型数量 >= 8（三级标题形如 "### R01 类目不符"）；
2) 每种类型四段齐全且非空：典型表现、自查方法、修改方式、申诉材料要点。

全部通过时打印 CHECKLIST_OK 并以退出码 0 结束；否则打印缺陷明细并以非 0 退出。
可选参数 --doc <路径> 指定待校验文档（默认 docs/reject-checklist.md），仅用于自测。
"""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOC = REPO_ROOT / "docs" / "reject-checklist.md"

MIN_TYPES = 8
SECTIONS = ["典型表现", "自查方法", "修改方式", "申诉材料要点"]

TYPE_RE = re.compile(r"^###\s+(R\d+)\s+(.+?)\s*$")


def parse_types(text):
    """按三级标题切分每个驳回类型，返回 [(code, title, body), ...]。"""
    types = []
    cur = None
    buf = []
    for line in text.splitlines():
        m = TYPE_RE.match(line)
        if m:
            if cur is not None:
                types.append((cur[0], cur[1], "\n".join(buf)))
            cur = (m.group(1), m.group(2))
            buf = []
        elif line.startswith("## ") and cur is not None:
            types.append((cur[0], cur[1], "\n".join(buf)))
            cur = None
            buf = []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        types.append((cur[0], cur[1], "\n".join(buf)))
    return types


def section_content(body, name):
    """取出某段（以 **名称**： 引导）到下一段或结尾之间的非空内容。"""
    pattern = re.compile(
        r"\*\*" + re.escape(name) + r"\*\*\s*[:：]\s*(.*?)(?=\n\*\*[^*]+\*\*\s*[:：]|\Z)",
        re.S,
    )
    m = pattern.search(body)
    if not m:
        return None
    return m.group(1).strip()


def main(argv):
    doc_path = DEFAULT_DOC
    if "--doc" in argv:
        i = argv.index("--doc")
        if i + 1 >= len(argv):
            print("用法错误：--doc 需要一个路径参数")
            return 2
        doc_path = Path(argv[i + 1]).resolve()

    if not doc_path.exists():
        print("CHECKLIST_FAIL: 找不到文档 " + doc_path.name)
        return 1

    text = doc_path.read_text(encoding="utf-8")
    types = parse_types(text)

    problems = []
    if len(types) < MIN_TYPES:
        problems.append("驳回类型数量 %d < 要求 %d" % (len(types), MIN_TYPES))

    for code, title, body in types:
        for sec in SECTIONS:
            content = section_content(body, sec)
            if content is None:
                problems.append("%s(%s) 缺少段落：%s" % (code, title, sec))
            elif len(content) < 2:
                problems.append("%s(%s) 段落内容为空：%s" % (code, title, sec))

    print("文档：%s" % doc_path.name)
    print("驳回类型数量：%d（要求 >= %d）" % (len(types), MIN_TYPES))
    for code, title, _ in types:
        print("  - %s %s" % (code, title))

    if problems:
        print("CHECKLIST_FAIL: 共 %d 个缺陷" % len(problems))
        for p in problems:
            print("  * " + p)
        return 1

    print("CHECKLIST_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
