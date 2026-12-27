"""在图书全文中按关键词检索，输出命中位置所在的 PDF 页码与上下文。

用法:
    python -I find.py "关键词" [-C 上下文行数] [-c 章节号] [-i] [-m 最大命中数]

    关键词可用 "|" 分隔表示"或"，例如 "KV Cache|Prompt Cache" 会命中任一。
    -c 限定章节，例如 -c 2 只搜第 2 章，-c preface 只搜前言；默认搜全书。
    -i 忽略大小写。

输出格式: 每条命中先打印 "p<PDF页码>(印刷<M>) L<行号>: <该行>"，再打印上下文。
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PAGE_MARK = re.compile(r"^======== PDF 第 (\d+) 页 / 印刷页码 (-?\d+) ========")

# 键是书的章节号；前言/封面/后记用字符串键
CHAPTER_FILES = {
    "front": "00_封面与版权.md", "preface": "01_前言.md",
    1: "02_第1章_AI_Agent入门.md", 2: "03_第2章_上下文工程.md",
    3: "04_第3章_用户记忆和知识库.md", 4: "05_第4章_工具.md",
    5: "06_第5章_Coding_Agent与通用Agent.md", 6: "07_第6章_交互.md",
    7: "08_第7章_Agent的评估.md", 8: "09_第8章_模型后训练.md",
    9: "10_第9章_Agent的持续进化.md", 10: "11_第10章_多Agent协作.md",
    "back": "12_后记与附录.md",
}


def scan_file(path, pattern, ctx, max_hits):
    lines = path.read_text(encoding="utf-8").splitlines()
    pages = []  # 每行所属的 (pdf页, 印刷页)
    cur = (None, None)
    for ln in lines:
        m = PAGE_MARK.match(ln)
        if m:
            cur = (int(m.group(1)), int(m.group(2)))
        pages.append(cur)

    hits = 0
    for i, ln in enumerate(lines):
        if pattern.search(ln):
            hits += 1
            pdf, printed = pages[i]
            head = f"p{pdf}(印刷{printed}) L{i+1}"
            print(f"\n--- {head} ---")
            lo, hi = max(0, i - ctx), min(len(lines), i + ctx + 1)
            for j in range(lo, hi):
                mark = ">>" if j == i else "  "
                print(f"{mark} {lines[j]}")
            if hits >= max_hits:
                print(f"\n(已达最大命中数 {max_hits}，停止)")
                break
    return hits


def main():
    ap = argparse.ArgumentParser(description="图书全文关键词检索")
    ap.add_argument("keyword", help="关键词，多个用 | 分隔")
    ap.add_argument("-C", type=int, default=2, help="上下文行数，默认 2")
    ap.add_argument("-c", "--chapter", help="限定章节：1-10 为章号，preface/back 为前言/后记，默认全书")
    ap.add_argument("-i", "--ignore-case", action="store_true", help="忽略大小写")
    ap.add_argument("-m", "--max-hits", type=int, default=30, help="每个文件最多命中数，默认 30")
    a = ap.parse_args()

    flags = re.IGNORECASE if a.ignore_case else 0
    try:
        pattern = re.compile(a.keyword, flags)
    except re.error as e:
        sys.exit(f"关键词正则无效: {e}")

    if a.chapter is not None:
        key = int(a.chapter) if a.chapter.isdigit() else a.chapter
        if key not in CHAPTER_FILES:
            sys.exit("章节需为 1-10 的章号，或 preface / back")
        files = [HERE / CHAPTER_FILES[key]]
    else:
        files = [HERE / CHAPTER_FILES[k] for k in sorted(CHAPTER_FILES)]

    total = 0
    for f in files:
        if not f.exists():
            continue
        n = scan_file(f, pattern, a.C, a.max_hits)
        if n and a.chapter is None:
            print(f"\n===== 以上来自 {f.name}，共 {n} 处 =====")
        total += n
    print(f"\n合计命中 {total} 处")


if __name__ == "__main__":
    main()
