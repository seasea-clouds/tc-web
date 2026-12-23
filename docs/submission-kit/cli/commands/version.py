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
    """argparse 登记（逐字迁自 build_parser 的 version 块）。"""
    v = sub.add_parser("version", help="【治理】策略版本（policy/schema/契约/词表/插件计数）")
    common(v)


def cmd_version(args):
    p = _policy(args)
    lexicons = sum(len(v) for v in (p.lexicons or {}).values())
    out = {"policy_version": p.policy_version,
           "schema_version": p.schema_version, "build_id": p.build_id,
           "applied_cs": p.applied_cs, "contracts": len(p.contracts),
           "lexicons": lexicons, "plugins": len(_plugins()[0])}
    print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else
          "submit.py v%d (schema %d) · %d contracts · %d lexicon rows · "
          "%d plugins"
          % (out["policy_version"], out["schema_version"],
             out["contracts"], out["lexicons"], out["plugins"]))
    return 0


# ---------------------------------------------------------------- integrity

