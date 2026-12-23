# -*- coding: utf-8 -*-
"""入口派发（第二批入口拆分）：两段式 main + COMMANDS 注册表。"""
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

from cli.common import (DB_PATH, KIT, _die, _plugins, _policy,
                        _report_skipped, _rel, _strip_entry_tmp,
                        _hygiene)  # noqa: F401
from cli.parser import build_parser

class _Tee(object):
    """把写到终端的内容同时记进内存；只代理，不改变任何输出语义。"""

    def __init__(self, stream, buf):
        self._stream = stream
        self._buf = buf

    def write(self, s):
        self._buf.write(s)
        return self._stream.write(s)

    def writelines(self, lines):
        for s in lines:
            self.write(s)

    def flush(self):
        try:
            self._stream.flush()
        except Exception:
            pass

    def __getattr__(self, name):
        return getattr(self._stream, name)


class _RunSink(object):
    """一次命令的日志与 JSON 存档：给了 --tmp 就落到 <tmp>/{logs,json}/。

    只做归档，不改变 stdout/stderr 的可见行为：`--json` 的 stdout 仍是纯
    JSON（提示写 stderr），非 JSON 命令的报告另存 .out。落盘失败静默降级，
    绝不因归档问题让检查失败。
    """

    def __init__(self, tmp, cmd, want_json):
        self.tmp = _tmp_root.resolve_tmp(tmp)
        self.cmd = cmd or "cmd"
        self.want_json = bool(want_json)
        self.out = io.StringIO()
        self.err = io.StringIO()
        self._old = None

    def __enter__(self):
        if self.tmp:
            self._old = (sys.stdout, sys.stderr)
            sys.stdout = _Tee(sys.stdout, self.out)
            sys.stderr = _Tee(sys.stderr, self.err)
        return self

    def __exit__(self, *_exc):
        if self._old:
            sys.stdout, sys.stderr = self._old
        return False

    @staticmethod
    def _unique(path):
        if not os.path.exists(path):
            return path
        stem, ext = os.path.splitext(path)
        i = 2
        while os.path.exists("%s-%d%s" % (stem, i, ext)):
            i += 1
        return "%s-%d%s" % (stem, i, ext)

    def flush(self, rc=0):
        if not self.tmp:
            return
        try:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            logdir = os.path.join(self.tmp, "logs")
            jsondir = os.path.join(self.tmp, "json")
            os.makedirs(logdir, exist_ok=True)
            os.makedirs(jsondir, exist_ok=True)
            out, err = self.out.getvalue(), self.err.getvalue()
            saved = []
            logp = self._unique(os.path.join(
                logdir, "%s-%s.log" % (self.cmd, stamp)))
            with open(logp, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("# cmd=%s rc=%s at=%s\n"
                         % (self.cmd, rc, time.strftime("%Y-%m-%d %H:%M:%S")))
                fh.write(err)
            saved.append(("日志", logp))
            if self.want_json:
                try:
                    json.loads(out)
                except ValueError:
                    pass
                else:
                    jp = self._unique(os.path.join(
                        jsondir, "%s-%s.json" % (self.cmd, stamp)))
                    with open(jp, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(out)
                    saved.append(("JSON", jp))
            else:
                op = self._unique(os.path.join(
                    logdir, "%s-%s.out" % (self.cmd, stamp)))
                with open(op, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(out)
                saved.append(("输出", op))
            sys.stderr.write("[存档] %s\n" % " ｜ ".join(
                "%s %s" % (k, _rel(p)) for k, p in saved))
        except OSError:
            pass




_REEXEC_MARK = "SUBMIT_KIT_SELFHEALED"


def _reexec_after_heal(argv):
    """机制层刚被自愈还原 → 按干净字节把本次命令重跑一次；返回 None 表示就地继续。

    模块级 import（core/*、plugins/_style）发生在 main() 之前：自愈只修正了
    磁盘，本进程内存里可能已经是被改过的机制层。重新拉起一次（环境变量防
    循环），保证后续执行的是与封签一致的字节。重跑后仍需还原说明归档与
    磁盘互相矛盾，交由 integrity 报告，不再重试。
    """
    import subprocess as _sp
    if os.environ.get(_REEXEC_MARK):
        sys.stderr.write("[自愈] 重跑后仍需还原：sealed.zip 与磁盘互相矛盾，"
                         "请运行 submit.py integrity --tmp <路径> 核对\n")
        return None
    flags = []
    _f = sys.flags
    # 照搬父进程的解释器开关：隔离 / 环境 / 用户 site / 安全路径 / 优化级别，
    # 以及 -X 选项。-X 选项不带值时（如 -X utf8），sys._xoptions 里记的是
    # True 而不是字符串，不能直接拼。
    if _f.isolated:
        flags.append("-I")
    if _f.ignore_environment:
        flags.append("-E")
    if _f.no_user_site:
        flags.append("-s")
    if getattr(_f, "safe_path", 0):
        flags.append("-P")
    if _f.optimize:
        flags.append("-" + "O" * _f.optimize)
    for k, v in sorted(getattr(sys, "_xoptions", {}).items()):
        flags += ["-X", k + "=" + v if isinstance(v, str) else k]
    if _f.dont_write_bytecode:
        flags.append("-B")
    # 父进程带 -u 时 stdout.buffer 是裸 FileIO；子进程保持同样的无缓冲口径
    if getattr(sys.stdout, "buffer", None) is not None \
            and type(sys.stdout.buffer).__name__ == "FileIO":
        flags.append("-u")
    sys.stderr.write("[自愈] 机制层已还原，按干净字节重跑本次命令\n")
    try:
        return _sp.call([sys.executable] + flags + [os.path.abspath(sys.argv[0])]
                        + list(argv[1:]),
                        env=dict(os.environ, **{_REEXEC_MARK: "1"}))
    except OSError as exc:
        return _die("C01 自愈后重跑失败：%s" % exc)



# COMMANDS：三处注册点（SUBCMDS / handlers / build_parser）合并为一张表
# （2026-12-06 第二批）；顺序＝帮助文本里的命令顺序，与拆分前一致。
from cli.commands.check import cmd_check
from cli.commands.clean import cmd_clean
from cli.commands.doctor import cmd_doctor
from cli.commands.glossary import cmd_glossary
from cli.commands.hooks import cmd_hooks
from cli.commands.hygiene import cmd_hygiene
from cli.commands.integrity import cmd_integrity
from cli.commands.pack import cmd_pack
from cli.commands.plugin import cmd_plugin
from cli.commands.preview import cmd_preview
from cli.commands.rules import cmd_rules
from cli.commands.selftest import cmd_selftest
from cli.commands.start import cmd_start
from cli.commands.tools import cmd_tools
from cli.commands.version import cmd_version

COMMANDS = [
    ("start", cmd_start), ("check", cmd_check),
    ("glossary", cmd_glossary), ("plugin", cmd_plugin),
    ("rules", cmd_rules), ("doctor", cmd_doctor),
    ("hygiene", cmd_hygiene), ("clean", cmd_clean),
    ("selftest", cmd_selftest), ("preview", cmd_preview),
    ("pack", cmd_pack), ("version", cmd_version),
    ("tools", cmd_tools), ("hooks", cmd_hooks),
    ("integrity", cmd_integrity),
]
COMMAND_HANDLERS = dict(COMMANDS)
SUBCMDS = set(COMMAND_HANDLERS)


def main(argv):
    # 入口自愈：编写者模式下立刻复原——封签文件被改/被删从 sealed.zip 还原，
    # 清单外新增归档到 <tmp>/待删除/；维护者（持私钥）跳过，改动留到他重签。
    # 封签清单验签失败则拒绝运行。放在最前：--help、透传工具、报错路径都先过
    # 这一关。判据层与注册表不一致（或机制层无法可信还原）时拒绝出结论——见
    # core/selfheal.py 的「哪些异常阻断出结论」：拦的是 check / pack / selftest，
    # 其余命令照常执行（它们正是诊断与修复用的）。
    try:
        from core import selfheal as _sh
        _rep = _sh.heal(KIT)
    except Exception as exc:                      # noqa: BLE001
        # 自愈自身出错 = 工具包处于未知状态。此前这里 `except: pass`，任何
        # 异常都被吞掉后照常出结论。
        return _die("C01 入口自愈失败（%s: %s）：工具包状态未知，本次不出结论；"
                    "请从原始分发包重新解压后使用" % (type(exc).__name__, exc))
    if _rep.get("fatal"):
        return _die("[自愈] %s\n"
                    "  工具包封签清单不可信，请从原始分发包重新解压后使用。"
                    % _rep["fatal"])
    _blocking = list(_rep.get("blocking") or [])
    # 判据层的阻断项只拦**出判读结论**的命令：check（含省略子命令的隐式写法）、
    # pack（以 check 的结论为准入闸门，还把工具包打进分发包）、selftest（对判据
    # 下结论）。带着顶替者或缺席的判据出的结论不可信；归档需要 --tmp，「拒绝
    # 出结论」不需要。其余命令不出结论，而且正是用来诊断和修复这些问题的
    # （rules / plugin / doctor / integrity / version / tools…），照常执行、
    # 阻断项列在 stderr。第一版拦的是全部命令，writer 连 doctor 都看不了。
    # 机制层无法可信还原时不放行任何命令：那时的修法是重新解压分发包，
    # 不是改判据。
    _a1 = argv[1] if len(argv) > 1 else ""
    _verdict = (_a1 in ("check", "pack", "selftest")
                or (bool(_a1) and not _a1.startswith("-") and _a1 not in SUBCMDS))
    if _blocking and (_verdict or _rep.get("untrusted")):
        # 判据层有未登记/被改/缺失的文件，或机制层无法可信还原。两种情况标题与
        # 处理办法分开写：后者没有可信的还原来源，修法只有一个。
        _how = (
            "  处理：从原始分发包重新解压（sealed.zip 与清单对不上，机制层没有"
            "可信的还原来源；任何命令都不放行）。"
            if _rep.get("untrusted") else
            "  处理：① 显式传 --tmp <路径> 重跑，清单外与被改的文件移入 <tmp>/待删除/；"
            "② 登记插件缺失或被改的，用 submit.py rules import|delete 修复"
            "（注册表只存指纹、没有内容备份，无草稿可导入时从原始分发包重新解压；"
            "rules diff / doctor 可看明细，它们不出结论、不受本拦截影响）。")
        return _die("C01 %s：\n  - %s\n%s"
                    % ("工具包机制层无法可信还原，本次不运行" if _rep.get("untrusted")
                       else "工具包判据层与封签/注册表不一致，本次不出结论",
                       "\n  - ".join(_blocking[:8]), _how))
    if _blocking:
        sys.stderr.write("[自愈] 判据层有 %d 项与注册表不一致（本命令不出判读结论，"
                         "照常执行；check / pack / selftest 会被拦下）：%s\n"
                         % (len(_blocking), "; ".join(_blocking[:5])))
    if _rep.get("restored") or _rep.get("archived"):
        sys.stderr.write(
            "[自愈] 还原 %d 个、归档 %d 个（编写者模式；只有维护者可改）\n"
            % (len(_rep["restored"]), len(_rep["archived"])))
    _notes = [e for e in (_rep.get("errors") or []) if e not in set(_blocking)]
    if _notes:
        sys.stderr.write("[自愈] %d 项未处理（不影响本次结论，未阻断）：%s\n"
                         % (len(_notes), "; ".join(_notes[:5])))
    if _rep.get("restored"):
        _rc = _reexec_after_heal(argv)
        if _rc is not None:
            return _rc
    args_in = argv[1:]
    # --tmp 边界（v469）：临时根不许落在工具包内——包内不得有临时目录（H01），
    # 而且 pack 会把包内内容打进分发包。这里放在**最早**：argparse 之前，
    # 透传工具（glossary family-* / tools <名字>）同样先过这一关，否则它们
    # 各自在深处抛 Traceback 而不是干净 rc=2。判定实现在 core.tmp_root。
    _raw_tmp = _tmp_root.argv_tmp(args_in)
    if _raw_tmp:
        try:
            _tmp_root.require_tmp(_raw_tmp)
        except _tmp_root.TmpInsideKit as exc:
            return _die(str(exc))
    # 允许省略 check 子命令（第一个参数是路径），但所有正式调用都写 check
    if args_in and not args_in[0].startswith("-") \
            and args_in[0] not in SUBCMDS:
        args_in = ["check"] + args_in
    # 词族运营工具收编（2026-11-16 架构梳理）：tools/family_* 与 pair_open
    # 的**写库**一律经本入口执行——glossary.db 的合法写入口只有投稿工具与
    # core/db.py 的写函数（铁律；selftest/_db_write_surface.py 钉死：除
    # core/db.py、core/schema.py 外任何文件出现裸 SQL 写即 FAIL）。在
    # argparse 之前短路转发，参数从 action 名之后原样透传给对应工具的
    # main(argv)——工具参数演进不需要改本文件；--dry-run 等安全开关仍由
    # 各工具自身提供。--help 细节请直接看 tools/<工具>.py --help。
    _passthrough = {"family-import": "family_import",
                    "family-recheck": "family_recheck",
                    "family-trim": "family_trim",
                    "pair-open": "pair_open"}
    if (len(args_in) >= 2 and args_in[0] == "glossary"
            and args_in[1] in _passthrough):
        from importlib import import_module
        mod = import_module("tools.%s" % _passthrough[args_in[1]])
        # 透传同样过必装依赖门禁：此前在这里短路返回，绕过了下面的 deps.require。
        deps.require("submit.py glossary %s" % args_in[1])
        passthrough, tool_tmp = _strip_entry_tmp(args_in[2:])
        sink = _RunSink(tool_tmp, "glossary-" + args_in[1], False)
        rc = 2
        with sink:
            rc = mod.main(passthrough)
        sink.flush(rc)
        return 0 if rc is None else int(rc)
    # 工具唯一入口（v468）：`python submit.py tools <名字> [参数...]`。
    # tools/*.py 直接运行会被 `require_entry` 拒绝（退出码 2）；本入口负责
    # 设环境标记、把剩余参数重排进 sys.argv（各工具 main() 用 argparse 默认
    # 读 sys.argv），返回码原样传出。无名字时仍是索引列表。
    if (len(args_in) >= 2 and args_in[0] == "tools"
            and not args_in[1].startswith("-")):
        from importlib import import_module
        from tools import CATALOG, ENTRY_ENV
        name = args_in[1]
        if name.endswith(".py"):
            name = name[:-3]
        if (name + ".py") not in CATALOG:
            sys.stderr.write("未知工具：%s（python submit.py tools 查看索引）\n"
                             % name)
            return 2
        os.environ[ENTRY_ENV] = "submit.py"
        deps.require("submit.py tools %s" % name)
        mod = import_module("tools.%s" % name)
        passthrough, tool_tmp = _strip_entry_tmp(args_in[2:])
        # integrity_seal sign 的前置守卫臂（2026-12-23）需要 --tmp 跑三守卫
        # 臂，而入口级 --tmp 已被 _strip_entry_tmp 剥走统一管归档——这里按
        # 同源口径原样转发（绝对路径），其余工具不受影响。
        if name == "integrity_seal" and tool_tmp \
                and "--tmp" not in passthrough:
            passthrough = passthrough + ["--tmp", os.path.abspath(tool_tmp)]
        sink = _RunSink(tool_tmp, "tools-" + name, False)
        old_argv = sys.argv
        sys.argv = [name + ".py"] + passthrough
        rc = 2
        try:
            with sink:
                rc = mod.main()
        finally:
            sys.argv = old_argv
            sink.flush(rc)
        return 0 if rc is None else int(rc)
    parser = build_parser()
    try:
        args = parser.parse_args(args_in)
    except SystemExit as exc:
        # --help 是 SystemExit(0)，参数错误是 SystemExit(2)。早期一律返回 2，
        # 导致 `submit.py <cmd> --help` 明明打印了帮助却以失败码退出（v468 修）。
        return int(exc.code or 0)
    if not args.cmd:
        parser.print_help(sys.stderr)
        return 2
    # --tmp 无环境变量、无默认值：未指定而又有删除动作时，由 core.tmp_root 报错；
    # 库层经 argv 扫描取得同一显式值（删除点均在主进程，无需广播）。
    handlers = COMMAND_HANDLERS
    # 传了 --tmp 就把本次的日志与 JSON 各存一份到 <tmp>/{logs,json}/；
    # stdout/stderr 的可见行为不变（--json 仍是纯 JSON + stderr 诊断）。
    try:
        sink = _RunSink(getattr(args, "tmp", None), args.cmd,
                        getattr(args, "json", False))
    except _tmp_root.TmpInsideKit as exc:      # 双保险：上面已拦过一次
        return _die(str(exc))
    rc = 2
    try:
        with sink:
            # 必装依赖门禁：PyYAML 缺失时整条命令退出 rc=2 并给安装命令。
            # 只豁免 version（纯读常量），其余命令一律不放行降级路径。
            if args.cmd != "version":
                deps.require("submit.py %s" % args.cmd)
            try:
                rc = handlers[args.cmd](args)
                return rc
            except (loader.PluginError, db.PolicyError, RuntimeError,
                    OSError) as exc:
                rc = _die("C01 %s" % exc)
                return rc
            except db.ConflictError as exc:
                rc = _die("并发冲突：%s" % exc, 3)
                return rc
    finally:
        sink.flush(rc)
