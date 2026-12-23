# -*- coding: utf-8 -*-
"""CLI 共享层：入口级助手与常量（第二批入口拆分，代码逐字迁自 submit.py）。"""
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


KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _rel(p):
    """输出用相对路径（相对 cwd、正斜杠），让日志与 --json 可移植。"""
    try:
        r = os.path.relpath(p, os.getcwd())
    except ValueError:                      # Windows 跨盘符
        return os.path.abspath(p).replace(os.sep, "/")
    return r.replace(os.sep, "/")


if KIT not in sys.path:
    sys.path.insert(0, KIT)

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

DB_PATH = os.path.join(KIT, "data", "glossary.db")



def _plugins(tolerant=False):
    """装载插件；返回 (插件列表, 跳过清单)。

    tolerant=True 供内容工作路径（check/pack）：某插件写到一半出现
    代码错误时跳过该插件、其余照常运行（2026-11-09 用户指令——多人
    并行语义，每轮用当前最新可用插件）；跳过清单必须输出到 stderr，
    让写坏插件的人下一轮就能看见。doctor/plugin/rules/version 等
    自检命令保持严格模式（默认），职责就是让坏插件现形。
    """
    return loader.discover(KIT, tolerant=tolerant)


def _report_skipped(skipped, runtime=None):
    """跳过插件清单 → stderr；不改变退出码，但必须可见。"""
    items = list(skipped or [])
    if runtime:
        items.extend(runtime)
    if not items:
        return
    import sys as _sys
    for s in items:
        _sys.stderr.write("[SKIP ] 插件 %s 已跳过（%s）——本轮结果不含其规则\n"
                          % (s["file"], s["error"]))
    _sys.stderr.write("[SKIP ] 共 %d 个插件未在场；下一轮调用会重新装载"
                      "最新可用版本\n" % len(items))


def _policy(args=None):
    p = getattr(args, "db", None) if args else None
    return db.current_policy(p or DB_PATH)


def _die(msg, code=2):
    print(msg, file=sys.stderr)
    return code


def _strip_entry_tmp(args):
    """从透传给工具的参数里剥掉入口级 --tmp（工具自己的 argparse 不认它）。

    返回 (透传参数, --tmp 值)。--tmp 在 main() 开头已按 argv 解析并校验过
    （含「不许落在工具包内」）；这里只负责不让它漏进工具参数，并交给
    _RunSink 做日志/JSON 归档——入口统一管理，与 check/pack 同口径。
    """
    out, tmp = [], None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--tmp" and i + 1 < len(args):
            tmp = args[i + 1]
            i += 2
            continue
        if a.startswith("--tmp="):
            tmp = a.split("=", 1)[1]
            i += 1
            continue
        out.append(a)
        i += 1
    return out, tmp


def _hygiene(plugins, policy, ctx, path, as_json):
    """工具包目录体检（H01/H02）：只写 stderr，不污染稿件 findings。

    M4：不再是「阶段插件」，改为 core.kit_hygiene 的直接调用——它的射程是
    工具包目录本身，没有 PackageView，留在插件层只会被 COVERAGE 约束架空。
    """
    out = [(rule, rel, detail)
           for rule, rel, detail in kit_hygiene.scan(KIT)[0]]
    if out and not as_json:
        for r, sl, d in out[:20]:
            print("  [WARN ] %-3s %-42s %s" % (r, sl, d), file=sys.stderr)
        if len(out) > 20:
            print("  ... 另有 %d 条，见 submit.py hygiene" % (len(out) - 20),
                  file=sys.stderr)
    return out


# 跨命令共享的体检助手（2026-12-06 第二批：doctor 与 pack 互相引用，
# 收进 common 断 import 环；代码逐字迁自原 submit.py 行段）
def _longpath_hint(root):
    """路径超限且本机未启用长路径时返回一行提示；其余情况返回 None。"""
    pl = _path_length_audit(root)
    if not pl or not pl["over"]:
        return None
    enabled = _longpaths_enabled()
    if enabled is None or enabled:
        return None
    return ("路径长度：最长 %d 字符、≥250 字符的文件 %d 个，且本机未启用长路径；"
            "请以管理员运行 `python submit.py doctor --fix-longpaths`，"
            "或把稿件目录放浅" % (pl["max"], pl["over"]))


def _schema_check(db_path):
    """库结构校验（只读）。库不可读时返回一条 error，不抛。"""
    import sqlite3 as _sqlite3
    from core import schema as _schema
    try:
        conn = _sqlite3.connect(db_path)
        conn.row_factory = _sqlite3.Row
        try:
            return _schema.verify(conn)
        finally:
            conn.close()
    except Exception as exc:                       # noqa: BLE001
        return {"errors": ["E5 无法校验库结构：%s" % exc],
                "warnings": [], "stats": {}}


def _longpaths_enabled():
    """Windows 长路径开关；非 Windows 返回 None（Linux/macOS 无 260 限制）。"""
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            val, _typ = winreg.QueryValueEx(key, "LongPathsEnabled")
            return bool(val)
    except OSError:
        return False


def _path_length_audit(root):
    """Windows MAX_PATH 体检：<root>/submission 下绝对路径长度。

    48 语 × 长 slug × 深层目录会让绝对路径超过经典 260 字符上限；本机
    启用 LongPathsEnabled 时无感，换到未启用的机器就整批读写失败。这里
    只统计、不阻断：doctor 打印最长路径与超限文件数，让换机前能看见。
    """
    base = os.path.join(root, "submission")
    if not os.path.isdir(base):
        return None
    worst, over = 0, 0
    for dp, _dn, fn in os.walk(base):
        for f in fn:
            n = len(os.path.abspath(os.path.join(dp, f)))
            worst = max(worst, n)
            if n >= 250:
                over += 1
    return {"max": worst, "over": over}


