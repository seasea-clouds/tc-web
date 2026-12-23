# -*- coding: utf-8 -*-
"""工具级自检：自检运行器对「瞬时环境错误」的重跑（submit._run_arm）。

背景（2026-12-05 全量自检实测）：两条臂因环境原因整个崩掉、计入 FAIL——
`_rules_registry` 写夹具时 OSError errno 22（写盘被杀毒/索引瞬时占用）、
`_layer_contract` 读词表时 sqlite 报 disk I/O error。都不是判据失败。
运行器的口径：只对这两类报错退避后重跑一次，重跑次数如实返回、在摘要里
逐条注明；断言不过不重跑（那等于放宽断言），重跑仍失败照常计 FAIL。

本臂用一次性的「故意抽风」脚本钉死这几条，再接上 cmd_selftest 验证重跑
次数确实传到了汇总（状态列带 *、末尾计数）。抽风脚本的计数**只新建文件、
不原地覆盖**：刚写出的文件可能正被扫描器映射着，截断重写会撞 errno 22——
那正是本臂要验的东西，不能让抽风脚本自己先抽风（2026-12-05：计数文件还是
原地重写的时候，单独重跑本臂 47 次失败过 1 次，输出没有保留；这个写法是
最可疑的原因，改成只新建之后反复重跑未再出现）。

`_` 前缀：验的是运行器本身，没有对应插件，由 `selftest --kit` 计数。
"""
import argparse
import contextlib
import io
import os
import re
import shutil
import sys
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_KIT = os.path.dirname(_HERE)
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)

import _harness as _H                                            # noqa: E402
import submit as S                                               # noqa: E402

fails = []
total = [0]
_SEQ = [0]

FLAKY = r'''# -*- coding: utf-8 -*-
"""故意抽风的一次性脚本：按 mode 与「这是第几次运行」决定崩不崩。"""
import os
import sys

mode, tag = sys.argv[1], sys.argv[2]          # tag = 计数文件的前缀（含目录）
folder, base = os.path.split(tag)
n = len([f for f in os.listdir(folder) if f.startswith(base + ".")])   # 之前跑过 n 次
# 计数只新建文件、绝不原地覆盖：刚写出的文件可能正被扫描器映射着。
with open(os.path.join(folder, "%s.%03d" % (base, n)), "wb"):
    pass
if mode == "e22" and n == 0:
    raise OSError(22, "Invalid argument")
if mode == "sqlite" and n == 0:
    import sqlite3
    raise sqlite3.OperationalError("disk I/O error")
if mode == "assert":
    raise AssertionError("判据失败：不是环境错误")
if mode == "always":
    raise OSError(22, "Invalid argument")
print("OK 抽风脚本第 %d 次运行通过" % (n + 1))
'''


def check(name, ok, detail=""):
    total[0] += 1
    print("%-4s %-52s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def _count(tag):
    """抽风脚本以 tag 为前缀新建的计数文件个数 = 它被启动的次数。"""
    folder, base = os.path.split(tag)
    return "%d" % len([f for f in os.listdir(folder) if f.startswith(base + ".")])


def _flaky_cmd(box, mode, flaky):
    """→ (命令行, 计数前缀)。每次调用一个全新的前缀，所以不需要清理。"""
    _SEQ[0] += 1
    tag = os.path.join(str(box), "%s-%d" % (mode, _SEQ[0]))
    return [sys.executable, "-u", "-X", "utf8", str(flaky), mode, tag], tag


def main():
    box = Path(_H.tmp_root()) / ("selftest-runner-%d" % os.getpid())
    if box.exists():
        shutil.rmtree(box, ignore_errors=True)
    os.makedirs(str(box), exist_ok=True)
    flaky = box / "flaky.py"
    _H.write_bytes(str(flaky), FLAKY.encode("utf-8"))
    try:
        check("重跑白名单只有两类瞬时环境错误",
              S._TRANSIENT_ARM_ERRORS == ("[Errno 22]", "disk I/O error"),
              repr(S._TRANSIENT_ARM_ERRORS))
        for mode, label in (("e22", "写盘 errno 22"), ("sqlite", "读库 disk I/O error")):
            cmd, tag = _flaky_cmd(box, mode, flaky)
            r, retried = S._run_arm(cmd, pause=0.02)
            check("%s 一次 → 退避后重跑通过（rc 0，重跑 1 次）" % label,
                  r.returncode == 0 and retried == 1
                  and "第 2 次运行通过" in (r.stdout or "")
                  and _count(tag) == "2",
                  "rc=%s 重跑=%d 启动=%s" % (r.returncode, retried, _count(tag)))
        cmd, tag = _flaky_cmd(box, "clean", flaky)
        r, retried = S._run_arm(cmd, pause=0.02)
        check("一次通过 → 不重跑",
              r.returncode == 0 and retried == 0 and _count(tag) == "1",
              "rc=%s 重跑=%d 启动=%s" % (r.returncode, retried, _count(tag)))
        cmd, tag = _flaky_cmd(box, "assert", flaky)
        r, retried = S._run_arm(cmd, pause=0.02)
        check("断言失败 → 不重跑（重跑等于放宽断言）",
              r.returncode == 1 and retried == 0 and _count(tag) == "1",
              "rc=%s 重跑=%d 启动=%s" % (r.returncode, retried, _count(tag)))
        cmd, tag = _flaky_cmd(box, "always", flaky)
        r, retried = S._run_arm(cmd, pause=0.02)
        check("一直 errno 22 → 只重跑一次，照常计失败",
              r.returncode == 1 and retried == 1 and _count(tag) == "2",
              "rc=%s 重跑=%d 启动=%s" % (r.returncode, retried, _count(tag)))

        # 接线：cmd_selftest 的插件臂、工具臂两条路径都经 _run_arm，重跑次数
        # 传到汇总。把 _run_arm 换成「凡自检臂一律改跑抽风脚本」的包装——
        # 真臂一条都不执行，轮到哪条、抽不抽风全由这里定。
        sdir = os.path.join(_KIT, "selftest")
        plugin_arm = sorted(f for f in os.listdir(sdir)
                            if f.endswith(".py") and not f.startswith("_"))[0]
        real = S._run_arm
        for mode, want_rc, want in (("e22", 0, "OK*"), ("assert", 1, "FAIL")):
            tags = {}

            def wrapped(cmd, attempts=2, pause=0.5, _mode=mode):
                # cmd = [python, -u, -X, utf8, <selftest 下的臂>, …]
                script = os.path.abspath(cmd[4])
                if os.path.dirname(script) != os.path.abspath(sdir):
                    return real(cmd, attempts, pause)
                name = os.path.basename(script)
                c, tag = _flaky_cmd(box, _mode, flaky)
                tags[name] = tag
                return real(c, pause=0.02)

            out, err = io.StringIO(), io.StringIO()
            S._run_arm = wrapped
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = S.cmd_selftest(argparse.Namespace(
                        kit=True, only="_selfheal," + plugin_arm, tmp=None))
            finally:
                S._run_arm = real
            text = out.getvalue()
            status = re.findall(r"\[\s*\d+/\s*\d+\] (\S+)", text)
            n_all = len(tags)
            launched = sorted(_count(tag) for tag in tags.values())
            head = "cmd_selftest 全部臂%s：" % ("抽风一次" if want_rc == 0 else "断言失败")
            ok = (rc == want_rc and n_all >= 2 and status == [want] * n_all
                  and all(_count(tag) == ("2" if want_rc == 0 else "1")
                          for tag in tags.values()))
            if want_rc == 0:
                ok = ok and ("带 * 的 %d 条" % n_all) in text
            else:
                # 没有「带 * 的」行：断言失败不该被重跑、也不该被记成重跑
                ok = ok and "带 * 的" not in text
            ok = ok and ("自检：%d 个插件臂 + 1 个工具臂，FAIL %d"
                         % (n_all - 1, 0 if want_rc == 0 else n_all)) in text
            check(head + "状态列 %s、末尾计数与启动次数相符" % want, ok,
                  "rc=%s 状态=%s 启动=%s" % (rc, status, launched))
            if want_rc:
                # 失败臂的输出照常回显到 stderr（既有行为，重跑不改变它）
                check("cmd_selftest 全部臂断言失败：臂的报错照常回显到 stderr",
                      "判据失败：不是环境错误" in err.getvalue(),
                      (err.getvalue().strip().splitlines() or [""])[-1][:80])
    finally:
        shutil.rmtree(box, ignore_errors=True)

    print("\nFAIL %d / 断言 %d" % (len(fails), total[0]))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
