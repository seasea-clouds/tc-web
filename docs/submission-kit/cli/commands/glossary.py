# -*- coding: utf-8 -*-
"""glossary 命令派发（第二批入口拆分；控制流与拆分前逐字等价）。"""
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
from cli.glossary import changeset as _changeset  # noqa: F401
from cli.glossary import lexicon as _lexicon  # noqa: F401
from cli.glossary import term as _term  # noqa: F401



def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 glossary 块）。"""
    g = sub.add_parser("glossary", help="【治理】glossary.db 唯一写入口：术语/词表/契约/词族/登记")
    g.add_argument("action", choices=["list", "get", "add", "update",
                                      "delete", "audit", "export", "import",
                                      "diff", "resolve", "scan",
                                      "migrate", "lexicon", "term",
                                      "family-import", "family-recheck",
                                      "family-trim", "pair-open"])
    g.add_argument("cid", nargs="?")
    g.add_argument("file", nargs="?")
    common(g)
    g.add_argument("--section", choices=list(db.SECTIONS), default="body")
    g.add_argument("--lang")
    g.add_argument("--payload")
    g.add_argument("--payload-file", dest="payload_file", metavar="JSON_FILE")
    g.add_argument("--base-revision", type=int, default=None)
    g.add_argument("--term", dest="term", default=None)
    g.add_argument("--new", dest="new", default=None)
    g.add_argument("--face", default="work")
    g.add_argument("--roots", default=None,
                   help="投稿目录（逗号分隔，相对项目根或缺省绝对路径）；"
                        "缺省按布局探测 submission/{insights,regulations}")
    g.add_argument("--root", default=None,
                   help="项目根（audit 用）；缺省用工作区根")
    g.add_argument("--since", dest="since_revision", type=int, default=1)
    g.add_argument("--against", default=None)
    g.add_argument("--out")
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--force", action="store_true")
    g.add_argument("--ours", action="store_true")
    g.add_argument("--theirs", action="store_true")
    # 受控词表（lexicons 表）：list / add / remove，数据一律进库
    g.add_argument("--id", dest="lex_id", default=None,
                   help="词表 id：%s" % ", ".join(db.LEXICON_IDS))
    g.add_argument("--scope", default="global", choices=db.LEXICON_SCOPES)
    g.add_argument("--key", default="", help="global=语向；article=篇目 key")
    g.add_argument("--value", default="", help="词形 / 语向码 / ASCII 形")
    g.add_argument("--target", default="", help="正形（neighbor / latin-ascii）")
    g.add_argument("--remove", action="store_true", help="删除指定词表行")
    g.add_argument("--add-variant", action="append", default=[],
                   metavar="词形", help="term-zh：登记该语向的合法变体（可重复）")
    g.add_argument("--add-forbidden", action="append", default=[],
                   metavar="词形",
                   help="term-zh：登记该语向的已知错译（须有语料证据，可重复）")
    g.add_argument("--drop-variant", action="append", default=[], metavar="词形")
    g.add_argument("--drop-forbidden", action="append", default=[], metavar="词形")

def cmd_glossary(args):
    """【治理】glossary.db 唯一写入口；分支本体在 cli/glossary/<主题>.py。

    控制流与拆分前逐字等价（2026-12-06 第二批）：migrate 必须前置于
    policy 装载（旧库连读都过不去）；其余分支互斥，共享前奏在派发前
    求值一次，与原实现相同。
    """
    action = args.action
    conn_kw = dict(db_path=args.db or DB_PATH)

    if action == "migrate":
        return _term._act_migrate(args, conn_kw)

    policy = _policy(args)
    # argparse 用 cid/file 两个可选位置参数；只传一个路径时它落在 cid。
    # add/update/import/resolve 的四条路径统一从这里取，避免 args.file 为
    # None 时直接 open(None) 抛 TypeError（v3 首轮总验收实测）。
    doc_path = args.file or args.cid
    payload_file = getattr(args, "payload_file", None) or doc_path
    if action == "lexicon":
        return _lexicon._act_lexicon(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "term":
        return _term._act_term(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "scan":
        return _term._act_scan(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "list":
        return _changeset._act_list(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "get":
        return _changeset._act_get(args, action, conn_kw, policy, doc_path, payload_file)
    if action in ("add", "update"):
        return _changeset._act_add_update(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "delete":
        return _changeset._act_delete(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "audit":
        return _term._act_audit(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "export":
        return _changeset._act_export(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "import":
        return _changeset._act_import(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "diff":
        return _changeset._act_diff(args, action, conn_kw, policy, doc_path, payload_file)
    if action == "resolve":
        return _changeset._act_resolve(args, action, conn_kw, policy, doc_path, payload_file)
    return _die("未知 glossary 动作：%s" % action, 3)
