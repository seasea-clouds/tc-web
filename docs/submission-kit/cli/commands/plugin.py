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
    """argparse 登记（逐字迁自 build_parser 的 plugin 块）。"""
    pl = sub.add_parser("plugin", help="【治理】插件一览（list）、启停（enable/disable）、注册表核对（verify）、加载体检（report）")
    pl.add_argument("action", choices=["list", "verify", "enable",
                                       "disable", "report"])
    pl.add_argument("pid", nargs="?")
    common(pl)



# ---------------------------------------------------------------- plugin / rules

def cmd_plugin(args):
    plugins, _ = _plugins()
    if args.action == "list":
        rows = loader.report(plugins)
        print(json.dumps(rows, ensure_ascii=False, indent=2)
              if args.json else "\n".join(
                  "%-24s phase=%-3d v%-6s rules=%-3d enabled=%s sha=%s"
                  % (r["id"], r["phase"], r["version"], len(r["rules"]),
                     r["enabled"], r["source_sha"]) for r in rows))
        return 0
    if args.action == "report":
        print(json.dumps(loader.report(plugins, verbose=True),
                         ensure_ascii=False, indent=2))
        return 0
    if args.action == "verify":
        problems = db.doctor(args.db or DB_PATH, KIT, plugins=plugins)
        print(json.dumps({"ok": not problems, "problems": problems},
                         ensure_ascii=False, indent=2))
        return 0 if not problems else 2
    if args.action in ("enable", "disable"):
        if not args.pid:
            return _die("需要插件 id", 3)
        loader.set_enabled(KIT, args.pid, args.action == "enable")
        print(json.dumps({"result": "ok", "plugin": args.pid,
                          "enabled": args.action == "enable"},
                         ensure_ascii=False))
        return 0
    return _die("未知 plugin 动作：%s" % args.action, 3)


