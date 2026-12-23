# -*- coding: utf-8 -*-
"""tools/_common.py — 维护者工具的公共路径常量（第五批 5b 单点化）。

21 个工具曾各自复制 `KIT = dirname(dirname(abspath(__file__)))`；本模块把
包根 / 仓库根 / 词库路径收敛为唯一定义，工具改为
`from tools._common import KIT_DIR as KIT`（沿用原局部名，diff 最小）。

运行约束（与全部 tools/*.py 一致）：工具唯一入口是
`python submit.py tools <名字>`（cli/dispatch.py 以包内模块 import 后调用
main()），tools/*.py 不允许直接运行——故包内绝对 import 安全。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import os

KIT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_DIR = os.path.dirname(KIT_DIR)
GLOSSARY_DB = os.path.join(KIT_DIR, "data", "glossary.db")

if __name__ == "__main__":
    # 与其他工具同一守卫口径：本模块只被 import，拒绝直接运行。
    from tools import require_entry
    require_entry("_common")
