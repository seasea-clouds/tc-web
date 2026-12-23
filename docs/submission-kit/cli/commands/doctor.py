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
                        _strip_entry_tmp,
                        _schema_check, _longpath_hint,
                        _path_length_audit)  # noqa: F401

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 doctor 块）。"""
    d = sub.add_parser("doctor", help="【治理】库/插件/契约三方一致性体检（改动后的必跑项）")
    d.add_argument("--root", default=None,
                   help="项目根（旧名扫描 + 契约孤儿锚/锚过宽检查用）；"
                        "显式给到含 submission/ 的目录才启用母版相关检查，"
                        "缺省用工具包目录")
    d.add_argument("--fix-longpaths", action="store_true", dest="fix_longpaths",
                   help="Windows：把 LongPathsEnabled 设为 1（需管理员）；"
                        "Linux/macOS 无需此开关")
    common(d)


def _enable_longpaths():
    """把 LongPathsEnabled 设为 1；返回 None 表示成功，否则返回原因。"""
    if os.name != "nt":
        return "仅 Windows 适用（Linux/macOS 没有 260 字符路径限制）"
    try:
        import winreg
        with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\FileSystem", 0,
                winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "LongPathsEnabled", 0, winreg.REG_DWORD, 1)
        return None
    except OSError as exc:
        return ("写入注册表失败（需要管理员权限）：%s；请以管理员身份运行 "
                "`python submit.py doctor --fix-longpaths`，或手动把 "
                "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem\\"
                "LongPathsEnabled 设为 1 后重启终端" % exc)


def _template_contract_check():
    """template 契约自足体检：站方契约的唯一来源必须自己就带全。

    站方形态契约（CTA、图片引用、references、法规两段式）只认 template/
    样例这一处来源；样例缺任何一项，新条目就没有可照抄的正形。逐项断言，
    缺项进 doctor problems（rc=2），防止「没人注意时悄悄腐化」。
    """
    problems = []
    for kind, marker in (("insight", "/zh/packages/"),
                         ("regulation", "<!-- original -->")):
        tdir = os.path.join(KIT, "template", kind)
        if not os.path.isdir(tdir):
            problems.append("template 契约自足：缺少 template/%s" % kind)
            continue
        samples = sorted(d for d in os.listdir(tdir)
                         if os.path.isdir(os.path.join(tdir, d)))
        if len(samples) != 1:
            problems.append("template 契约自足：%s 下应恰一个样例，实际 %d"
                            % (kind, len(samples)))
            continue
        zh_dir = os.path.join(tdir, samples[0], "content", "zh")
        mdx = glob.glob(os.path.join(zh_dir, "*.mdx"))
        if not mdx:
            problems.append("template 契约自足：%s 样例缺 zh 母版" % kind)
            continue
        s = io.open(mdx[0], encoding="utf-8", newline="").read()
        if marker not in s:
            problems.append("template 契约自足：%s zh 样例缺 %s"
                            % (kind, marker))
        if kind == "insight":
            if not re.search(r"(?m)^!\[.+\]\(/images/insights/", s):
                problems.append("template 契约自足：insight zh 样例缺图片引用行")
            ref_seg = re.search(r"(?ms)^references:.*?(?=^---)", s)
            n_refs = len(re.findall(r"(?m)^\s+-\s+title:", ref_seg.group(0))) \
                if ref_seg else 0
            if n_refs < 3:
                problems.append("template 契约自足：insight zh 样例 references "
                                "仅 %d 条（须 ≥3）" % n_refs)
            if not os.path.isfile(os.path.join(tdir, samples[0], "images",
                                               samples[0], "cover.webp")):
                problems.append("template 契约自足：insight 样例缺 cover.webp")
        else:
            body = s.split("<!-- original -->", 1)
            if len(body) < 2 or not body[0].strip() or not body[1].strip():
                problems.append("template 契约自足：regulation zh 样例两段式"
                                "有一段为空")
    return problems


def cmd_doctor(args):
    if getattr(args, "fix_longpaths", False):
        err = _enable_longpaths()
        if err:
            return _die("[longpaths] %s" % err)
        sys.stderr.write("LongPathsEnabled=1 已开启"
                         "（已运行的程序需重开终端/重启才生效）\n")
    plugins, skipped = _plugins(tolerant=True)
    policy = _policy(args)
    root = os.path.abspath(args.root) if args.root else KIT
    problems = db.doctor(args.db or DB_PATH, KIT, plugins=plugins)
    declared, missing = loader.coverage(plugins)
    if skipped:
        problems.append("插件装载被跳过 %d 个：%s"
                        % (len(skipped), ", ".join(
                            s["file"] for s in skipped[:5])))
    if missing:
        problems.append("规则注册表未声明：%s" % sorted(missing))
    # 规则注册表是插件白名单的依据：缺失/不可读/与磁盘不一致都必须在这里
    # 判红，否则「手工往 plugins/ 塞一条规则」就只剩封签这一道防线。
    from core.consts import REGISTRY_ERROR as _REG_ERR
    if _REG_ERR:
        problems.append("规则注册表：%s" % _REG_ERR)
    _reg, _reg_err = rule_registry.try_load(KIT)
    if _reg is not None:
        _diff = rule_registry.audit(KIT, _reg)
        for _key, _label in (("unregistered", "未登记插件"),
                             ("missing", "登记了但磁盘缺"),
                             ("hash_mismatch", "插件指纹不一致"),
                             ("selftest_unregistered", "自检臂未登记"),
                             ("selftest_missing", "自检臂缺失"),
                             ("selftest_hash_mismatch", "自检臂指纹不一致"),
                             ("orphan_rule", "无插件指向的规则")):
            if _diff.get(_key):
                problems.append("规则注册表%s：%s"
                                % (_label, ", ".join(_diff[_key][:8])))
    if set(LOCALES) != set(policy.locales):
        problems.append("内核 LOCALES 与策略库 locales 不一致")
    problems.extend(_template_contract_check())
    dep = deps.status()
    for it in dep["items"]:
        if not it["ok"]:
            problems.append("必装依赖缺失：%s（安装：%s）"
                            % (it["dist"], deps.install_cmd(it["dist"])))
    # 回流质量门禁：core.contract_health 的只读审计（M4 后无对应插件）。--root 显式给到
    # 含 submission/ 的项目根时，才启用依赖 zh 母版的孤儿锚 / 锚过宽检查。
    health = contract_health.audit(args.db or DB_PATH, repo_root=root)
    problems.extend("契约健康：%s" % e for e in health["errors"])
    pathlen = _path_length_audit(root)
    # 三表一致性（v3）：terms/anchors/forms 与 payload 派生值必须逐条相等，
    # 否则「查表」与「判据读 spec」会给出不同答案。
    schema = _schema_check(args.db or DB_PATH)
    problems.extend("schema v3：%s" % e for e in schema["errors"])
    # 架构守卫：core/rules 与 engine.py 不得回流 / tests 不得回流 /
    # 一规则一插件 + COVERAGE（core/arch_health.py）。
    arch = arch_health.audit(KIT)
    problems.extend("架构：%s" % e for e in arch["errors"])
    out = {"ok": not problems, "root": _rel(root),
           "policy_version": policy.policy_version,
           "schema_version": policy.schema_version,
           "plugins": len(plugins), "rules": len(declared),
           "skipped_plugins": len(skipped),
           "contracts": len(policy.contracts), "forms": len(policy.forms),
           "locales": len(policy.locales), "problems": problems,
           "deps": {i["dist"]: i["version"] for i in dep["items"]},
           "contract_health": {"errors": health["errors"],
                               "warnings": health["warnings"],
                               "stats": health["stats"]},
           "schema": schema,
           "path_length": pathlen,
           "arch_health": arch}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif problems:
        print("doctor: FAIL\n  " + "\n  ".join(problems))
    else:
        print("doctor: OK（v%d，%d 插件 / %d 规则 / %d 契约）"
              % (out["policy_version"], out["plugins"], out["rules"],
                 out["contracts"]))
        # 跨机器/多目录场景：明确本次体检的是哪个根，母版相关检查是否启用，
        # 避免「root 缺省=工具包自身」时把 skipped 当成已检查。
        print("根目录：%s（母版契约检查：%s）"
              % (_rel(root),
                 "启用" if health["stats"].get("orphan_check") == "enabled"
                 else "未启用——--root 指向含 submission/ 的项目根才检查"))
        if pathlen and pathlen["over"]:
            print("路径长度：最长 %d 字符，≥250 字符的文件 %d 个"
                  "（Windows 未启用长路径时读写会失败；"
                  "可启用 LongPathsEnabled 或把稿件目录放浅）"
                  % (pathlen["max"], pathlen["over"]))
        if health["warnings"]:
            print("契约健康 warning %d 条（不阻断）："
                  % len(health["warnings"]))
            for w in health["warnings"][:8]:
                print("  " + w)
    return 0 if not problems else 2


# ---------------------------------------------------------------- hygiene / clean / pack / version

