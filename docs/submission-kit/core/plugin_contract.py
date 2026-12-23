# -*- coding: utf-8 -*-
"""core/plugin_contract.py — 插件契约的唯一一份定义。

装载器（loader）、注册表（rule_registry）、架构守卫（arch_health）都从这里取
必填常量、必填函数、COVERAGE 词表与受限求值，不再各抄一份。此前三处对
「什么是合法插件」各有一套说法：loader 不要求 COVERAGE，注册表用受限求值，
守卫用 ast.literal_eval——于是 `COVERAGE = _COV`（引用模块内常量）能通过
`rules import`，却会在下一次 `doctor` 里被判 ARCH 错。

受限求值只认字面量与对**已解析模块常量**的引用，不执行任何代码：草稿来自
包外临时目录，导入前的校验不能以「先跑一遍」为代价。

本文件属机制层，不承载任何判据。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import ast

from core.consts import Phase

# 一规则一插件的必填模块常量（顺序即报缺时的列举顺序）
REQUIRED_CONSTS = ("RULE", "RULES", "PHASE", "CATEGORY", "APPLIES_TO", "NEEDS",
                   "SEVERITY", "RATIONALE", "COVERAGE")
# review 从契约移除（2026-12-06 第三批 b）：271/271 插件均为恒等
# `return finding`，框架改为条件调用——模块有 callable 的 review 就过钩子，
# 没有（或非 callable）按恒等处理。确有需求改写 finding 的插件，用显式
# 可选钩子约定：定义 `def review(finding, view)` 即自动生效（HAS_REVIEW
# 语义由「钩子存在」本身承载，不再需要单独常量）。
REQUIRED_FUNCS = ("run",)
RATIONALE_MIN = 80

# COVERAGE.zones / COVERAGE.langs 的合法取值
ZONE_VOCAB = frozenset({"frontmatter", "body", "metadata", "images",
                        "package", "any"})
LANGS_VOCAB = frozenset({"all", "any", "scripted"})

# NEEDS 的合法取值：插件声明「依赖哪些输入工件」，每个值都必须对应
# PackageView / 检查上下文里真实存在的工件（2026-12-06 全量扫描 271 个
# 插件的实值分布归纳；新增值须先登记，经 L3 流程）：
#   parsed/body/master/images/meta/outline/mdx/fm_errors/decode_errors/
#   line_issues/layout/paths/sizes/files/articles → core/view.py 的同名
#   缓存工件（master＝母版工件 master_body/master_lang；body＝view.body(lg)）
#   glossary → 检查上下文中的词库工件（glossary-* 族声明依赖 data/glossary.db）
NEEDS_VOCAB = frozenset({"parsed", "body", "master", "images", "meta",
                         "outline", "mdx", "fm_errors", "decode_errors",
                         "line_issues", "layout", "paths", "sizes", "files",
                         "articles", "glossary"})


def phase_problems(phase):
    """PHASE 取值校验 → 问题列表（空列表 = 合法）。

    PHASE 必须是 core/consts/phases.py 中 Phase 枚举的合法值；执行顺序由
    枚举值本身承载（保序 IntEnum），具名只是把幻数冻结成词表。
    """
    try:
        Phase(phase)
    except (ValueError, TypeError):
        return ["PHASE=%r 不是合法执行阶段（合法值见 core/consts/phases.py "
                "Phase：%s）" % (phase,
                                ", ".join(str(int(p)) for p in Phase))]
    return []


def needs_problems(needs):
    """NEEDS 取值校验 → 问题列表（空列表 = 合法）。"""
    if not isinstance(needs, list):
        return ["NEEDS 必须是字面量列表（依赖的输入工件名）"]
    bad = [x for x in needs if not (isinstance(x, str) and x in NEEDS_VOCAB)]
    if bad:
        return ["NEEDS 含未知工件 %s（合法值 %s）"
                % (bad, ", ".join(sorted(NEEDS_VOCAB)))]
    return []


def eval_node(node, env):
    """模块级常量的受限求值：只认字面量与对**已解析常量**的引用。

    为什么不直接 ast.literal_eval：现网插件普遍写 `RULES = [RULE]`、
    `RATIONALE = {"P75": _TEXT}`、`COVERAGE = _COV`。这些引用在「不执行代码」
    的前提下仍可解，而表达式/函数调用一律拒绝。

    解不了时抛 KeyError（未定义的名字或不支持的节点类型）；调用方按需
    转成自己的人话错误。
    """
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise KeyError(node.id)
    if isinstance(node, ast.List):
        return [eval_node(e, env) for e in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(eval_node(e, env) for e in node.elts)
    if isinstance(node, ast.Set):
        return {eval_node(e, env) for e in node.elts}
    if isinstance(node, ast.Dict):
        out = {}
        for k, v in zip(node.keys, node.values):
            if k is None:
                raise KeyError("**")
            out[eval_node(k, env)] = eval_node(v, env)
        return out
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -eval_node(node.operand, env)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return eval_node(node.left, env) + eval_node(node.right, env)
    raise KeyError(type(node).__name__)


def literal_env(tree):
    """模块顶层「单目标赋值」的受限求值 → {名: 值}。

    不可解的赋值（函数、调用、import 产物）跳过不进 env；后续对它的引用
    会在 eval_node 处报 KeyError，由调用方决定是否算「缺常量」。
    """
    env = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", "")
            if not name:
                continue
            try:
                env[name] = eval_node(node.value, env)
            except Exception:
                pass
    return env


def coverage_problems(cov):
    """COVERAGE 取值的词表校验 → 问题列表（空列表 = 合法）。

    供静态校验（parse_plugin）与架构守卫（arch_health A8）共用，保证两处
    对同一份声明给出同一结论。
    """
    if not isinstance(cov, dict):
        return ["COVERAGE 必须是字面量字典（只允许字面量与模块内常量引用）"]
    out = []
    zones = cov.get("zones")
    if not isinstance(zones, list) or not zones:
        out.append("COVERAGE.zones 必须是非空列表（frontmatter/body/metadata/"
                   "images/package）")
    else:
        bad = [z for z in zones if z not in ZONE_VOCAB]
        if bad:
            out.append("COVERAGE.zones 含未知层级 %s（合法值 %s）"
                       % (bad, sorted(ZONE_VOCAB - {"any"})))
    langs = cov.get("langs")
    if isinstance(langs, str):
        if langs not in LANGS_VOCAB:
            out.append("COVERAGE.langs=%r 不合法（all / any / scripted 或语向列表）"
                       % (langs,))
    elif not isinstance(langs, list):
        out.append("缺 COVERAGE.langs（all / any / scripted / 语向列表）")
    else:
        bad_l = [x for x in langs if not isinstance(x, str)]
        if bad_l:
            out.append("COVERAGE.langs 列表含非字符串项：%r" % (bad_l,))
    return out
