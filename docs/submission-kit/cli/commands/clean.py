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
    """argparse 登记（逐字迁自 build_parser 的 clean 块）。"""
    cl = sub.add_parser("clean", help="【运维】清理名单外文件（--apply --confirm 才执行，先移待删除）")
    common(cl)
    cl.add_argument("--apply", action="store_true")
    cl.add_argument("--confirm", action="store_true")
    cl.add_argument("--dry-run", action="store_true")


def cmd_clean(args):
    return kit_hygiene.clean(KIT, apply=args.apply,
                             confirm=args.confirm,
                             dry_run=(args.dry_run or not args.apply))


# v629：`restore` 命令已移除。理由：编写者模式下取回的文件不在清单，
# 下次入口自愈会再次归档；框架文件被改/删本就自动还原；维护者要找回
# 误归档文件，直接从 `<tmp>/待删除/` 拷回即可（归档目录保留原相对结构）。
# 封签框架文件损坏用 `submit.py integrity --tmp <路径> --restore`（从 sealed.zip 覆盖）。


