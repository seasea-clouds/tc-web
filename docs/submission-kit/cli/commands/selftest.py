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
    """argparse 登记（逐字迁自 build_parser 的 selftest 块）。"""
    sf = sub.add_parser("selftest", help="【运维】自检臂：插件臂（与 plugins/ 1:1）+ 工具臂；--kit 连工具臂")
    sf.add_argument("--only", default="", help="只跑指定插件名，逗号分隔")
    sf.add_argument("--kit", action="store_true",
                    help="额外跑工具级自检臂（selftest/_*.py：契约健康等）")
    common(sf)


_TRANSIENT_ARM_ERRORS = ("[Errno 22]", "disk I/O error")


def _run_arm(cmd, attempts=2, pause=0.5):
    """跑一条自检臂；→ (CompletedProcess, 重跑次数)。

    臂的「瞬时环境错误」不是判据失败：写盘被杀毒/索引瞬时占用（Windows 上是
    OSError errno 22，见 core/integrity.write_bytes），或读库时 sqlite 报 disk I/O
    error。臂每次都从干净的隔离树起跑，退避后重跑一次即可。重跑次数如实返回，
    由调用方在摘要里注明。
    """
    import subprocess
    retried = 0
    while True:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if (r.returncode == 0 or retried + 1 >= attempts
                or not any(t in (r.stdout or "") + (r.stderr or "")
                           for t in _TRANSIENT_ARM_ERRORS)):
            return r, retried
        retried += 1
        time.sleep(pause)


def cmd_selftest(args):
    """跑 selftest/ 下的插件自检臂（与 plugins/ 1:1）。

    纯回流演练（阶段 5 验收）就是靠它：只新增插件 + 术语，跑自检全绿即算
    「没动别的 kit 代码」。

    臂因瞬时环境错误崩掉时会重跑一次（_run_arm），摘要里逐条注明。
    """
    sdir = os.path.join(KIT, "selftest")
    if not os.path.isdir(sdir):
        return _die("selftest 目录不存在：%s" % sdir)
    only = [x.strip() for x in (getattr(args, "only", "") or "").split(",")
            if x.strip()]
    files = sorted(f for f in os.listdir(sdir)
                   if f.endswith(".py") and not f.startswith("_"))
    if only:
        # 支持前缀：--only language 跑 language-*.py；也接受完整文件名
        pref = tuple(x[:-3] if x.endswith(".py") else x for x in only)
        files = [f for f in files if f.startswith(pref)]
    kit_files = []
    if getattr(args, "kit", False):
        # 工具级臂（`_` 前缀）：没有对应插件，A6/A7 的 1:1 不覆盖它们，
        # 所以必须显式 --kit 才跑，且单独计数——不能混进「插件臂」的分子里。
        kit_files = sorted(f for f in os.listdir(sdir)
                           if f.startswith("_") and f.endswith(".py")
                           and f not in ("_harness.py",))
        if only:
            pref = tuple(x[:-3] if x.endswith(".py") else x for x in only)
            kit_files = [f for f in kit_files if f.startswith(pref)]
    if not files and not kit_files:
        return _die("没有匹配的自检文件（--only=%s）" % ",".join(only))
    tmp = getattr(args, "tmp", None)
    fails, rows = 0, []
    total = len(files) + len(kit_files)
    done = [0]
    t0 = time.time()

    def _one(f, is_kit):
        """跑一个臂；返回 (ok, 摘要行, 重跑次数)。"""
        cmd = [sys.executable, "-u", "-X", "utf8", os.path.join(sdir, f)]
        if tmp:
            cmd += ["--tmp", tmp]
        # 第二批拆分兼容：selftest/_selftest_runner.py 的打桩契约是
        # `import submit as S; S._run_arm = wrapped`——必须在调用点经
        # submit 模块属性动态解析，模块级静态绑定会让桩失效。
        import submit as _submit
        r, retried = _submit._run_arm(cmd)
        ok = r.returncode == 0
        tail = [ln for ln in (r.stdout or "").strip().splitlines() if ln.strip()]
        if not tail:
            # 臂没输出时不能 `tail[-1]`：直接崩会吞掉整轮自检（v468 踩到）。
            # 摘要里带上 stderr 最后一行，方便一眼看出是守卫拦截还是异常。
            err = [ln for ln in (r.stderr or "").strip().splitlines() if ln.strip()]
            line = "(无输出%s)" % ("：" + err[-1][:90] if err else "")
        else:
            line = (tail[-1] if is_kit else
                    tail[-2] if len(tail) > 1 else tail[0])
        if not ok:
            sys.stderr.write(r.stdout or "")
            sys.stderr.write(r.stderr or "")
        return ok, line, retried

    # 2026-11-14：改成逐臂流式输出。此前 176 臂全部攒在 rows 里最后一起
    # 打印，实测 18 分钟**零输出**——用户无法判断是在跑还是卡死，也无法
    # 中途 --only 收窄。现在每臂一行带 [n/total] 与累计耗时。
    def _emit(f, ok, line, retried=0):
        done[0] += 1
        rows.append((f, ok, line, retried))
        elapsed = time.time() - t0
        text = (line or "").strip()
        # 臂自己的输出常以 "OK  " / "FAIL" 开头，外层已有状态列，剥掉免重复
        for pref in ("OK   ", "OK  ", "FAIL ", "OK ", "FAIL"):
            if text.startswith(pref):
                text = text[len(pref):].lstrip()
                break
        # 重跑过的臂：状态列带 *（摘要行可能被截断，标记不放在行尾）
        print("  [%3d/%3d] %-4s %-40s %s  (%dm%02ds)"
              % (done[0], total, ("OK" if ok else "FAIL")
                 + ("*" if retried else ""), f,
                 text[:80], elapsed // 60, elapsed % 60))
        sys.stdout.flush()

    for f in files:
        ok, line, retried = _one(f, False)
        _emit(f, ok, line, retried)
    for f in kit_files:
        ok, line, retried = _one(f, True)
        _emit(f, ok, line, retried)
    fails = sum(1 for _f, ok, _l, _n in rows if not ok)
    n_retry = sum(1 for _f, _ok, _l, n in rows if n)
    n_plugin = len(rows) - len(kit_files)
    elapsed = time.time() - t0
    print("自检：%d 个插件臂 + %d 个工具臂，FAIL %d（用时 %dm%02ds）"
          % (n_plugin, len(kit_files), fails, elapsed // 60, elapsed % 60))
    if n_retry:
        print("带 * 的 %d 条第一次因瞬时环境错误（写盘 errno 22 / 读库 disk I/O error）"
              "崩掉，退避后重跑；状态以重跑为准" % n_retry)
    return 0 if fails == 0 else 1


