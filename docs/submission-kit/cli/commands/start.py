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
                        _strip_entry_tmp)  # noqa: F401

def add_args(sub, common):
    """argparse 登记（逐字迁自 build_parser 的 start 块）。"""
    st = sub.add_parser("start", help="【流水线】从模板生成新条目骨架（起手）")
    st.add_argument("kind", choices=["insight", "regulation"])
    st.add_argument("--slug", required=True)
    st.add_argument("--entry-name", dest="entry_name",
                    help="条目目录名（默认＝slug）；法规线的 REG<n>- 前缀在这里给")
    st.add_argument("--root", required=True,
                    help="条目根目录（必填）：生成到 <root>/work/<kind>/<slug>")
    st.add_argument("--title", help="中文母版标题（写 content/zh）")
    st.add_argument("--excerpt", help="中文母版摘要（写 content/zh）")
    st.add_argument("--title-en", dest="title_en",
                    help="英文标题；保留 en 时必须与 --title 成对给出（M09）")
    st.add_argument("--excerpt-en", dest="excerpt_en",
                    help="英文摘要；保留 en 时必须与 --excerpt 成对给出（M09）")
    st.add_argument("--langs", default="zh",
                    help="保留的语言目录，逗号分隔（默认 zh；中文是母版语言）")
    st.add_argument("--date", help="insight 投稿日期，默认今天")
    st.add_argument("--published-at", dest="published_at")
    st.add_argument("--effective-at", dest="effective_at")
    common(st)
    st.add_argument("--force", action="store_true")


def _fm_value(path, key):
    """读 mdx frontmatter 的单个标量（用于把 submission 对齐到实际值）。"""
    try:
        head = io.open(path, encoding="utf-8").read().split("---", 2)[1]
    except Exception:
        return ""
    m = re.search("(?m)^" + re.escape(key) + r":\s*(.*)$", head)
    if not m:
        return ""
    raw = m.group(1).strip()
    try:
        return str(json.loads(raw))
    except Exception:
        return raw.strip('"').strip("'")


def skeleton_problems(work, slug, tpl_slug, kind):
    """start 生成骨架后的完整性自检（B4-5 回流，纯函数）。

    返回问题字符串列表；空列表＝骨架合格。检查五类：
      1) 中文母版 content/zh/<slug>.mdx 存在；
      2) 各语言 mdx 文件名与 slug 一致（样例旧名残留即问题）；
      3) submission.json 存在、合法 JSON 且 slug 字段一致；
      4) images/ 下若有子目录，目录名必须与 slug 一致（insight 线配图目录）；
      5) 样例残留：任何 mdx 与 submission.json 文本仍含模板样例 slug
        （tpl_slug，如 sample-china-entry-checklist）——替换漏网即问题。
    """
    problems = []
    cdir = os.path.join(work, "content")
    if not os.path.isdir(cdir):
        return ["缺 content/ 目录：%s" % _rel(cdir)]
    if not os.path.isfile(os.path.join(cdir, "zh", slug + ".mdx")):
        problems.append("缺中文母版 content/zh/%s.mdx" % slug)
    for p in glob.glob(os.path.join(cdir, "*", "*.mdx")):
        base = os.path.basename(p)
        if base != slug + ".mdx":
            problems.append("mdx 文件名与 slug 不一致：%s" % _rel(p))
    sp = os.path.join(work, "submission.json")
    if not os.path.isfile(sp):
        problems.append("缺 submission.json")
    else:
        try:
            meta = json.loads(io.open(sp, encoding="utf-8").read())
            if meta.get("slug") != slug:
                problems.append("submission.json slug=%r 与 %r 不一致"
                                % (meta.get("slug"), slug))
        except ValueError as exc:
            problems.append("submission.json 不是合法 JSON：%s" % exc)
    idir = os.path.join(work, "images")
    if os.path.isdir(idir):
        for d in sorted(os.listdir(idir)):
            if os.path.isdir(os.path.join(idir, d)) and d != slug:
                problems.append("images 子目录名与 slug 不一致：images/%s" % d)
    if tpl_slug and tpl_slug != slug:
        texts = glob.glob(os.path.join(work, "**", "*.mdx"), recursive=True)
        if os.path.isfile(sp):
            texts.append(sp)
        for p in texts:
            raw = io.open(p, encoding="utf-8", errors="replace").read()
            if tpl_slug in raw:
                problems.append("样例 slug %r 残留在 %s" % (tpl_slug, _rel(p)))
                break
    if not problems and kind == "insight":
        pass  # 骨架合格：其余缺项（cover/references）由 check 判据显性点名
    return problems


def cmd_start(args):
    """起手：从 template/<kind>/ 的样例条目生成新骨架。

    生成 <root>/<insights|regulations>/<条目名>/work/<kind>/<slug>/——条目直接落进
    投稿目录的对应线（2026-11-07 定稿：投稿目录是唯一传入的根，所有内容都在
    里面产生）。条目名默认＝slug；法规线的 REG<n>- 前缀用 --entry-name 给出。
    **中文是母版语言**：默认只保留 zh，其余
    语言目录裁掉；需要英文版时显式 --langs=zh,en，并用 --title-en / --excerpt-en
    给出英文题录（submission.json 的 title/excerpt 受 M09 约束，必须与 en
    frontmatter 一致）。slug 同时替换目录名、文件名、frontmatter 与
    submission.json，图片目录一并改名。语言只裁文件，submission.locales 仍
    声明 48 语——补齐译文后 check/pack 才能通过。生成时样例的配图与
    references 占位一并清空（避免样例内容静默混进投稿包），缺项由 check
    以 error 显性点名，待办清单见命令输出。
    """
    kind, slug = args.kind, args.slug
    if not SLUG_RE.match(slug) or len(slug) < 3:
        return _die("slug 必须是小写 kebab-case 且至少 3 字符（当前 %r）" % slug)

    # 语言口径：中文是母版，zh 恒定保留且默认只留 zh；en 是首个译语。
    # v2.x（E-03 ⑩ 回流 2026-12）：校验前置一次性报全——缺 zh、缺 en、
    # 未知语种在同一条报错里列齐（旧行为逐条 die，编写者改一轮撞一条）；
    # 支持 --langs all 自动展开为 LOCALES 全集（zh、en 前置）。
    keep = [x.strip() for x in (args.langs or "zh").split(",") if x.strip()]
    if "all" in keep:
        keep = ["zh", "en"] + [x for x in LOCALES if x not in ("zh", "en")]
    errs = []
    unknown = [x for x in keep if x not in LOCALES]
    if unknown:
        errs.append("未知语种 %s（合法全集 %d 语）"
                    % (",".join(unknown), len(LOCALES)))
    if "zh" not in keep:
        errs.append("--langs 必须包含 zh：中文是母版语言，其余语种一律从 zh 出稿")
    if args.title_en and "en" not in keep:
        errs.append("给了 --title-en 但 --langs 未保留 en")
    if args.excerpt_en and "en" not in keep:
        errs.append("给了 --excerpt-en 但 --langs 未保留 en")
    if errs:
        return _die("；".join(errs))
    for k in ("title", "excerpt"):
        if getattr(args, k) and "en" in keep and not getattr(args, k + "_en"):
            return _die("保留 en 时需一并给出 --%s-en：submission.json 的 %s "
                        "必须与 en frontmatter 一致（M09）" % (k, k))
    tpl = os.path.join(KIT, "template", kind)
    if not os.path.isdir(tpl):
        return _die("工具包缺少 template/%s（解包不完整）" % kind)
    samples = sorted(d for d in os.listdir(tpl)
                     if os.path.isdir(os.path.join(tpl, d)))
    if not samples:
        return _die("template/%s 下没有样例条目" % kind)
    old = samples[0]
    if not args.root:
        return _die("--root 必填：请显式传入投稿目录（其下自动建 insights/ 或 "
                    "regulations/，如 --root=submission）")
    entry_name = (getattr(args, "entry_name", None) or slug).strip()
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", entry_name) \
            or entry_name.startswith("."):
        return _die("--entry-name 只允许字母/数字/点/下划线/连字符（当前 %r）"
                    % entry_name)
    base = os.path.abspath(args.root)
    line = "insights" if kind == "insight" else "regulations"
    entry_root = os.path.join(base, line, entry_name)
    work = os.path.join(entry_root, "work", kind, slug)
    if os.path.exists(work) and not args.force:
        return _die("目标已存在：%s（覆盖请加 --force）" % _rel(work))
    if os.path.exists(work):
        _tmp_root.archive_delete(work, label="start-overwrite")
    os.makedirs(os.path.dirname(work), exist_ok=True)
    shutil.copytree(os.path.join(tpl, old), work)

    # 1) 目录/文件名换 slug
    for p in glob.glob(os.path.join(work, "content", "*", old + ".mdx")):
        os.replace(p, os.path.join(os.path.dirname(p), slug + ".mdx"))
    img_old = os.path.join(work, "images", old)
    if os.path.isdir(img_old):
        os.replace(img_old, os.path.join(work, "images", slug))

    # 2) 文本里换 slug（正文图片路径、frontmatter、submission.json）
    texts = glob.glob(os.path.join(work, "**", "*.mdx"), recursive=True)
    texts.append(os.path.join(work, "submission.json"))
    for p in texts:
        raw = io.open(p, encoding="utf-8", newline="").read()
        if old in raw:
            io.open(p, "w", encoding="utf-8", newline="\n").write(
                raw.replace(old, slug))

    # 3) 裁语言（只删 content 下的语言目录，不动 submission.locales）
    cdir = os.path.join(work, "content")
    dropped = []
    for lg in sorted(os.listdir(cdir)):
        if lg not in keep:
            _tmp_root.archive_delete(os.path.join(cdir, lg),
                                      label="start-prune-lang")
            dropped.append(lg)

    # 4) 元数据：submission.title/excerpt 跟随 en（M09 要求二者一致）；
    #    未保留 en 时 submission 暂用中文母版值，出译稿后换成英文。
    sp = os.path.join(work, "submission.json")
    meta = json.loads(io.open(sp, encoding="utf-8").read())
    meta["slug"] = slug
    # submission 跟随当前唯一可依据的源：保留 en 时跟 en，否则跟 zh 母版。
    src_lang = "en" if "en" in keep else "zh"
    src_path = os.path.join(cdir, src_lang, slug + ".mdx")
    picked = {"title": args.title_en if src_lang == "en" else args.title,
              "excerpt": args.excerpt_en if src_lang == "en" else args.excerpt}
    for k in ("title", "excerpt"):
        meta[k] = picked[k] or _fm_value(src_path, k) or meta.get(k, "")
    today = datetime.date.today().isoformat()
    if kind == "insight":
        meta["date"] = args.date or today
    else:
        meta["publishedAt"] = args.published_at or today
        meta["effectiveAt"] = args.effective_at or today
    io.open(sp, "w", encoding="utf-8", newline="\n").write(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    fm = {"slug": slug}
    if kind == "insight":
        fm["date"] = meta["date"]
    else:
        fm["published_at"] = meta["publishedAt"]
        fm["effective_at"] = meta["effectiveAt"]
    master = {"title": args.title, "excerpt": args.excerpt}
    english = {"title": args.title_en, "excerpt": args.excerpt_en}
    for p in glob.glob(os.path.join(cdir, "*", "*.mdx")):
        lang = os.path.basename(os.path.dirname(p))
        s = io.open(p, encoding="utf-8", newline="").read()
        fields = dict(fm)
        if lang == "zh":
            fields.update({k: v for k, v in master.items() if v})
        elif lang == "en":
            fields.update({k: v for k, v in english.items() if v})
        # 其余语言保留样例文本：未译语向不得用英文/中文占位（L01/L02/L03）。
        for k, v in fields.items():
            s = re.sub(r"(?m)^%s:.*$" % re.escape(k),
                       "%s: %s" % (k, json.dumps(v, ensure_ascii=False)),
                       s, count=1)
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)

    # 5) 清除模板内容残留：样例的配图与 references 是占位物，留在骨架里
    #    会随出稿静默混进投稿包（文件名过 I09、引用自配对，判据不报）。
    #    这里删掉模板图文件、正文图片引用行与 references 列表，让「缺什么」
    #    显性化成 error（I02 缺 cover、S0X 缺 references），由待办清单接管。
    if kind == "insight":
        img_dir = os.path.join(work, "images", slug)
        n_tpl_imgs = 0
        if os.path.isdir(img_dir):
            for fn in sorted(os.listdir(img_dir)):
                _tmp_root.archive_delete(os.path.join(img_dir, fn),
                                          label="start-tpl-img")
                n_tpl_imgs += 1
    for p in glob.glob(os.path.join(cdir, "*", "*.mdx")):
        s = io.open(p, encoding="utf-8", newline="").read()
        s2 = re.sub(r"(?m)^!\[.*$", "", s)                 # 模板图片引用行
        # 模板占位 references：只吞列表本体，止于下一顶格键 / frontmatter 闭合 / 串尾
        s2 = re.sub(r"(?ms)^references:.*?(?=^[A-Za-z_]+:|^---|\Z)",
                    "references: []\n", s2)
        s2 = re.sub(r"\n{3,}", "\n\n", s2).lstrip("\n")
        if s2 != s:
            io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    # M08 回流（FEEDBACK 2026-12-12 · E-02 起手）：insight 线清单预填
    # cover.webp——站方按 images 清单装配图集，空清单每篇都要试错一次才
    # 知道「清单须含 cover.webp」；预填后缺文件由 M08 双向比对显性点名
    # （清单: ['cover.webp'] / 实际: []），与「缺项显性化成 error」口径一致。
    # 法规线无配图（R12），仍固定 []。
    meta["images"] = ["cover.webp"] if kind == "insight" else []
    io.open(sp, "w", encoding="utf-8", newline="\n").write(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    # 6) 骨架完整性自检（B4-5 回流）：生成结束即验证换名/裁语/残留清扫
    #    是否完整，问题直接 rc=1 显性中断，不让坏骨架静默进下一步。
    problems = skeleton_problems(work, slug, old, kind)
    if problems:
        for msg in problems:
            print("骨架自检 FAIL：%s" % msg, file=sys.stderr)
        return 1

    # 下一步提示按线分支：法规线**没有配图**（images 固定 []、正文禁图片），
    # 不能沿用博客线的 cover.webp/正文图提示——实测会误导刚起手的人。
    next_steps = ["先写 content/zh/%s.mdx（中文母版定稿）" % slug]
    if kind == "insight":
        next_steps.append(
            "补配图：cover.webp（1200×630，惯例用本篇第一张主图裁切）"
            "与正文图放进 images/%s/，正文逐一引用，references 补 3–4 条官方来源；"
            "images 清单须含 cover.webp + 全部正文图（M08 与实际文件双向比对，"
            "缺一即 error）" % slug)
        # B09 回流（FEEDBACK 2026-12-12 · E-02）：CTA 模板直接下发，
        # en 首字母大写是硬口径（多篇复发），不再逐篇试错。
        next_steps.append(
            "结尾 CTA 模板：[联系我们](/<lang>/packages/)——en 写 "
            "[Contact us](/en/packages/)（首字母大写）；各语链接文字对照"
            "见 glossary phrase-block cta-text（B09 逐语校验，路径错/文字错"
            "均 error；法规线豁免无 CTA）；CTA 句与链接写进同一个末段 PARA"
            "（段内换行 0），不要把链接单独成段——全库 470 份早期稿是链接独占段，"
            "属存量体例不追溯，新篇按同段口径出稿（F-03 #3）")
    else:
        next_steps.append(
            "法规线无配图：images 固定 []、正文禁 ![](...)；references 补 3–4 条官方来源")
    next_steps.append(
        "摘要预算：中文 excerpt ≤300 字；en excerpt ≤185 字符（中文摘要英译"
        "展开约 2.5–3 倍，摘要先写短，避免 F07 超长后再压、再同步题录）；"
        "185 装不下母版五要素时按「主题短语＋四要素」定稿：保留主题短语，"
        "要素按发布日／项数／实施日／替代版本取舍（REG439 口径）")
    next_steps.append(
        "量词按母版原样：母版「300,000 张标签」的「张」不得换成 roll/卷/袋/箱"
        "等他族量词（F-11 R-roll：凭空给产品规格增加一层事实，机检看不见）；"
        "数字与单位绑定照抄，不按本语习惯改写量词")
    next_steps.extend([
        "python submit.py preview %s 生成审核页" % _rel(entry_root),
        "出译稿后逐语直接写 content/<lang>/（不要建 tmp/ 与 "
        "translations/ 中间层），再把 submission.json 的 "
        "title/excerpt 换成英文（M09 校验与 en frontmatter 一致）",
        "自检：python submit.py check %s --tmp %s"
        % (_rel(base), args.tmp),
        "打包：python submit.py pack --root=%s --tmp %s"
        % (_rel(base), args.tmp)])
    out = {"result": "ok", "kind": kind, "slug": slug, "path": _rel(work),
           "langs": keep, "dropped": len(dropped), "next": next_steps}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("已生成：%s" % _rel(work))
        print("  kind=%s  slug=%s  语言=%s（裁掉 %d 语）"
              % (kind, slug, ",".join(keep), len(dropped)))
        print("下一步：")
        for i, step in enumerate(out["next"], 1):
            print("  %d) %s" % (i, step))
    return 0


