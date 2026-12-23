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
                        _strip_entry_tmp)  # noqa: F401

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 preview 块）。"""
    pv = sub.add_parser("preview",
                        help="【流水线】从 zh 母版生成审核预览页 preview_zh.html")
    pv.add_argument("path", help="条目根目录（含 work/）、work 目录或其下任意层级")
    pv.add_argument("--out", default=None,
                    help="输出文件（默认条目根 preview_zh.html）")
    common(pv)


def cmd_preview(args):
    from core import preview
    try:
        out = preview.render(args.path, args.out)
    except (FileNotFoundError, ValueError) as exc:
        return _die(str(exc))
    if args.json:
        print(json.dumps({"result": "ok", "path": _rel(out)},
                         ensure_ascii=False))
    else:
        print("已生成：%s" % _rel(out))
    return 0


