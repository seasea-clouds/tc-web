# -*- coding: utf-8 -*-
"""P107 近形对跨篇语料过滤器：「异义最小对」过滤的可执行形态（REG344 建议）。

为什么需要它：P107 在 info 档（v2140）只进报告清单不阻断，但 48 语长法规
一次仍报出 58 条量级候选（REG344 实测逐语回读全部 KEEP），人工裁定负担随
篇目线性增长。建议原文要的过滤是「两个词形各自在语料/契约中出现过且语义域
不同则降级」——判据插件只看得到当前篇目（core 零稿件判据、A9 分层），跨篇
语料计数只能放工具层。

口径（工具是候选生成器非结论，与 family_probe/pair_separability 同则）：
  对本篇每语的 P107 近形对 (hi, lo)，在**全库其余篇目**同语向正文里分别
  计数出现篇数/次数：
    两侧跨篇篇数都 >= --min-corpus（默认 2）→ `keep?`：两个词形都是真实
    存在的写法（不是改稿漏改的错拼），疑似合法异形/异义对，倾向批量登记
    `P107|keep|<lang>`；
    否则 → `review`：低频侧可能确为错拼（如 REG334 的 tiedanto 只在本篇
    出现），须逐语直读。

契约沉淀（`P107|keep|<lang>` = `高频形|低频形`）仍走 `glossary update`，
本工具不写库。

用法：
    python submit.py tools near_pair_corpus --slug REG338-import-fruit-...
    python submit.py tools near_pair_corpus --path submission/insights/A-01-...
        [--langs ru,de] [--min-corpus 2] [--out tmp/p107_corpus.tsv]
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import argparse
import glob
import importlib.util
import io
import os
import re
import sys

try:
    from tools._common import KIT_DIR as KIT
except ImportError:      # 臂动态加载/直接运行无包上下文：回落本地推导（同值）
    KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(KIT)
sys.path.insert(0, KIT)

from tools import require_entry  # noqa: E402

NAME = "near_pair_corpus"


def _load_p107():
    """按路径加载 plugins/language-term-near-miss.py（连字符模块名）。

    判据逻辑单一真源：近形判定直接复用 P107 的 _near/near_pairs，
    本工具不复制算法（复制会漂移）。
    """
    spec = importlib.util.spec_from_file_location(
        "_p107", os.path.join(KIT, "plugins", "language-term-near-miss.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _article_langs(base):
    """→ [(lang, mdx_path)]；zh 母版不参与（近形对只看译语）。"""
    out = []
    for f in glob.glob(os.path.join(base, "work", "**", "content", "*", "*.mdx"),
                       recursive=True):
        lg = os.path.basename(os.path.dirname(f))
        if lg == "zh":
            continue
        out.append((lg, f))
    return out


def main(argv=None):
    require_entry(NAME)
    ap = argparse.ArgumentParser(prog="tools " + NAME)
    ap.add_argument("--slug", help="条目目录名（submission/insights|regulations 下）")
    ap.add_argument("--path", help="或直接给条目路径")
    ap.add_argument("--langs", help="只看这些语向（逗号分隔），默认全部译语")
    ap.add_argument("--min-corpus", type=int, default=2,
                    help="跨篇篇数阈值（两侧都达标 → keep?），默认 2")
    ap.add_argument("--out", help="TSV 落盘路径；缺省只打印")
    args = ap.parse_args(argv)

    base = args.path
    if not base and args.slug:
        for kind in ("insights", "regulations", "blogs"):
            cand = os.path.join(ROOT, "submission", kind, args.slug)
            if os.path.isdir(cand):
                base = cand
                break
    if not base or not os.path.isdir(base):
        raise SystemExit("找不到条目：%s（给 --slug 条目名或 --path 路径）"
                         % (args.slug or args.path))
    base = os.path.abspath(base)
    slug = os.path.basename(base.rstrip("\\/"))

    p107 = _load_p107()
    only_langs = set(args.langs.split(",")) if args.langs else None

    # 1) 本篇每语词频 → 全量近形对（不用插件 run() 的 [:6] 截断）
    pairs = {}          # lang -> [(hi, lo, nhi, nlo)]
    cand_tokens = {}    # lang -> set(涉及的词形)
    for lg, f in _article_langs(base):
        if only_langs and lg not in only_langs:
            continue
        try:
            text = io.open(f, encoding="utf-8").read()
        except OSError:
            continue
        counts = {}
        for tok in p107._TOKEN_RE.findall(text):
            w = tok.casefold()
            counts[w] = counts.get(w, 0) + 1
        ps = p107.near_pairs(counts)
        if ps:
            pairs[lg] = ps
            cand_tokens.setdefault(lg, set())
            for hi, lo, _, _ in ps:
                cand_tokens[lg].add(hi)
                cand_tokens[lg].add(lo)
    if not pairs:
        print("本篇无 P107 近形候选（%s）" % slug)
        return 0

    # 2) 全库其余篇目：流式扫同语向 mdx，只对候选词形计数
    corpus_files = []
    for f in glob.glob(os.path.join(ROOT, "submission", "**", "content", "*",
                                    "*.mdx"), recursive=True):
        pf = os.path.abspath(f)
        if pf.startswith(base + os.sep) or pf.startswith(base + "/"):
            continue                      # 排除本篇
        lg = os.path.basename(os.path.dirname(f))
        if lg in pairs:
            corpus_files.append((lg, pf))
    # 篇数：{lang: {word: set(pkg)}}；次数：{lang: {word: int}}
    doc_hit = {lg: {} for lg in pairs}
    cnt_hit = {lg: {} for lg in pairs}
    for lg, f in corpus_files:
        try:
            text = io.open(f, encoding="utf-8").read()
        except OSError:
            continue
        found = set(p107._TOKEN_RE.findall(text))
        found = {t.casefold() for t in found}
        pkg = f.split(os.sep + "content" + os.sep)[0]
        for w in found & cand_tokens.get(lg, set()):
            doc_hit[lg].setdefault(w, set()).add(pkg)
            cnt_hit[lg][w] = cnt_hit[lg].get(w, 0) + 1

    # 3) 裁定输出
    rows = []
    stat = {}
    for lg in sorted(pairs):
        k = r = 0
        for hi, lo, nhi, nlo in pairs[lg]:
            d_hi = len(doc_hit[lg].get(hi, ()))
            d_lo = len(doc_hit[lg].get(lo, ()))
            verdict = ("keep?" if d_hi >= args.min_corpus
                       and d_lo >= args.min_corpus else "review")
            if verdict == "keep?":
                k += 1
            else:
                r += 1
            rows.append("%s\t%s\t%s\t%s\t本篇%d/%d\t跨篇%d篇%d次 / %d篇%d次\t%s"
                        % (lg, hi, lo, _shape_of(hi, lo),
                           nhi, nlo,
                           d_hi, cnt_hit[lg].get(hi, 0),
                           d_lo, cnt_hit[lg].get(lo, 0), verdict))
        stat[lg] = (k, r)
    header = ("lang\thi\tlo\tshape\t本篇次数(hi/lo)\t跨篇证据(hi / lo)\t裁定")
    body = "\n".join([header] + rows)
    print(body)
    print("-" * 60)
    print("汇总（min-corpus=%d）：keep? = 两侧跨篇≥%d 篇，疑似合法异形，"
          "倾向批量登记 P107|keep|<lang>；review = 低频侧疑似本篇错拼，逐语直读。"
          % (args.min_corpus, args.min_corpus))
    for lg in sorted(stat):
        k, r = stat[lg]
        print("  %s: keep? %d / review %d" % (lg, k, r))
    if args.out:
        with io.open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body + "\n")
        print("TSV 已写：%s" % args.out)
    return 0


def _shape_of(a, b):
    return "|".join(sorted((a.casefold(), b.casefold())))


if __name__ == "__main__":
    sys.exit(main())
