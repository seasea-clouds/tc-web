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
    """argparse 登记（逐字迁自 build_parser 的 hooks 块）。"""
    hk = sub.add_parser(
        "hooks", help="【治理】git 钩子安装（commit-msg 强制 [arch]）")
    hk.add_argument("action", choices=["install"], help="install：安装 commit-msg 钩子")


def cmd_hooks(args):
    """git 钩子安装（commit-msg 强制 [arch]）：同样只走本入口。

    钩子本体 `tools/hooks/commit_msg_scope.py` 由 git 直接调用（那是 git 的
    约定，不是人跑的脚本）；安装器本身只经 `submit.py hooks install` 运行。
    """
    from importlib import import_module
    from tools import ENTRY_ENV
    mod = import_module("tools.hooks.install_hook")
    os.environ[ENTRY_ENV] = "submit.py"
    return int(mod.main() or 0)


