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
    """argparse 登记（逐字迁自 build_parser 的 tools 块）。"""
    tl = sub.add_parser(
        "tools", help="【治理】维护者工具索引与运行入口：tools [名字] [参数...]")
    tl.add_argument("--json", action="store_true", help="机器可读输出")


def cmd_tools(args):
    """维护者工具索引：分组 / 用途 / 改动后要跑的验证强度。

    这些工具不在 check 流水线上；`need=entry` 才被本入口直接挂载，
    `guard` 被自检臂或其它工具 import，`manual` 是按需手工运行。
    """
    from tools import CATALOG, GROUPS, NEED_LABEL
    order = {g: i for i, (g, _t) in enumerate(GROUPS)}
    rows = sorted(CATALOG.items(),
                  key=lambda kv: (order.get(kv[1]["group"], 9), kv[0]))
    if args.json:
        print(json.dumps([dict(file=k, **v) for k, v in rows],
                         ensure_ascii=False, indent=2))
        return 0
    count = {k: sum(1 for _n, m in rows if m["need"] == k)
             for k in ("entry", "guard", "manual")}
    print("tools：%d 个维护者工具（入口 %d / 守卫 %d / 手工 %d）"
          % (len(rows), count["entry"], count["guard"], count["manual"]))
    title = dict(GROUPS)
    cur = None
    for name, meta in rows:
        if meta["group"] != cur:
            cur = meta["group"]
            print("\n[%s] %s" % (cur, title.get(cur, "")))
        print("  %-22s %-4s %s"
              % (name[:-3], NEED_LABEL[meta["need"]], meta["desc"]))
    print("\n运行：python submit.py tools <名字> [参数...]"
          "（tools/*.py 不允许直接运行）")
    print("写库工具必须经 submit.py glossary 透传；索引里标「入口」的才由本入口挂载。")
    return 0


