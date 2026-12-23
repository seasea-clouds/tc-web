# -*- coding: utf-8 -*-
"""argparse 装配（第二批入口拆分）：骨架留此，各子命令登记在其命令模块。"""
import argparse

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


from cli.commands import (             start,
                      check,
                      glossary,
                      plugin,
                      rules,
                      doctor,
                      hygiene,
                      clean,
                      selftest,
                      preview,
                      pack,
                      version,
                      tools,
                      hooks,
                      integrity)


def build_parser():
    p = argparse.ArgumentParser(
        prog="submit.py",
        description="投稿工具唯一入口：起手 / 编写检查 / 策略治理 / 打包交付。",
        epilog="""命令分组
  流水线   start 起手 → check 逐篇检查 → pack 双包交付（preview 本地预览）
  治理     glossary 策略库唯一写入口 · plugin 插件启停/同步 · rules 规则表
           · doctor 库与插件一致性 · integrity 完整性自检（防篡改）
           · tools 维护者工具索引与运行入口（tools <名字> [参数]）
           · hooks git 钩子安装（commit-msg 强制 [arch]）
  运维     hygiene 目录白名单报告 · clean 兜底清理 · selftest 自检臂 · version
           （归档文件在 <tmp>/待删除/，需要时直接拷回）

判据变更只有一条合法路径：包外 tmp 写插件草稿 + 同名自检臂 → rules import
（plugins/ 逐文件绑定 sha256，手写文件会被入口归档）；术语/词形经 glossary 改库。
机制层（core/、submit.py）改动须走 README「治理」节的 L3 流程并在提交说明带
[arch]（commit-msg 钩子强制）。细节：根 README.md 与 submission-kit/README.md。""",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", metavar="<子命令>")

    def common(sp):
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--db", metavar="PATH", default=None)
        sp.add_argument("--tmp", metavar="DIR", default=None,
                        help="临时根目录（涉及删除/中间产物的操作必填，"
                             "如 start/check/pack/clean/rules import/rules delete；"
                             "未指定报错）："
                             "删除的文件移到其下 待删除/ 子树，中间过程"
                             "产物以它为根组织；相对路径相对当前工作"
                             "目录解析；**必须在工具包之外**（包内路径"
                             "直接 rc=2，如 --tmp ../tmp）")

    for mod in (start, check, glossary, plugin, rules, doctor, hygiene, clean, selftest, preview, pack, version, tools, hooks, integrity):
        mod.add_args(sub, common)
    return p
