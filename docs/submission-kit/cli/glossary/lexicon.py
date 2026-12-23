# -*- coding: utf-8 -*-
"""glossary 主题模块（第二批入口拆分；分支体逐字迁自 submit.py）。"""
import argparse
import datetime
import glob
import io
import json
import os
import re
import shutil
import sys
import time

from core import db, loader                             # noqa: E402
from core import rule_registry                           # noqa: E402
from core.model import Context, Finding                  # noqa: E402
from core.consts import CORE_RULES, LOCALES, RULE_META, SLUG_RE     # noqa: E402
from core import kit_hygiene                            # noqa: E402
from core.checker import (
    purge_entry_extras, resolve_check_root,
)                                                       # noqa: E402
from core import checker as _checker                     # noqa: E402
from core.checker import _run_batch                      # noqa: E402
from core import contract_health                        # noqa: E402
from core import arch_health                            # noqa: E402
from core import deps                                    # noqa: E402
from core import tmp_root as _tmp_root                   # noqa: E402
from plugins._style import check_style                   # noqa: E402

from cli.common import (DB_PATH, KIT, _die, _hygiene,
                        _plugins, _policy, _rel,
                        _report_skipped,
                        _strip_entry_tmp)  # noqa: F401
_LEXICON_GATE_LIDS = {"term-localization", "forbidden-currency", "judge-forms"}
_LANG_KEY_RX = re.compile(r"^[a-z]{2,4}$")


# 列语义名（REG370 回流）：文本视图的 value/target 列含义按表标注，全表
# 语义以 core/db.py 实测取证为准；新表先实测再加行。
_LEXICON_COL_NOTES = {
    "country":             "key=语向 value=本国视角错形",
    "neighbor":            "key=语向 value=邻国错形 target=正形",
    "latin-required":      "value=需拉丁化的语向码",
    "latin-ascii":         "key=语向 value=ASCII 剥音错形 target=正形",
    "latin-allow":         "value=允许保留的拉丁词形",
    "latin-taxon":         "value=拉丁学名属/种加词",
    "term-localization":   "key=概念/母版词 value=语向 target=本语词形",
    "term-zh":             "key=概念 value=语向 target=本语词形",
    "concept-family":      "key=概念 value=语向 target=JSON 词形数组",
    "forbidden-currency":  "key=币种 value=本币错形词形",
    "term-variant":        "key=语向 value=错形 target=正形",
    "phrase-block":        "key=用途|语向 value=词形/正则 target=模板",
    "official-en-literal": "key=编号 value=逐字保留英文整句",
    "judge-forms":         "key=RULE|role|语向 value=词形/正则 target=正形",
    "currency-symbol":     "key=allowed/foreign/iso value=符号/代码",
    "issuer":              "key=reg value=机关缩写",
    "family-stop":         "key=类别 value=停用词形",
    "family-deriv":        "key=类别 value=派生后缀",
    "family-suffix":       "key=语向 value=后缀",
    "china-dest":          "key=语向 value=本语「中国」词形/正则（P175）",
}


def _lexicon_corpus_probe(value, lang):
    """全局词表语料验证（REG311 ro 币种回流）：统计 value 在指定语向
    全库 mdx 的出现次数（frontmatter 剔除，只看正文）。

    value 先按正则编译（judge-forms 多为正则串），编译失败退回 casefold
    子串。返回 (出现次数, 扫描文件数)。"""
    root = os.path.dirname(KIT)
    files = []
    for kind in ("insights", "regulations"):
        files.extend(glob.glob(os.path.join(root, "submission", kind, "**",
                                            "content", lang, "*.mdx"),
                               recursive=True))
    try:
        rx = re.compile(value)
    except re.error:
        needle = value.casefold()
        rx = None
    hits = 0
    for f in files:
        try:
            t = io.open(f, encoding="utf-8").read()
        except OSError:
            continue
        t = re.sub(r"\A---\n.*?\n---\n+", "", t, flags=re.S)
        if rx is not None:
            hits += len(rx.findall(t))
        else:
            hits += t.casefold().count(needle)
    return hits, len(files)

def _act_lexicon(args, action, conn_kw, policy, doc_path, payload_file):
    lid = getattr(args, "lex_id", None)
    # E-04 工具坑①回流（2026-12）：lexicon 子命令吞下 --add-variant 等变体
    # 旗标但不消费，`--value <语向码>` 会被当成首选形落库、target 为空——
    # 首选形被静默清空（bg 实测回读 target=""）。变体/禁形唯一合法入口是
    # `glossary term`（term_meta_update），这里前置拦截。
    for flag in ("add_variant", "add_forbidden", "drop_variant",
                 "drop_forbidden"):
        if getattr(args, flag, None):
            return _die(
                "lexicon 不支持 --%s：该旗标会被静默忽略并按 --value 写出"
                " target 为空的残行（首选形被清空，E-04 实测）。"
                "变体/禁形请走 `glossary term --term <zh词> --lang <语> "
                "--add-variant <本语词形>`"
                % flag.replace("_", "-"), 2)
    if not lid:
        rows = policy.lexicons or {}
        counts = {i: len(rows.get(i) or []) for i in db.LEXICON_IDS}
        if args.json:
            print(json.dumps(counts, ensure_ascii=False, indent=2))
        else:
            for i in db.LEXICON_IDS:
                print("  %-16s %4d" % (i, counts[i]))
        return 0
    if getattr(args, "payload_file", None):
        # 批量登记（2026-11-16 架构梳理）：consts 判据词表迁库的批量路径，
        # 也是 phrase-block 类多行词表的常规喂入口。JSON 行数组，每行
        # {"key":..., "value":..., "target":"", "meta":{}}；--key 给出时
        # 作为 key 前缀（`用途|语向` 的用途段，行内 key 只写语向段）。
        # 落库走 lexicon_replace_bulk（整批一个事务、一次 bump）；
        # only_keys 限定本批 key，绝不动同 id 下其他用途的行。
        data = json.load(io.open(args.payload_file, encoding="utf-8"))
        if not isinstance(data, list) or not data:
            return _die("--payload-file 需要非空 JSON 行数组")
        prefix = (args.key or "").strip()
        rows, keys = [], []
        for d in data:
            k = (d.get("key") or "").strip()
            if prefix:
                k = "%s|%s" % (prefix, k) if k else prefix
            if not k:
                return _die("批量行缺 key（行内 key 或 --key 前缀）")
            if k not in keys:
                keys.append(k)
            rows.append((k, d["value"], d.get("target", ""),
                         d.get("meta") or {}))
        res = db.lexicon_replace_bulk(
            conn_kw["db_path"], lid, rows, only_keys=keys)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print("批量登记 %s：%d 行 / %d key → policy v%s"
                  % (lid, res["rows"], len(keys), res["policy_version"]))
        return 0
    if args.value or args.remove:
        # D-23 回流（2026-12）：judge-forms 的 P107|keep 类 value 一次只吃
        # **一对**「高频形|低频形」；写成 `a|b;c|d` 或 `a|b,c|d` 会被当作
        # 一个字面串存库，插件侧 _shape 匹配不上、静默不生效（ka 两条
        # 残行实测，已清理）。多对必须重复调用同一 key（行按追加）。
        if args.value and not args.remove and lid == "judge-forms" \
                and (";" in args.value or ("," in args.value
                                           and "|" in args.value)):
            return _die(
                "judge-forms 的 value 一次只登记一对（形如 高频形|低频形）；"
                "含 ; 或同时含 , 与 | 的串会被当作一个字面串存库、"
                "判据匹配不上而静默失效（D-23 ka 残行实测）。"
                "同一语向多对请重复调用同一 key，行按追加不覆盖。")
        probe_meta = {}
        if args.value and args.scope == "global" and lid in _LEXICON_GATE_LIDS:
            # v2.48 语料验证闸门（REG311 ro 币种回流）：一行全局词表会把
            # 250 篇存量与未来所有篇目推向少数派写法。落库前先在登记语向
            # 的全库正文里数一遍出现量并打印；字面类词表
            # （term-localization/forbidden-currency）0 次出现时要求
            # --force（单篇人工判定不应无成本升级为全库契约）；
            # judge-forms 是判据专用正则，0 次合法（P134 预防形），只打印。
            lang = ""
            for part in reversed(str(args.key or "").split("|")):
                if _LANG_KEY_RX.match(part):
                    lang = part
                    break
            if lang:
                hits, nfiles = _lexicon_corpus_probe(args.value, lang)
                print("语料验证：%r 在 %s 语向全库 %d 份 mdx 正文出现 %d 次"
                      % (args.value[:40], lang, nfiles, hits))
                zero_block = (hits == 0
                              and lid in ("term-localization",
                                          "forbidden-currency"))
                if zero_block and not args.force:
                    return _die(
                        "语料验证拦截：%r 在 %s 语向全库 0 次出现——"
                        "登记形与语料冲突（>10:1 口径），单篇判定不应"
                        "无成本升级为全库契约；确认无误请加 --force"
                        % (args.value[:40], lang))
                if args.force:
                    probe_meta = {"probe_hits": hits,
                                  "probe_files": nfiles,
                                  "probe_at": datetime.date.today().isoformat(),
                                  "probe_forced": bool(zero_block)}
            else:
                print("语料验证跳过：key %r 无法识别语向段" % args.key)
        res = db.lexicon_write(
            conn_kw["db_path"], "delete" if args.remove else "add",
            lid, scope=args.scope, key=args.key, value=args.value,
            target=args.target, meta=probe_meta)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.remove:
            print("已删除 %s/%s/%s：%d 行（policy v%s）"
                  % (lid, res["scope"], res["key"], res["removed"],
                     res["policy_version"]))
        else:
            print("已登记 %s/%s/%s=%r → policy v%s"
                  % (lid, res["scope"], res["key"], args.value,
                     res["policy_version"]))
        return 0
    rows = [r for r in (policy.lexicons or {}).get(lid) or []
            if not args.key or r["key"] == args.key]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        # 列语义名（REG370 回流）：该表 value 位是语向还是词形，文本视图
        # 里肉眼几乎不可见（REG370 实录），表头必须写明。
        note = _LEXICON_COL_NOTES.get(lid, "")
        print("%s：%d 行%s" % (lid, len(rows),
              ("（%s）" % note) if note else ""))
        for r in rows[:40]:
            print("  %-8s %-18s %-24s %s"
                  % (r["scope"], r["key"], r["value"], r["target"]))
        if len(rows) > 40:
            print("  … 其余 %d 行用 --json 查看" % (len(rows) - 40))
    return 0
