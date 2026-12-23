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
    """argparse 登记（逐字迁自 build_parser 的 integrity 块）。"""
    it = sub.add_parser(
        "integrity", help="【治理】完整性自检：机制层篡改发现 + 守卫臂 + 还原指引")
    it.add_argument("--tmp", metavar="DIR", default=None,
                    help="守卫臂的临时根目录；缺省为工具包同级的 tmp/ "
                         "（即 <工具包>/../tmp，按工具包位置推出，不看 cwd）")
    it.add_argument("--restore", action="store_true",
                    help="先用 data/sealed.zip 覆盖机制层，再跑五项检查")


def cmd_integrity(args):
    """完整性自检：机制层是否被未经流程改动，一次跑清并给还原指引。

    五项检查（不依赖 git；git 存在时作为第四项辅助）：
      ⓿ 封签校验——Ed25519 分离签名：SEALED（core/、submit.py、tools/、
        selftest/_*.py、plugins/_*.py、README.md）与 TRACKED（判据插件）都必须
        与清单逐字节一致（严格口径）；sealed.zip 与清单对账（被替换/损坏/
        停在旧版会点名）；库记逐表内容快照，表变而 policy_version 未变即判
        「绕过工具写库」。`--restore` 可从 data/sealed.zip 就地还原（逐成员
        先验摘要）。
      ① 机制层工作区差异（仅 .git 存在时）；
      ② 库逻辑 vs HEAD（仅 .git 存在时）；
      ③ 守卫臂——_db_write_surface / _word_data / _rule_data 三臂重跑；
      ④ doctor——库与插件一致性。
    """
    import subprocess as _sp
    problems = []
    if not getattr(args, "tmp", None):
        return _die("C01 --tmp 未指定：integrity 要跑守卫臂，需要临时根目录"
                    "（守卫臂的隔离树以它为根）。请显式传 --tmp <路径>，"
                    "例如 --tmp tmp")

    # ⓿ 封签（无 git 也能跑：这是分发给外部写作者时的主防线）
    from core import integrity as _ig
    if getattr(args, "restore", False):
        n, errs = _ig.restore(KIT)
        print("⓿ 已从封签归档还原 %d 个机制层文件%s"
              % (n, ("；跳过 %d 项：%s" % (len(errs), errs[:2])) if errs else ""))
    _res = _ig.verify(KIT, DB_PATH)
    if _res.get("reason"):
        print("⓿ 封签校验：**%s**" % _res["reason"])
        if "签名不成立" not in _res["reason"]:
            problems.append("封签校验失败：%s\n"
                            "    还原：submit.py integrity --tmp <路径> --restore"
                            "（用包内 sealed.zip 覆盖机制层）" % _res["reason"])
        else:
            problems.append("封签校验失败：%s\n"
                            "    还原：从原始发布包重新解压 core/ 与 submit.py；"
                            "包内清单已不可信" % _res["reason"])
    else:
        sealed_bad = (len(_res["sealed_changed"]) + len(_res["sealed_missing"])
                      + len(_res["sealed_extra"]))
        tracked_bad = (len(_res["tracked_changed"]) + len(_res["tracked_missing"])
                       + len(_res["tracked_extra"]))
        print("⓿ 封签校验：%s（机制层差异 %d 个，判据插件差异 %d 个）"
              % ("OK" if _res["ok"] else "**FAIL**", sealed_bad, tracked_bad))
        for key, label in (("sealed_changed", "改动"),
                           ("sealed_missing", "缺失"),
                           ("sealed_extra", "多出")):
            if _res[key]:
                print("    机制层%s：%s" % (label, ", ".join(_res[key][:10])))
                problems.append("机制层%s：%s\n"
                                "    还原：submit.py integrity --tmp <路径> --restore"
                                % (label, ", ".join(_res[key][:10])))
        for key, label in (("tracked_changed", "改动"),
                           ("tracked_missing", "缺失"),
                           ("tracked_extra", "新增")):
            if _res[key]:
                print("    判据插件%s：%s" % (label, ", ".join(_res[key][:10])))
                problems.append(
                    "判据插件%s：%s\n"
                    "    合法变更走 submit.py rules import|delete（编写者可随时导入）；"
                    "稿件打包不受影响，\n"
                    "    分发工具包前由维护者 tools integrity_seal sign 重签"
                    % (label, ", ".join(_res[key][:10])))
        if _res.get("zip_bad"):
            print("    还原归档与清单不符：%s" % ", ".join(_res["zip_bad"][:10]))
            problems.append(
                "还原归档与清单不符：%s\n"
                "    data/sealed.zip 被替换、损坏或停在旧版：从原始发布包重新"
                "取 data/sealed.zip；不要用 --restore（与清单不符的成员不会被写出）"
                % ", ".join(_res["zip_bad"][:10]))
        _db = _res.get("db") or {}
        if _db.get("status") == "silent_write":
            problems.append("库表内容变了但 policy_version 未变：%s\n"
                            "    疑似绕过 submit.py glossary 直接写库；"
                            "用 glossary diff/audit 追溯"
                            % ", ".join(_db.get("tables_changed", [])))
        elif _db.get("status") == "version_bumped":
            print("    库正常变更：policy %s → %s"
                  % tuple(_db.get("policy_version", [0, 0])))

    # ① 机制层未提交差异（git 辅助；无仓库时跳过）。范围 = 清单的 sealed 段：
    # 封签收哪些文件，这里就盯哪些；git 输出的路径相对仓库根，解析与去前缀
    # 见 core/integrity.uncommitted_sealed（此前这里恒报「无」）。
    git_ok = os.path.isdir(os.path.join(os.path.dirname(KIT), ".git"))
    _pfx, _sealed = "", set()
    if git_ok:
        _pf = _sp.run(["git", "rev-parse", "--show-prefix"], capture_output=True,
                      text=True, encoding="utf-8", errors="replace", cwd=KIT)
        _pfx = (_pf.stdout or "").strip().replace("\\", "/")
        _man, _ = _ig.load_manifest(KIT)
        _sealed = set((_man or {}).get("sealed") or {})
    if not git_ok:
        print("① 机制层工作区差异：跳过（不是 git 仓库，以⓿封签为准）")
    out = _sp.run(["git", "status", "--porcelain", "--", "."],
                  capture_output=True, text=True, encoding="utf-8",
                  errors="replace", cwd=KIT) if git_ok else None
    protected = (_ig.uncommitted_sealed((out.stdout if out else "") or "",
                                       _pfx, _sealed) if git_ok else [])
    if protected:
        problems.append("机制层有未提交改动：\n    "
                        + "\n    ".join(protected))
    if git_ok:
        print("① 机制层工作区差异：%s"
              % ("无" if not protected else "%d 个文件" % len(protected)))

    # ② 库逻辑 vs HEAD（无 git 时以⓿的库快照代替）
    if not git_ok:
        print("② glossary.db vs HEAD：跳过（无 git，以⓿库快照为准）")
        rc = None
    else:
        # 工具的唯一入口是 submit.py：内部调用也要带入口标记，否则会被
        # `tools/db_diff.py` 的 require_entry 拒绝（v468 踩到，误报「库有差异」）。
        from tools import ENTRY_ENV as _ENTRY_ENV
        rc = _sp.run([sys.executable, "-u", "tools/db_diff.py"],
                     capture_output=True, text=True, encoding="utf-8",
                     errors="replace", cwd=KIT,
                     env=dict(os.environ, **{_ENTRY_ENV: "submit.py"}))
    last = ((rc.stdout if rc else "") or "").strip().splitlines()
    tail = last[-1] if last else ""
    if rc is None:
        pass
    elif rc.returncode == 0:
        print("② glossary.db vs HEAD：%s" % tail)
    else:
        problems.append("glossary.db 与 HEAD 逻辑不一致：%s\n"
                        "    还原：git checkout -- data/glossary.db"
                        "（确认并行会话没有在写之后）；或用"
                        " `glossary diff` 追溯变更来源。" % tail)
        print("② glossary.db vs HEAD：**DIFF**（见问题清单）")

    # ③ 守卫臂。子进程一律 cwd=KIT：integrity 允许从任意目录调用，而臂和
    # 工具的相对路径都相对工具包，不钉死 cwd 会在仓库根误报「三个臂全 FAIL」。
    # --tmp 先按调用者 cwd 解析成绝对路径再传，避免子进程在 KIT 下把相对
    # 路径解析成包内目录（那会被 --tmp 守卫直接拒绝）。
    # 无默认值：此前未传时回落到工具包上级目录的 tmp/，属「向父目录搜索」。
    # 缺参在函数开头已拦（rc=2），这里只需按调用者 cwd 解析成绝对路径。
    arm_tmp = os.path.abspath(args.tmp)
    for arm, label in (("_db_write_surface", "写入口收窄"),
                       ("_word_data", "词形归属/库基线"),
                       ("_rule_data", "判据数据源")):
        r = _sp.run([sys.executable, "-u", "selftest/%s.py" % arm,
                     "--tmp", arm_tmp],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", cwd=KIT)
        bad = r.returncode != 0
        print("③ 守卫臂 %-14s %s" % (label, "FAIL" if bad else "OK"))
        if bad:
            problems.append("守卫臂 %s FAIL：\n    %s"
                            % (arm, "\n    ".join(
                                ln for ln in (r.stdout or "").splitlines()
                                if "FAIL" in ln and "FAIL 0" not in ln)))

    # ④ doctor
    r = _sp.run([sys.executable, "-u", "submit.py", "doctor"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", cwd=KIT)
    doc_ok = "doctor: OK" in (r.stdout or "")
    print("④ doctor：%s"
          % ("OK" if doc_ok else (r.stdout or r.stderr or "").strip()[:120]))
    if not doc_ok:
        problems.append("doctor 异常：见上方输出。")

    print("")
    if problems:
        print("完整性：**异常 %d 项**" % len(problems))
        for p_ in problems:
            print("- " + p_)
        print("\n还原路径：代码 → git checkout -- <文件>（先确认不是并行"
              "会话的在办改动）；库 → git checkout -- data/glossary.db 或"
              " `glossary diff`/`glossary resolve` 追溯；任何还原前先跑"
              " `submit.py integrity` 留一份现场快照。")
        return 1
    print("完整性：CLEAN（机制层无未声明改动，库与 HEAD 逻辑一致，"
          "守卫臂全绿）")
    return 0



# ---------------------------------------------------------------- CLI

