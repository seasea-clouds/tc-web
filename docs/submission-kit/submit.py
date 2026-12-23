#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""投稿工具 —— 起手 / 编写检查 / 打包全流程唯一入口。

    submit.py start insight|regulation --slug=<slug> --root=<投稿目录> [--entry-name=<名>] [--langs=zh]
    submit.py check <path> [--json] [--jobs=N] [--no-parity]
    submit.py check <投稿目录根> --all [--yes] [--jobs=N]   # 全库扫描，须确认
    submit.py glossary list|get|add|update|delete|audit|export|import|diff|resolve
                     
    submit.py plugin   list|verify|enable|disable|report
    submit.py rules [--verbose] [--json]
    submit.py preview <path> [--out=<file>]
    submit.py doctor [--root=<dir>] | hygiene | clean --apply
    submit.py pack --root=<投稿目录> [--only=insight|regulation] | version

写作／法规会话只允许通过本入口做内容检查与策略库增删改查。
单次调用开始时一次性载入不可变 PolicyView；插件按内容 hash 热加载；
术语或插件改动在下一次调用生效，同一次调用内 48 语判据一致。
工具包位置由本文件所在目录决定（可解包到任意位置运行）；用户传入的相对
路径按当前工作目录解析。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import os
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

# 兼容面：既有工具臂以 `import submit` 只读引用这些符号
#（_body_mode / _run_arm / _TRANSIENT_ARM_ERRORS / cmd_selftest /
# cmd_start / skeleton_problems）；第二批拆分后原样再导出。
from cli.commands.check import _body_mode          # noqa: E402,F401
from cli.commands.selftest import (_TRANSIENT_ARM_ERRORS,  # noqa: E402,F401
                                   _run_arm, cmd_selftest)
from cli.commands.start import cmd_start, skeleton_problems  # noqa: E402,F401
from cli.dispatch import main                      # noqa: E402


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        # v2.14：stderr 同口径。Windows 下 stderr 走管道默认 GBK，父进程按
        # utf-8 解码会把「[清场]」等诊断损坏成替换字（v4 电池 P10 实测假红）；
        # 诊断流与 stdout 同编码，跨平台管道读取才稳定。
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main(sys.argv))
