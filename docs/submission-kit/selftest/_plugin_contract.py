# -*- coding: utf-8 -*-
"""工具级自检：插件契约只有一份定义（core/plugin_contract.py）。

背景（2026-12-05 审查）：「什么是合法插件」曾有三套说法——装载器不要求
COVERAGE、注册表用受限求值、架构守卫用 ast.literal_eval。于是
`COVERAGE = _COV`（引用模块内常量）能通过 `rules import`，却会在下一次
`doctor` 里被判 ARCH 错。本臂钉死：

  ① 装载器 / 注册表 / 架构守卫取的是同一份必填常量、下限与 COVERAGE 词表；
  ② `COVERAGE = _COV`：`rules import` 的静态校验与 doctor 的架构守卫同解；
  ③ 真包全部插件同时通过两道门，且两处读到的 COVERAGE 相同；
  ④ 同一份坏声明，两处给出同一句话；
  ④b/④c 坏 PHASE（越界幻数）/ 坏 NEEDS（未知工件）同样两处同解——
     词表唯一定义在 core/plugin_contract（Phase 枚举在 core/consts/phases）；
  ⑤ 受限求值不执行代码：函数调用 / 属性 / 下标 / 比较一律拒绝；
  ⑥ 框架射程过滤（2026-12-07 回流）：APPLIES_TO 是行为而非摆设——
     checker 对「包里实际条目类别 ∩ APPLIES_TO」为空时该插件不开火、
     有交集时正常开火（fixture 探针 + 双向包断言）。

`_` 前缀：验的是契约模块本身，没有对应插件，由 `selftest --kit` 计数。
"""
import ast
import os
import shutil
import sys
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_KIT = os.path.dirname(_HERE)
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)

import _harness as _H                                            # noqa: E402
from core import arch_health as _AH                              # noqa: E402
from core import checker as _CK                                  # noqa: E402
from core import integrity as _IG                                # noqa: E402
from core import loader as _loader                               # noqa: E402
from core import model as _MODEL                                 # noqa: E402
from core import plugin_contract as _PC                          # noqa: E402
from core import rule_registry as _RR                            # noqa: E402

fails = []
total = [0]

PROBE = '''"""T90：契约探针。"""

_ZONES = ["frontmatter", "body"]
_COV = {"langs": "all", "zones": _ZONES}

RULE = "T90"
RULES = [RULE]
PHASE = 30
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = []
SEVERITY = "warning"
ENABLED = True
RATIONALE = {"T90": "探针理由，仅用于自检，不是真实判据。这里只是把长度凑够八十字以上，"
                     "以便通过一规则一插件的 RATIONALE 下限校验，没有别的意思。"
                     "本段文字不承载任何策略含义，也不对应任何实测出处。"}
COVERAGE = _COV


def run(view, emit):
    pass


def review(finding, view):
    return finding
'''

# 射程探针：只声明 insight。run 无条件开火——命中与否完全由框架的
# APPLIES_TO 过滤决定，探针自身不掺任何判据逻辑。
PROBE_AT = '''"""T91：射程探针（APPLIES_TO 行为断言，仅用于自检）。"""

RULE = "T91"
RULES = [RULE]
PHASE = 30
CATEGORY = "text"
APPLIES_TO = ["insight"]
NEEDS = []
SEVERITY = "warning"
RATIONALE = {"T91": "射程探针理由，仅用于本臂的行为断言，不是真实判据。这里只是"
                    "把长度凑够八十字以上，以便通过一规则一插件的 RATIONALE 下限"
                    "校验，没有别的意思。本段不承载任何策略含义，也不对应任何实测"
                    "出处。"}
COVERAGE = {"langs": "all", "zones": ["body"]}


def run(view, emit):
    emit("T91", "warning", "-", "射程探针命中")
'''


def check(name, ok, detail=""):
    total[0] += 1
    print("%-4s %-52s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def _refuses(node_text, env=None):
    try:
        _PC.eval_node(ast.parse(node_text, mode="eval").body, env or {})
    except KeyError:
        return True
    except Exception:
        return False
    return False


def main():
    # ① 同一份定义
    check("装载器与注册表的必填常量是同一份对象",
          _loader.REQUIRED_ATTRS is _PC.REQUIRED_CONSTS
          and _RR.REQUIRED_CONSTS is _PC.REQUIRED_CONSTS)
    check("COVERAGE 词表在注册表与架构守卫是同一份对象",
          _RR.ZONE_VOCAB is _PC.ZONE_VOCAB and _AH.ZONE_VOCAB is _PC.ZONE_VOCAB
          and _RR.LANGS_VOCAB is _PC.LANGS_VOCAB
          and _AH.LANGS_VOCAB is _PC.LANGS_VOCAB)
    check("RATIONALE 下限三处一致",
          _loader.RATIONALE_MIN == _RR.RATIONALE_MIN == _PC.RATIONALE_MIN == 80)
    check("COVERAGE 属必填（装载器与导入同口径）", "COVERAGE" in _loader.REQUIRED_ATTRS)
    check("NEEDS/PHASE 校验函数三处同取（装载器/守卫/导入）",
          _loader.phase_problems is _PC.phase_problems
          and _AH.phase_problems is _PC.phase_problems
          and _loader.needs_problems is _PC.needs_problems
          and _AH.needs_problems is _PC.needs_problems)

    # ② 探针：COVERAGE 经模块内常量两层引用
    rec = _RR.parse_plugin(PROBE, "text-t90.py")
    check("rules import 静态校验接受 COVERAGE = _COV（引用模块内常量）",
          rec["rule"] == "T90" and rec["phase"] == 30)
    box = Path(_H.tmp_root()) / ("plugin-contract-%d" % os.getpid())
    if box.exists():
        shutil.rmtree(box, ignore_errors=True)
    (box / "plugins").mkdir(parents=True)
    (box / "selftest").mkdir()
    probe_py = box / "plugins" / "text-t90.py"
    # 写口走 integrity.write_bytes：刚被读过的文件可能仍被扫描器映射着，
    # 原地截断重写会撞 errno 22（瞬时），那里会退避重试。
    _IG.write_bytes(str(probe_py), PROBE.encode("utf-8"))
    (box / "selftest" / "text-t90.py").write_bytes(b"import _harness\n")
    try:
        found, cov = _AH._coverage_of(str(probe_py))
        check("doctor 架构守卫读出同一个 COVERAGE",
              found and cov == {"langs": "all",
                                "zones": ["frontmatter", "body"]}, repr(cov))
        arch = _AH.audit(str(box))
        check("探针插件通过架构守卫 A6/A7/A8", not arch["errors"],
              "; ".join(arch["errors"][:2]))

        # ④ 同一份坏声明（zones 含未知层级）：两处给同一句话
        src_bad = PROBE.replace('_ZONES = ["frontmatter", "body"]',
                                '_ZONES = ["body", "nope"]')
        _IG.write_bytes(str(probe_py), src_bad.encode("utf-8"))
        try:
            _RR.parse_plugin(src_bad, "text-t90.py")
            imp_msg = ""
        except _RR.RegistryError as exc:
            imp_msg = str(exc)
        arch_bad = [e for e in _AH.audit(str(box))["errors"] if "COVERAGE" in e]
        check("同一份坏声明：导入校验与架构守卫结论一致",
              bool(imp_msg) and len(arch_bad) == 1
              and arch_bad[0].endswith(imp_msg),
              "%s | %s" % (imp_msg, arch_bad[:1]))

        # ④b 同一份坏声明（PHASE 幻数越界）：两处给同一句话
        src_bad_ph = PROBE.replace("PHASE = 30", "PHASE = 99")
        _IG.write_bytes(str(probe_py), src_bad_ph.encode("utf-8"))
        try:
            _RR.parse_plugin(src_bad_ph, "text-t90.py")
            imp_msg = ""
        except _RR.RegistryError as exc:
            imp_msg = str(exc)
        arch_ph = [e for e in _AH.audit(str(box))["errors"] if "PHASE" in e]
        check("坏 PHASE（越界幻数）：导入校验与架构守卫结论一致",
              bool(imp_msg) and len(arch_ph) == 1
              and arch_ph[0].endswith(imp_msg),
              "%s | %s" % (imp_msg, arch_ph[:1]))

        # ④c 同一份坏声明（NEEDS 未知工件）：两处给同一句话
        src_bad_nd = PROBE.replace("NEEDS = []", 'NEEDS = ["nope"]')
        _IG.write_bytes(str(probe_py), src_bad_nd.encode("utf-8"))
        try:
            _RR.parse_plugin(src_bad_nd, "text-t90.py")
            imp_msg = ""
        except _RR.RegistryError as exc:
            imp_msg = str(exc)
        arch_nd = [e for e in _AH.audit(str(box))["errors"] if "NEEDS" in e]
        check("坏 NEEDS（未知工件）：导入校验与架构守卫结论一致",
              bool(imp_msg) and len(arch_nd) == 1
              and arch_nd[0].endswith(imp_msg),
              "%s | %s" % (imp_msg, arch_nd[:1]))
    finally:
        shutil.rmtree(box, ignore_errors=True)

    # ③ 真包：每个插件两道门都过，且两处读到的 COVERAGE 相同
    pdir = os.path.join(_KIT, "plugins")
    bad, n = [], 0
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".py") or name.startswith("_"):
            continue
        n += 1
        path = os.path.join(pdir, name)
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        try:
            env = _PC.literal_env(ast.parse(src))
            imp = _RR.parse_plugin(src, name)
            found, cov = _AH._coverage_of(path)
            if (not found or cov != env.get("COVERAGE")
                    or imp["rule"] != env.get("RULE")):
                bad.append(name)
        except Exception as exc:
            bad.append("%s(%s)" % (name, type(exc).__name__))
    check("真包 %d 个插件：导入校验与架构守卫同解" % n, not bad,
          ", ".join(bad[:4]))
    cov_err = [e for e in _AH.audit(_KIT)["errors"] if "COVERAGE" in e]
    check("真包 doctor：没有 COVERAGE 相关的 ARCH 错", not cov_err,
          cov_err[:1])

    # ⑤ 受限求值不执行代码
    check("受限求值：拒绝函数调用", _refuses("__import__('os').system('x')"))
    check("受限求值：拒绝属性访问", _refuses("os.system"))
    check("受限求值：拒绝下标", _refuses("_COV['zones']", {"_COV": {}}))
    check("受限求值：拒绝比较与布尔运算",
          _refuses("1 == 1") and _refuses("x and y"))
    check("受限求值：未定义名字报 KeyError", _refuses("NOT_DEFINED"))
    check("受限求值：拒绝乘法/幂（拼长字符串也不行）",
          _refuses("'x' * 90") and _refuses("2 ** 10"))
    check("受限求值：字面量相加、列表拼接可用",
          _PC.eval_node(ast.parse("'a' + 'b'", mode="eval").body, {}) == "ab"
          and _PC.eval_node(ast.parse("_Z + ['body']", mode="eval").body,
                            {"_Z": ["frontmatter"]})
          == ["frontmatter", "body"])
    env = _PC.literal_env(ast.parse("A = 1\nB = A + 2\nC = [B, 'x']\n"
                                    "D = str(A)\n"))
    check("literal_env：只收可解的模块常量",
          env == {"A": 1, "B": 3, "C": [3, "x"]}, repr(env))

    # ⑥ 框架射程过滤：APPLIES_TO 是行为而非摆设（2026-12-07 回流）。
    # 独立临时 kit（box_at）装射程探针，checker 经 Context(kit_dir=…) 对两个
    # 临时包各跑一轮：纯 regulation 包必须不开火，含 insight 条目的包必须开火。
    box_at = Path(_H.tmp_root()) / ("plugin-contract-at-%d" % os.getpid())
    if box_at.exists():
        shutil.rmtree(box_at, ignore_errors=True)
    (box_at / "plugins").mkdir(parents=True)
    _IG.write_bytes(str(box_at / "plugins" / "text-t91.py"),
                    PROBE_AT.encode("utf-8"))
    # 包根＝含 insight/|regulation/ 顶层的那一层；slug 层当包根会让
    # articles 为空、触发「空包照跑」分支，射程过滤就不生效了。
    pkg_reg = box_at / "pkg-reg"
    pkg_ins = box_at / "pkg-ins"
    (pkg_reg / "regulation" / "demo").mkdir(parents=True)
    (pkg_ins / "insight" / "demo").mkdir(parents=True)
    (pkg_reg / "regulation" / "demo" / "content.md").write_bytes(
        "reg。".encode("utf-8"))
    (pkg_ins / "insight" / "demo" / "content.md").write_bytes(
        "ins。".encode("utf-8"))
    saved_rules = _MODEL.get_known_rules()
    try:
        _MODEL.set_known_rules(frozenset(saved_rules) | {"T91"})
        r_reg = {f.rule for f in _CK.check(
            str(pkg_reg),
            ctx=_MODEL.Context(glossary_disabled=True, kit_dir=str(box_at)))}
        r_ins = {f.rule for f in _CK.check(
            str(pkg_ins),
            ctx=_MODEL.Context(glossary_disabled=True, kit_dir=str(box_at)))}
    finally:
        _MODEL.set_known_rules(saved_rules)
    check("框架射程过滤：声明外 kind 不开火、声明内 kind 正常开火",
          "T91" not in r_reg and "T91" in r_ins,
          "reg=%s ins=%s" % (sorted(r_reg), sorted(r_ins)))

    print("\nFAIL %d / 断言 %d" % (len(fails), total[0]))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
