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
from plugins._style import (check_style, scan_divider, scan_img_dup,
                            scan_list_blank, scan_list_inline)  # noqa: E402

from cli.common import (DB_PATH, KIT, _die, _hygiene,
                        _plugins, _policy, _rel,
                        _report_skipped,
                        _strip_entry_tmp,
                        _longpath_hint)  # noqa: F401

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 check 块）。"""
    c = sub.add_parser("check", help="【流水线】逐篇内容自检（默认只查指定条目 48 语）；"
                                     "全库须显式 --all 并确认")
    c.add_argument("path", nargs="?")
    common(c)
    c.add_argument("--quiet", action="store_true")
    c.add_argument("--all", dest="scan_all", action="store_true",
                   help="扫描投稿目录下全部条目（很耗时，耗时与条目数成正比）；"
                        "需配合 --yes 或在交互终端确认。默认不加＝只查 <path> 指定的单篇")
    c.add_argument("--yes", action="store_true",
                   help="确认执行 --all 全库扫描（非交互脚本用；等价于交互确认）")
    c.add_argument("--body", action="store_true")
    c.add_argument("--no-parity", action="store_true")
    c.add_argument("--master", metavar="LANG")
    c.add_argument("--until", metavar="MARK")
    c.add_argument("--jobs", type=int, default=1)
    c.add_argument("--intro-only", dest="intro_only", action="store_true",
                   help="只跑解读段判据 R21/R22（秒级闸门，口径与正式判定"
                        "一致）；供出稿阶段逐语实测，避免自建脚本口径漂移")
    c.add_argument("--keep-extras", dest="keep_extras", action="store_true",
                   help="保留条目根级白名单（work/、preview_zh.html）外的文件"
                        "（审计用）；默认发现即删，删除清单走 stderr")


# ---------------------------------------------------------------- check

def _body_mode(path, args, ctx):
    """单篇草稿只跑 ST 写作纪律（与 v2.13 行为逐字一致）。"""
    import re
    try:
        with open(path, "rb") as fh:
            body_src = fh.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        return None, "草稿含非法 UTF-8 字节（偏移 %d），拒绝以替换字符继续检查" % exc.start
    except OSError as exc:
        return None, "草稿不可读取: %s" % exc
    if args.until and args.until in body_src:
        body_src = body_src.split(args.until, 1)[0]
    # 2026-11-14：允许直接传完整 mdx（带 frontmatter）。此前不剥离，frontmatter
    # 收尾的 `---` 会被 B03 判成「正文分隔线」，于是 `check <任一正常稿件>.mdx
    # --body` 恒红 1 error——把最自然的用法判死。
    if body_src.startswith("---"):
        m = re.match(r"\A---\r?\n.*?\r?\n---[ \t]*\r?\n+", body_src, re.S)
        if m:
            body_src = body_src[m.end():]
    findings = []

    def add(rule, sev, sl, detail):
        findings.append(Finding(rule, sev, sl, detail))

    tag = os.path.basename(path)
    check_style(tag, body_src, add, ctx=ctx)
    # B03/B07/B08/P01 与插件共用行级扫描器（2026-12-06 第二批去内联）：
    # 消息与判定顺序逐字等价于拆分前的内联版本；B03 草稿速检报首个即断
    #（first_only=True，与拆分前内联行为一致，插件路径仍逐行全报）。
    scan_divider(add, "", body_src, first_only=True)
    scan_list_blank(add, "", body_src)
    scan_list_inline(add, "", body_src)
    scan_img_dup(add, "", re.findall(r"!\[[^\]]*\]\(([^)\s]+\.webp)", body_src))
    # M4：check_text_health 已随 core/rules 删除。P 族判据现在分散在
    # text-/numbers-/language- 六个插件里，草稿模式没有 PackageView，
    # 重建等于把判据复制回 CLI。草稿只做文风与结构速检，完整检查用
    # `submit.py check <条目>`。
    return findings, None


def cmd_check(args):
    try:
        plugins, skipped = _plugins(tolerant=True)
        _report_skipped(skipped)
        declared, missing = loader.coverage(plugins)
        if missing:
            raise db.PolicyError("规则注册表有未声明规则：%s" % sorted(missing))
        policy = _policy(args)
    except (loader.PluginError, db.PolicyError, OSError) as exc:
        if args.json:
            print(json.dumps({
                "package": os.path.basename((args.path or "").rstrip("/\\")),
                "result": "ERROR", "errors": 1, "warnings": 0,
                "configErrors": 1, "checkerVersion": "?",
                "findings": [{"rule": "C01", "severity": "error",
                              "article": "-",
                              "detail": "检查器初始化失败：%s" % exc}],
                "packed": None,
            }, ensure_ascii=False, indent=2))
            return 2
        return _die("C01 检查器初始化失败：%s" % exc)
    if args.master and args.master.lower() not in policy.locales:
        return _die("--master 必须是策略库注册的语言码之一（当前 %r）"
                    % args.master)
    if args.jobs < 1:
        return _die("--jobs 必须 ≥1")
    if args.jobs > 1 and not args.scan_all:
        # 2026-11-14：单包路径按语向顺序跑，没有进程池。此前 --jobs=4 被
        # 静默忽略，用户以为加速了实际上仍是串行；给一行明确提示。
        sys.stderr.write("[提示] --jobs 仅在 --all 全库扫描下生效；"
                         "单包检查本轮按串行处理（48 语合计约 13 秒/包）\n")

    ctx = Context(
        master_lang=args.master.lower() if args.master else None,
        no_parity=args.no_parity, glossary_disabled=args.body,
        kit_dir=KIT, db_path=args.db or DB_PATH, policy=policy,
        rules_filter=loader.enabled_rules(plugins))
    if getattr(args, "intro_only", False):
        # v2.48 --intro-only（REG331/358 回流）：解读段闸门只跑 R21/R22，
        # 秒级返回，供出稿闸门直接调用、不必自建口径不同的脚本
        #（自建 check_intro.py 读 raw 只剔空白，与 R21 的 markdown 剔除
        # 口径差 0–8 字符，恰好卡在 300/1000 边界上给假绿——REG358 ja/nl/ro
        # 三语本地闸门全绿、submit.py check 才报 3 条 R21）。
        intro_set = {r for r in (ctx.rules_filter or ()) if r in ("R21", "R22")}
        if not intro_set:
            return _die("--intro-only 需要 R21/R22 判据在当前插件集可用")
        ctx = ctx.clone(rules_filter=intro_set)
        sys.stderr.write("[intro-only] 只跑解读段判据 R21/R22（秒级闸门；"
                         "口径与 R21 正式判定完全一致）\n")
    path = args.path
    if not path:
        return _die("check 需要 <path>（单篇条目路径；全库扫描另加 --all）")
    display_path = path      # JSON 的 package 名与标题始终用用户给的条目名

    # 防误触（2026-11-17）：check 默认只查 <path> 指定的单篇（中文+译文）。
    # 若 <path> 看着像投稿目录根（同时含 insights/ 与 regulations/）却没带 --all，
    # 说明编写者多半忘了开关——明确提示，而不是把根目录当成一个包去跑、刷 F10。
    path_abs = os.path.abspath(path)
    looks_like_root = (os.path.isdir(os.path.join(path_abs, "insights"))
                       and os.path.isdir(os.path.join(path_abs, "regulations")))
    if looks_like_root and not args.scan_all:
        return _die(
            "[提示] %s 是投稿目录根（含 insights/ 与 regulations/），"
            "但 check 默认只检查指定的单篇。\n"
            "  · 全库扫描（很耗时，耗时与条目数成正比）："
            "check %s --all --yes\n"
            "  · 只查某篇：check <该条目路径>，如 check %s/insights/<条目名>/"
            % (_rel(path), _rel(path), _rel(path)))

    # 全库扫描要有显式确认：--yes 或交互终端输入 y。防止误触一次跑满全库。
    if args.scan_all and not os.path.isdir(path):
        return _die("--all 需要目录输入（博客/法规线根目录）: %s" % path)
    if args.scan_all and not args.yes:
        if sys.stdin.isatty():
            try:
                ans = input("[确认] 将全库扫描（耗时与条目数成正比）。确认请输入 yes：")
            except EOFError:
                ans = ""
            if ans.strip().lower() not in ("yes", "y"):
                return _die("已取消全库扫描（未输入 yes）")
        else:
            return _die(
                "全库扫描需显式确认：请加 --yes（非交互环境），"
                "或在交互终端输入 yes。"
                "示例：check %s --all --yes" % _rel(path))

    # 条目白名单清场（2026-11-07 定稿）：条目根只留 work/ 与 preview_zh.html，
    # 其余发现即归档（移到 <temp>/待删除/entry-extras-*，2026-11-09 用户指令
    # 「删除即移动」；清单走 stderr，不污染 --json）。工具包自身路径
    # （template/ 等）不在清场范围；--keep-extras 可整体停用（审计用）。
    purged = {}
    if not getattr(args, "keep_extras", False):
        try:
            inside_kit = os.path.commonpath(
                [os.path.abspath(path), os.path.abspath(KIT)]) \
                == os.path.abspath(KIT)
        except ValueError:
            inside_kit = False
        if not inside_kit:
            purged = purge_entry_extras(path)
            n = sum(len(v) for v in purged.values())
            if n:
                import sys as _sys
                for er, names in sorted(purged.items()):
                    _sys.stderr.write("[清场] %s: %s\n"
                                      % (_rel(er), ", ".join(names)))
                _sys.stderr.write("[清场] 共移出 %d 项 -> <temp>/待删除/"
                                  "entry-extras-*（白名单：work/、"
                                  "preview_zh.html；temp=%s）\n"
                                  % (n, _tmp_root.resolve_tmp()))

    # --all：内核批量逐包跑 check，读数与单跑一致（确认已在上方完成）
    if args.scan_all:
        sys.stderr.write("[全库] 扫描 %s（已确认）\n" % _rel(path))
        try:
            rc = _run_batch(path, args, ctx)
        except (loader.PluginError, db.PolicyError) as exc:
            return _die("C01 %s" % exc)
        hint = _longpath_hint(path)
        if hint:
            sys.stderr.write("[路径] %s\n" % hint)
        return rc

    # v30：条目根 → work/（S01 判据不变，只在 CLI 层做显式归一化）。
    # --all 已在上面返回，投稿目录不会被误改写。
    resolved, note = resolve_check_root(path)
    if note:
        import sys as _sys
        if resolved == path:
            _sys.stderr.write("[路径] %s：%s\n" % (_rel(path), note))
        else:
            _sys.stderr.write("[路径] %s → %s：%s\n"
                              % (_rel(path), _rel(resolved), note))
        path = resolved

    # --body / 单包
    diagnostics = []
    if args.body:
        findings, err = _body_mode(path, args, ctx)
        if err:
            return _die(err)
        json_key = "file"
        title = "写作纪律自检（ST 系列）  %s" % path
    else:
        try:
            # 单包与 --all 走同一条新管线（core.checker）：M3 起判据实现全在
            # plugins/，旧 engine.check + _review 只认得引擎内规则，新插件在这条
            # 路径上会被整体跳过（2026-11-11 实测：单包 check 静默少跑 160 个插件）。
            findings = _checker.check(path, ctx=ctx)
            _p2, rt_skipped = _checker.plugins_for(ctx)
            # check() 内部与这里各发现一次插件（同一缓存键，命中缓存不重扫）：
            # 被跳过的清单按文件去重，免得同一个坏插件报两遍。
            _seen = {s.get("file") for s in skipped}
            rt_skipped = [s for s in rt_skipped
                          if s.get("file") not in _seen]
            _report_skipped([], rt_skipped)
            skipped = list(skipped) + list(rt_skipped)
        except (loader.PluginError, db.PolicyError) as exc:
            return _die("C01 %s" % exc)
        json_key = "package"
        title = "投稿包自检  %s" % os.path.basename(display_path.rstrip("/"))
    _hygiene(plugins, policy, ctx, path, args.json)

    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]
    infos = [f for f in findings if f.severity == "info"]
    config_errors = [f for f in findings if f.rule.startswith("C0")]
    if args.json:
        out = {
            json_key: path if args.body else os.path.basename(
                display_path.rstrip("/\\")),
            "result": "ERROR" if config_errors else
                      ("PASS" if not errors else "FAIL"),
            "errors": len(errors), "warnings": len(warnings),
            "infos": len(infos),
            "configErrors": len(config_errors),
            "checkerVersion": str(policy.policy_version),
            "skippedPlugins": skipped,
            "findings": [f.as_dict() for f in findings],
            # 2026-11-14：清场是可审计动作（条目根只许 work/ 与
            # preview_zh.html，其余移到 <tmp>/待删除/）。此前只写 stderr，
            # --json 消费方完全看不到「这次搬走了什么」。点开头的
            # （.git / .DS_Store 等）不参与清场。
            "purged": {_rel(k): v for k, v in (purged or {}).items()},
            "packed": None,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2 if config_errors else (0 if not errors else 1)
    if not args.quiet:
        print("=" * 60)
        print(title)
        print("=" * 60)
        for f in findings:
            sev = ("ERROR" if f.severity == "error"
                   else "INFO" if f.severity == "info" else "WARN ")
            print("  [%s] %-3s %-26s %s" %
                  (sev, f.rule, f.slug, f.detail))
        print("-" * 60)
    if config_errors:
        print("结果：ERROR（%d 条配置故障；检查不完整，不得作为通过依据）"
              % len(config_errors))
        return 2
    if errors:
        print("结果：FAIL（%d error, %d warning, %d info）→ 请按 submit.py rules 说明修正后重新提交"
              % (len(errors), len(warnings), len(infos)))
        return 1
    print("结果：PASS（0 error, %d warning, %d info）→ 本次已执行规则未发现 error；"
          "语义终审另需人工（info 只列报告清单，不阻断交付）"
          % (len(warnings), len(infos)))
    return 0


# ---------------------------------------------------------------- glossary

