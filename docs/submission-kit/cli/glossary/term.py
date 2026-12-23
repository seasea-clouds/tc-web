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
from cli.glossary.lexicon import (  # noqa: F401
    _LANG_KEY_RX, _LEXICON_COL_NOTES, _LEXICON_GATE_LIDS,
    _lexicon_corpus_probe)

def _act_term(args, action, conn_kw, policy, doc_path, payload_file):
    concept = (args.term or "").strip()
    if not concept:
        return _die("term 需要 --term=<中文概念>（term-zh 的 key）")
    if not getattr(args, "lang", ""):
        return _die("term 需要 --lang=<语向>")
    changes = (args.add_variant, args.add_forbidden,
               args.drop_variant, args.drop_forbidden)
    if not any(changes):
        return _die("term 需要至少一个 --add-variant / --add-forbidden / "
                    "--drop-variant / --drop-forbidden")
    try:
        res = db.term_meta_update(
            conn_kw["db_path"], concept, args.lang,
            add_variant=args.add_variant, add_forbidden=args.add_forbidden,
            drop_variant=args.drop_variant, drop_forbidden=args.drop_forbidden)
    except db.PolicyError as exc:
        return _die(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print("「%s」%s 首选形 %r ｜ 变体 %d 条 ｜ 禁用形 %d 条 ｜ policy v%s"
              % (res["concept"], res["lang"], res["preferred"],
                 len(res["variants"]), len(res["forbidden"]),
                 res["policy_version"]))
        for f in res["forbidden"]:
            print("   禁用:", f)
        for f in res["variants"]:
            print("   变体:", f)
    return 0

def _act_scan(args, action, conn_kw, policy, doc_path, payload_file):
    q = (args.term or "").strip()
    if not q:
        return _die("scan 需要 --term=<词形>：按词形反查已登记的契约/语向/极性")
    ql = q.casefold()
    sec_of = {c["id"]: (c["section"], c["revision"])
              for c in policy.contracts}
    hits = []
    # v3：直接查 forms 表（lang 上有索引），不再逐条解析 payload。
    # forbid_re 在表里记作 assertion='forbid' + match_mode='regex'，输出时还原。
    for f in policy.forms:
        sec, rev = sec_of.get(f["term_id"], ("", 0))
        if args.section and sec != args.section:
            continue
        if args.lang and f["lang"] not in (args.lang, "*"):
            continue
        if ql not in str(f["value"]).casefold():
            continue
        polarity = f["assertion"]
        if polarity == "forbid" and f["match_mode"] == "regex":
            polarity = "forbid_re"
        hits.append({"id": f["term_id"], "section": sec,
                     "lang": f["lang"], "polarity": polarity,
                     "form": str(f["value"]), "revision": rev})
    if args.json:
        print(json.dumps({"term": q, "hits": hits,
                          "count": len(hits)},
                         ensure_ascii=False, indent=2))
    else:
        for h in hits:
            print("%-8s %-48s %-3s %-12s %s"
                  % (h["section"], h["id"], h["lang"], h["polarity"],
                     h["form"][:60]))
        print("词形 %r 命中 %d 条（require=必须出现 / forbid=禁用 / "
              "forbid_re=禁用正则 / terms=banned 词形）" % (q, len(hits)))
    return 0

def _act_audit(args, action, conn_kw, policy, doc_path, payload_file):
    from tools import _glossary_audit as p96
    argv = []
    for k, v in (("term", args.term), ("new", args.new),
                 ("face", args.face), ("roots", args.roots),
                 ("db", args.db)):
        if v:
            argv.append("--%s=%s" % (k, v))
    if args.json:
        argv.append("--json")
    # audit 的 roots 相对「项目根」解析；未显式给 --root 时用工作区根
    # （工具包目录的上一级），否则扁平布局 submission/ 永远扫不到。
    root = os.path.abspath(args.root) if args.root else os.path.dirname(KIT)
    return p96.main(argv, repo_root=root, pv=policy)

def _act_migrate(args, conn_kw):
    from core import schema as _schema
    conn = db.connect(conn_kw["db_path"])
    try:
        conn.execute("BEGIN IMMEDIATE")
        mig = _schema.migrate(conn)
        conn.commit()
    finally:
        conn.close()
    if args.json:
        print(json.dumps(mig, ensure_ascii=False, indent=2))
    else:
        print("schema 迁移：%s（schema %d，terms=%s）"
              % (mig.get("state", "migrated"), _schema.SCHEMA_VERSION,
                 mig.get("terms", "-")))
    return 0
