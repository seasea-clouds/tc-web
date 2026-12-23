# -*- coding: utf-8 -*-
"""CLI 命令模块（第二批入口拆分，代码逐字迁自 submit.py）。"""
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
                        _strip_entry_tmp,
                        _longpath_hint)  # noqa: F401

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 pack 块）。"""
    pk = sub.add_parser("pack", help="【流水线】双包打包（投稿包 + 工具包）到 <投稿目录>/dist/")
    pk.add_argument("--root", required=True,
                    help="投稿目录（必填）：扫描 <root>/{insights,regulations}，"
                         "产物写入 <root>/dist/")
    common(pk)
    pk.add_argument("--only", choices=["insight", "regulation"], default=None)
    pk.add_argument("--slug", action="append", default=None)
    pk.add_argument("--strict", action="store_true")
    pk.add_argument("--out", default=None, help="投稿包 zip 文件名（不是目录）")
    pk.add_argument("--kit-only", action="store_true", dest="kit_only")
    pk.add_argument("--incremental", action="store_true")
    pk.add_argument("--force", action="store_true")


def cmd_pack(args):
    if not args.root:
        return _die("--root 必填：请显式传入投稿目录（其下含 insights/ 或 "
                    "regulations/，产物写入 <root>/dist/），如 --root=submission")
    root = os.path.abspath(args.root)
    # 投稿目录校验（防产物落到错误位置）：执行层 pack_all 也会再校验一次；
    # 入口先拦是为了给干净 rc=2 与可操作的修复指引，不走到 mkdtemp 才报错。
    from core import pack as _pack_guard
    ok, why = _pack_guard.validate_root(root)
    if not ok:
        return _die("[pack] %s" % why)
    out_dir = os.path.join(root, "dist")
    try:
        inside_kit = os.path.commonpath([out_dir, os.path.abspath(KIT)]) \
            == os.path.abspath(KIT)
    except ValueError:
        inside_kit = False
    if inside_kit:
        return _die("[pack] 输出目录在工具包内（%s），会把产物打进分发包；"
                    "请把 --root 指向投稿目录" % _rel(out_dir))
    # M6：原 plugins/p95_pack 随 M4 下线，改为直接调 core.pack（打包是文件系统
    # 作业，不是判据；它只把 core.checker 的结论当准入闸门）。
    from core import pack as _pack
    try:
        man = _pack.pack_all(
            root, KIT, only=args.only, slugs=args.slug, strict=args.strict,
            out=args.out, kit_only=args.kit_only,
            incremental=args.incremental, force=args.force,
            quiet=args.json)
    except RuntimeError as exc:
        return _die("[pack] %s" % exc)
    hint = _longpath_hint(root)
    if hint:
        sys.stderr.write("[路径] %s\n" % hint)
    if args.json:
        print(json.dumps(man, ensure_ascii=False, indent=2))
    return 0


