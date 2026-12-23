# -*- coding: utf-8 -*-
"""架构守卫：把「判据该写在哪」从口头纪律变成可机检的读数。

终态：
  判据实现**只在 `plugins/`**（一规则一文件）；术语契约与受控词表**只在
  `data/glossary.db`**（terms/anchors/forms + lexicons 两族表）；`plugins/_lexicon.py`
  只是访问层（取行 → 整形 → 缓存），不含词形数据。
  `core/` 只剩事实与调度：解析、装载、视图、策略库、插件发现、预览。

本模块只做五类断言，全部只读、零副作用：
  A1 core 内不得出现判据实现——`core/rules/`、`core/engine.py` 必须不存在，
     `core/**` 的 `add(` 发射点只允许出现在 `core/checker.py` 的包级守卫段，
     且规则 ID 必须在 CORE_GUARD_RULES 白名单内。
  A2 `tests/` 不得回流——回归只有 `selftest/` 一条路。
  A5 判据实现只在 `plugins/`：`core/` 与 `submit.py` 不得出现 `RULE = "..."`。
  A6/A7 一规则一插件：插件与自检 1:1，必填常量齐全，COVERAGE 字面量合法。
  A9 词表归数据层：`core/` 不得 import `plugins/`（防反向依赖）；
     `plugins/` 只允许一个词表访问层 `_lexicon.py`（数据一律进库，不许再长出
     `_lexicon_<x>.py` 数据模块），且该文件不得夹带判据、必须被至少一处 import。
     4d 扩展：上述纯度（契约常量 / run·review / emit）与死代码检查覆盖
     全部 `plugins/_*.py` 共享模块。

分级：errors 锁红（doctor FAIL / check 的 C01），warnings 只登记。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。

from __future__ import annotations

import ast
import os
import re

from core.plugin_contract import (
    LANGS_VOCAB, ZONE_VOCAB, coverage_problems, eval_node, literal_env,
    needs_problems, phase_problems,
)

# core 允许发射的规则：都是「包读不出/结构不成立」的包级守卫，必须在插件层
# 之前给出——包坏了连 PackageView 都构造不出来，插件根本没机会跑。
#   F10  包不可安全读取/非法 UTF-8（load_package 抛错时的兜底；编码类判据
#        本体在 plugins/input-encoding.py）
#   M03  条目 slug 重复
#   C01  策略库未加载、契约配置错误、插件运行失败（工具配置，不是稿件缺陷）
# 2026-12-05 收窄：此前白名单还有 S01/S05/S06，而它们早已写成插件
# （structure-top-layout / structure-file-type / structure-package-size），
# core 不再发射。白名单比实际发射面宽，等于给「把这三条写回 core」留口子。
CORE_GUARD_RULES = frozenset({"C01", "F10", "M03"})

# A1 的白名单文件名：只有它能发射包级守卫规则
_CHECKER_FILE = "checker.py"

# 词表访问层：全工具包唯一一个（数据在 data/glossary.db）
_LEXICON_FILE = "_lexicon" + ".py"


# ZONE_VOCAB / LANGS_VOCAB 取自 core.plugin_contract（与 rules import 同一份词表）。


def _coverage_of(path):
    """读插件的 COVERAGE 声明；返回 (found, value)。不执行插件。

    求值口径与 `rules import` 的静态校验一致（core.plugin_contract）：只认
    字面量与对模块内常量的引用。此前这里用 ast.literal_eval，
    `COVERAGE = _COV` 能通过导入、却会在下一次 doctor 里被判 ARCH 错。
    """
    try:
        tree = ast.parse(_read(path))
    except SyntaxError:
        return True, None
    env = literal_env(tree)
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "COVERAGE":
            try:
                return True, eval_node(n.value, env)
            except Exception:
                return True, None
    return False, None


def _needs_phase_of(path):
    """读插件的 NEEDS / PHASE 声明；返回 (needs, phase)，解不出返回 None。

    求值口径与 `rules import`、装载器一致（core.plugin_contract）：只认
    字面量与对模块内常量的引用；不执行插件。
    """
    try:
        tree = ast.parse(_read(path))
    except SyntaxError:
        return None, None
    env = literal_env(tree)
    needs = phase = None
    for n in tree.body:
        if not isinstance(n, ast.Assign):
            continue
        name = getattr(n.targets[0], "id", "")
        if name == "NEEDS" and needs is None:
            try:
                needs = eval_node(n.value, env)
            except Exception:
                needs = None
        elif name == "PHASE" and phase is None:
            try:
                phase = eval_node(n.value, env)
            except Exception:
                phase = None
    return needs, phase


# 新形态插件命名：<category>-<name>.py（分类-名称，全小写 kebab）
NEW_PLUGIN_RE = re.compile(r"^[a-z][a-z0-9]*-[a-z0-9]+(?:-[a-z0-9]+)*\.py$")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


# A9 共享层纯度判定（2026-12-07 4d，唯一定义）：plugins/_*.py 不得夹带判据
# 形态——契约常量赋值 / run·review 定义 / emit 调用。doctor A9 与
# `rules adopt` 的「未登记共享模块入册前置」共用同一份。
SHARED_BANNED_ASSIGN = frozenset({
    "RULE", "RULES", "PHASE", "CATEGORY", "APPLIES_TO",
    "NEEDS", "SEVERITY", "RATIONALE", "COVERAGE"})


def shared_purity_problems(tree):
    """共享层模块 AST → 判据形态问题描述列表（空 = 纯净）。"""
    probs = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            if node.name in ("run", "review"):
                probs.append("def %s(" % node.name)
            continue
        targets = []
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) \
                and isinstance(node.target, ast.Name):
            targets = [node.target.id]
        hit = sorted(set(targets) & SHARED_BANNED_ASSIGN)
        if hit:
            probs.append("常量 %s" % ", ".join(hit))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "emit":
            probs.append("emit( 调用")
            break
    return probs


def _audit_a1_no_impl_in_core(kit_dir, errors, stats):
    """A1：core（含 cli/）不得出现判据实现。

    add( 发射点只许 core/checker.py 发射包级守卫规则；core/rules/ 与
    core/engine.py 不得存在。2026-12-06 第二批起递归范围覆盖 cli/——
    入口命令层迁入 cli/ 包后，cli/ 同样不得出现 add( 发射点。
    """
    core = os.path.join(kit_dir, "core")
    rules_dir = os.path.join(core, "rules")
    if os.path.isdir(rules_dir):
        errors.append(
            "ARCH core/rules/ 仍然存在：判据实现只允许写在 plugins/，"
            "core/ 不得出现规则实现目录。")
    eng = os.path.join(core, "engine.py")
    if os.path.isfile(eng):
        errors.append(
            "ARCH core/engine.py 仍然存在：core 只提供事实与调度，"
            "不存在统一门面；调用方直接 import 真实模块。")

    add_re = re.compile(r'add\(\s*"([A-Z][A-Z0-9]+)"')
    checked = 0
    # core/ 现在含子包（consts/ 分包）：守卫必须递归扫，不能只看顶层 .py，
    # 否则往 consts/<分片>.py 里塞发射点会绕过 A1。
    for base, dirs, files in os.walk(core):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            rel = os.path.relpath(path, kit_dir).replace(os.sep, "/")
            hits = add_re.findall(_read(path))
            if not hits:
                continue
            checked += 1
            if rel != "core/" + _CHECKER_FILE:
                errors.append(
                    "ARCH %s 出现 add( 发射点（%s）：core 只提供事实与调度，"
                    "判据必须写成 plugins/<分类>-<名称>.py。"
                    % (rel, ",".join(sorted(set(hits))[:4])))
                continue
            # checker.py 自己：发射规则必须都在包级守卫白名单内
            #（原实现该检查缩进在文件循环体内，唯一可达路径就是 checker.py，
            #  5e 拆函数时理顺到分支内，行为不变。）
            bad = sorted(set(hits) - CORE_GUARD_RULES)
            if bad:
                errors.append(
                    "ARCH core/checker.py 发射了非包级守卫规则 %s：只有 %s 允许留在"
                    " core（包读不出/结构不成立时插件无法运行）；其余规则请写插件。"
                    % (bad, sorted(CORE_GUARD_RULES)))
    stats["core_files_with_add"] = checked

    cli_dir = os.path.join(kit_dir, "cli")
    if os.path.isdir(cli_dir):
        for base, dirs, files in os.walk(cli_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                if not name.endswith(".py"):
                    continue
                path = os.path.join(base, name)
                rel = os.path.relpath(path, kit_dir).replace(os.sep, "/")
                hits = add_re.findall(_read(path))
                if hits:
                    errors.append(
                        "ARCH %s 出现 add( 发射点（%s）：cli/ 只提供事实与"
                        "调度，判据必须写成 plugins/<分类>-<名称>.py。"
                        % (rel, ",".join(sorted(set(hits))[:4])))


def _audit_a2_no_tests_dir(kit_dir, errors, stats):
    """A2：tests/ 不得回流——回归只有 selftest/ 一条路。"""
    tests = os.path.join(kit_dir, "tests")
    if os.path.isdir(tests):
        extra = sorted(n for n in os.listdir(tests) if n.endswith(".py"))
        stats["tests_files"] = len(extra)
        errors.append(
            "ARCH tests/ 目录重新出现（%d 个 .py）：回归统一写 "
            "selftest/<插件同名>.py（一规则一臂），不允许另起测试目录。"
            % len(extra))


def _audit_a5_rule_consts_only_plugins(kit_dir, errors):
    """A5：RULE 常量只许出现在 plugins/——core/、cli/、submit.py 全部禁止。

    2026-11-12 M6 修正：原实现只扫 submit.py，与「core/ 与 submit.py」的
    宣称不符；2026-12-06 第二批起递归覆盖 core/ 与 cli/（含 consts/ 分片）。
    """
    a5_targets = ["submit.py"]
    core_dir = os.path.join(kit_dir, "core")
    if os.path.isdir(core_dir):
        # 同样递归：consts/ 分包后的分片也必须受 A5 约束。
        for base, dirs, files in os.walk(core_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            a5_targets += [os.path.relpath(os.path.join(base, n), kit_dir)
                           .replace(os.sep, "/")
                           for n in sorted(files) if n.endswith(".py")]
    cli_dir = os.path.join(kit_dir, "cli")
    if os.path.isdir(cli_dir):
        for base, dirs, files in os.walk(cli_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            a5_targets += [os.path.relpath(os.path.join(base, n), kit_dir)
                           .replace(os.sep, "/")
                           for n in sorted(files) if n.endswith(".py")]
    for rel in a5_targets:
        path = os.path.join(kit_dir, rel)
        if not os.path.isfile(path):
            continue
        body = _read(path)
        if re.search(r'(?m)^RULE\s*=\s*["\']', body):
            errors.append(
                "ARCH %s 内出现 RULE 常量：判据实现只能放 plugins/，"
                "CLI 只调用插件。" % rel)


def _audit_a6a7a8_plugin_contract(kit_dir, errors, stats):
    """A6/A7：一规则一插件、插件与自检 1:1、只许 emit；
    A8：COVERAGE / NEEDS / PHASE 词表与 import 门同解。"""
    plugins_dir = os.path.join(kit_dir, "plugins")
    selftest_dir = os.path.join(kit_dir, "selftest")
    if os.path.isdir(plugins_dir):
        newp = sorted(n for n in os.listdir(plugins_dir)
                      if NEW_PLUGIN_RE.match(n))
        stats["new_plugins"] = len(newp)
        st_set = set()
        if os.path.isdir(selftest_dir):
            st_set = {n for n in os.listdir(selftest_dir)
                      if n.endswith(".py") and not n.startswith("_")}
        stats["selftests"] = len(st_set)
        for n in newp:
            if n not in st_set:
                errors.append(
                    "ARCH 插件 %s 缺同名自检 selftest/%s：一规则一插件必须配一条"
                    "自检臂（注入缺陷→报红→还原→转绿）。" % (n, n))
        for n in sorted(st_set - set(newp)):
            errors.append(
                "ARCH selftest/%s 没有同名插件：自检必须与插件 1:1，否则"
                "孤儿自检会长期假绿。" % n)
        for n in newp:
            body = _read(os.path.join(plugins_dir, n))
            if 'add("' in body:
                errors.append(
                    "ARCH 插件 %s 内出现 add(\"：新形态插件只许 "
                    "emit(rule, severity, slug, detail)。" % n)
            for need in ("RULE =", "RULES =", "PHASE =", "CATEGORY =",
                         "APPLIES_TO =", "NEEDS =", "SEVERITY =",
                         "RATIONALE =", "def run("):
                if need not in body:
                    errors.append("ARCH 插件 %s 缺 `%s`：一规则一插件的必填"
                                  "信息不全。" % (n, need))
            # A8：COVERAGE 是自检「注入点是否在射程内」的唯一依据。
            found, cov = _coverage_of(os.path.join(plugins_dir, n))
            if not found:
                errors.append(
                    "ARCH 插件 %s 缺 COVERAGE：必须声明判据真实射程 "
                    "COVERAGE = {\"langs\": ..., \"zones\": [...]}，"
                    "自检台架据此拦截「注入落在射程外」的空臂。" % n)
            else:
                # 词表与写法校验与 `rules import` 共用同一份（coverage_problems）：
                # 两处对同一份声明不再给出不同结论。
                for prob in coverage_problems(cov):
                    errors.append("ARCH 插件 %s 的 %s" % (n, prob))
            # A8 续：NEEDS / PHASE 词表同解（core/plugin_contract 唯一定义，
            # `rules import` 与装载器取同一份函数）。
            needs, phase = _needs_phase_of(os.path.join(plugins_dir, n))
            for prob in phase_problems(phase):
                errors.append("ARCH 插件 %s 的 %s" % (n, prob))
            for prob in needs_problems(needs):
                errors.append("ARCH 插件 %s 的 %s" % (n, prob))


def _audit_a9_vocab_direction_and_purity(kit_dir, errors, warnings, stats):
    """A9：依赖方向（core 不得 import plugins/）、词表单一性、共享层纯度与死代码。"""
    core = os.path.join(kit_dir, "core")
    # 受控词表与依赖方向：core/ 不得 import plugins/；词表必须是纯数据，
    # 且被至少一处 import（防「加了表没人用」的死表）。2026-11-13 收口：
    # 4 个受控词表从 core/ 迁到 plugins/_lexicon_*.py。
    plug_imports = set()
    for base, dirs, files in os.walk(core):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            try:
                tree = ast.parse(_read(path))
            except SyntaxError:
                continue
            mods = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods.extend(a.name for a in node.names)
                elif isinstance(node, ast.ImportFrom):
                    mods.append(node.module or "")
            if any(m == "plugins" or m.startswith("plugins.") for m in mods):
                plug_imports.add(
                    os.path.relpath(path, kit_dir).replace(os.sep, "/"))
    stats["core_plugins_imports"] = len(plug_imports)
    if plug_imports:
        errors.append(
            "ARCH core/ 出现对 plugins/ 的依赖（%s）：core 只提供事实与调度，"
            "受控词表与判据都归实现层。反向依赖会让 core 无法脱离 plugins "
            "独立运行，也让插件启停能改掉 core 的行为（A9）。"
            % ", ".join(sorted(plug_imports)))

    plugins_dir = os.path.join(kit_dir, "plugins")
    lexicons = []
    if os.path.isdir(plugins_dir):
        lexicons = sorted(n for n in os.listdir(plugins_dir)
                          if n.startswith("_lexicon") and n.endswith(".py"))
    stats["lexicons"] = len(lexicons)
    if lexicons and lexicons != [_LEXICON_FILE]:
        errors.append(
            "ARCH plugins/ 只允许一个词表访问层 %s，实际有 %s：词形数据一律进"
            " data/glossary.db 的 lexicons 表，不许再长出数据模块（A9）。"
            % (_LEXICON_FILE, ", ".join(lexicons)))
    # add( 只认带规则号的发射形态 add("，避免把 set().add(x) 误判成判据
    pure_bad = ("RULE =", "RULE=", "PHASE", "def run(", "def review(",
                "emit(", 'add("')
    if _LEXICON_FILE in lexicons:
        body = _read(os.path.join(plugins_dir, _LEXICON_FILE))
        bad = [t for t in pure_bad if t in body]
        if bad:
            errors.append(
                "ARCH plugins/%s 是词表访问层却含 %s：只许取行/整形/缓存，"
                "判据必须另写 plugins/<分类>-<名称>.py（A9）。"
                % (_LEXICON_FILE, " / ".join(bad)))
        # 反向检查：访问层被谁 import（死代码检测）
        pat = re.compile(r"(?:from|import)\s+[\w.]*%s\b" % re.escape("_lexicon"))
        used = 0
        for d in (core, plugins_dir, os.path.join(kit_dir, "selftest"),
                  os.path.join(kit_dir, "tools")):
            if not os.path.isdir(d):
                continue
            for base, dirs, files in os.walk(d):
                dirs[:] = sorted(x for x in dirs if x != "__pycache__")
                for name in sorted(files):
                    if not name.endswith(".py") or name == _LEXICON_FILE:
                        continue
                    if pat.search(_read(os.path.join(base, name))):
                        used += 1
        stats["lexicon_consumers"] = used
        if not used:
            errors.append(
                "ARCH plugins/%s 没有任何消费方：词表访问层必须被至少一个判据"
                "插件 import，否则是死代码（A9）。" % _LEXICON_FILE)

    # A9 扩展（2026-12-07 第四批 4d）：纯度与死代码检查覆盖全部共享层
    # plugins/_*.py（不再只盯 _lexicon）。报告 §4.4：A9 原先只清点 _lexicon*，
    # 对其余共享模块不做纯度检查、不查「加了没人用」。
    shared = sorted(n for n in os.listdir(plugins_dir)
                    if n.startswith("_") and n.endswith(".py")
                    and n != "__init__.py") if os.path.isdir(plugins_dir) else []
    stats["shared_files"] = len(shared)
    # 判据形态的 AST 判定：契约常量赋值 / run·review 定义 / emit 调用
    # （判定函数 shared_purity_problems 为唯一定义，rules adopt 的
    # 「未登记共享模块入册前置」复用同一份。）
    for name in shared:
        stem = name[:-3]
        path = os.path.join(plugins_dir, name)
        try:
            tree = ast.parse(_read(path))
        except SyntaxError:
            continue
        probs = shared_purity_problems(tree)
        if probs:
            errors.append(
                "ARCH plugins/%s 是共享层却含 %s：判据必须另写 "
                "plugins/<分类>-<名称>.py（A9）。" % (name, " / ".join(probs)))
        # 死代码检查：共享模块必须被消费（插件优先；只有臂/工具消费给 warning）
        if stem == "_lexicon":
            continue    # _lexicon 已有同款检查（上方）
        pat = re.compile(r"(?:from|import)\s+[\w.]*\b%s\b" % re.escape(stem))
        used_by = {"plugin": 0, "other": 0}
        for base, dirs, files in os.walk(plugins_dir):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for fname in sorted(files):
                if not fname.endswith(".py") or fname.startswith("_"):
                    continue
                if pat.search(_read(os.path.join(base, fname))):
                    used_by["plugin"] += 1
        for d in (core, os.path.join(kit_dir, "selftest"),
                  os.path.join(kit_dir, "tools")):
            if not os.path.isdir(d):
                continue
            for b2, d2, f2 in os.walk(d):
                d2[:] = sorted(x for x in d2 if x != "__pycache__")
                for fname in sorted(f2):
                    if not fname.endswith(".py"):
                        continue
                    if pat.search(_read(os.path.join(b2, fname))):
                        used_by["other"] += 1
        if not used_by["plugin"] and not used_by["other"]:
            errors.append(
                "ARCH plugins/%s 没有任何消费方：共享模块必须被至少一个判据"
                "插件 import，否则是死代码（A9）。" % name)
        elif not used_by["plugin"]:
            warnings.append(
                "ARCH plugins/%s 只有臂/工具消费、没有判据插件 import："
                "确认它确属机制层而非判据（A9）。" % name)


def audit(kit_dir):
    """返回 {"errors": [...], "warnings": [...], "stats": {...}}。

    第五批 5e：按审计项拆为独立函数，本函数只编排。输出与拆分前逐条
    一致（顺序即 A1→A2→A5→A6/A7/A8→A9；warnings 仅 A9 末段产生）。
    """
    kit_dir = os.path.abspath(kit_dir)
    errors, warnings, stats = [], [], {}
    _audit_a1_no_impl_in_core(kit_dir, errors, stats)
    _audit_a2_no_tests_dir(kit_dir, errors, stats)
    _audit_a5_rule_consts_only_plugins(kit_dir, errors)
    _audit_a6a7a8_plugin_contract(kit_dir, errors, stats)
    _audit_a9_vocab_direction_and_purity(kit_dir, errors, warnings, stats)
    return {"errors": errors, "warnings": warnings, "stats": stats}
