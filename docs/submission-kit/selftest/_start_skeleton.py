# -*- coding: utf-8 -*-
"""自检：start 骨架完整性自检（B4-5 回流，submit.skeleton_problems）。

钉死五类问题检测与端到端生成：
  ① 端到端：cmd_start 真实生成 insight/regulation 骨架 → rc=0 且
     skeleton_problems 为空；
  ② 缺中文母版 content/zh/<slug>.mdx → 报；
  ③ mdx 文件名残留样例旧名 → 报；
  ④ submission.json 缺失 / slug 不一致 / 非法 JSON → 报；
  ⑤ images 子目录名不一致、样例 slug 文本残留 → 报。
"""
import argparse
import contextlib
import io
import json
import os
import shutil
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
if KIT not in sys.path:
    sys.path.insert(0, KIT)

import submit                                                 # noqa: E402

fails = []
total = [0]


def chk(name, ok, detail=""):
    total[0] += 1
    print("%-4s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def _ns(**kw):
    d = dict(kind="insight", slug="probe-entry", entry_name=None, root=None,
             title="探针标题", excerpt="探针摘要", title_en=None,
             excerpt_en=None, langs="zh", date=None, published_at=None,
             effective_at=None, force=False, json=False, tmp=None)
    d.update(kw)
    return types.SimpleNamespace(**d)


def _mk_entry(root, kind_line, entry, slug, with_json=True, bad_json=False,
              meta_slug=None):
    """手工搭一个最小骨架。"""
    work = os.path.join(root, kind_line, entry, "work",
                        "insight" if kind_line == "insights" else "regulation",
                        slug)
    os.makedirs(os.path.join(work, "content", "zh"), exist_ok=True)
    io.open(os.path.join(work, "content", "zh", slug + ".mdx"), "w",
            encoding="utf-8", newline="\n").write(
        "---\ntitle: t\nslug: %s\n---\n\n正文\n" % (meta_slug or slug))
    if with_json:
        os.makedirs(work, exist_ok=True)
        payload = "{ broken" if bad_json else json.dumps(
            {"slug": meta_slug or slug}, ensure_ascii=False)
        io.open(os.path.join(work, "submission.json"), "w",
                encoding="utf-8", newline="\n").write(payload + "\n")
    return work


def main():
    ap = argparse.ArgumentParser(description="start 骨架自检自检臂")
    ap.add_argument("--tmp", required=True)
    args = ap.parse_args()
    tmp = os.path.abspath(args.tmp)
    root = os.path.join(tmp, "start-skel")
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)

    # ① 端到端：真实 cmd_start 各线一次 → rc=0、problems=[]
    for kind, line, tpl_slug in (("insight", "insights",
                                  "sample-china-entry-checklist"),
                                 ("regulation", "regulations",
                                  "sample-import-food-producer-registration")):
        r2 = os.path.join(root, "e2e", line)
        os.makedirs(r2, exist_ok=True)
        slug = "e2e-%s-entry" % kind
        rc = submit.cmd_start(_ns(kind=kind, slug=slug, root=r2,
                                  entry_name=None, tmp=tmp))
        work = os.path.join(r2, line, slug, "work", kind, slug)
        probs = submit.skeleton_problems(work, slug, tpl_slug, kind)
        chk("e2e-%s rc=0" % kind, rc == 0, "rc=%s" % rc)
        chk("e2e-%s problems=[]" % kind, probs == [], "; ".join(probs))
        # M08 回流断言：insight 线 images 预填 ["cover.webp"]（缺文件由
        # M08 双向比对显性点名），法规线无配图仍固定 []（R12）。
        meta_img = json.loads(io.open(
            os.path.join(work, "submission.json"),
            encoding="utf-8").read()).get("images")
        want_img = ["cover.webp"] if kind == "insight" else []
        chk("e2e-%s images 预填" % kind, meta_img == want_img,
            "got=%r want=%r" % (meta_img, want_img))

    # ② 缺中文母版
    w2 = _mk_entry(root, "insights", "p2", "probe-entry")
    os.remove(os.path.join(w2, "content", "zh", "probe-entry.mdx"))
    p2 = submit.skeleton_problems(w2, "probe-entry",
                                  "sample-china-entry-checklist", "insight")
    chk("缺 zh 母版被抓", any("缺中文母版" in m for m in p2), str(p2))

    # ③ mdx 文件名残留样例旧名
    w3 = _mk_entry(root, "insights", "p3", "probe-entry")
    os.replace(os.path.join(w3, "content", "zh", "probe-entry.mdx"),
               os.path.join(w3, "content", "zh",
                            "sample-china-entry-checklist.mdx"))
    p3 = submit.skeleton_problems(w3, "probe-entry",
                                  "sample-china-entry-checklist", "insight")
    chk("mdx 旧名残留被抓", any("不一致" in m for m in p3), str(p3))

    # ④ submission.json：slug 不一致 / 缺失 / 非法 JSON
    w4 = _mk_entry(root, "insights", "p4", "probe-entry", meta_slug="other")
    p4 = submit.skeleton_problems(w4, "probe-entry", "sample-x", "insight")
    chk("submission slug 不一致被抓", any("不一致" in m for m in p4), str(p4))
    w5 = _mk_entry(root, "insights", "p5", "probe-entry", with_json=False)
    p5 = submit.skeleton_problems(w5, "probe-entry", "sample-x", "insight")
    chk("缺 submission.json 被抓", any("submission.json" in m for m in p5),
        str(p5))
    w6 = _mk_entry(root, "insights", "p6", "probe-entry", bad_json=True)
    p6 = submit.skeleton_problems(w6, "probe-entry", "sample-x", "insight")
    chk("非法 JSON 被抓", any("JSON" in m for m in p6), str(p6))

    # ⑤ images 子目录名不一致 + 样例 slug 文本残留
    w7 = _mk_entry(root, "insights", "p7", "probe-entry")
    os.makedirs(os.path.join(w7, "images", "wrong-name"), exist_ok=True)
    p7 = submit.skeleton_problems(w7, "probe-entry",
                                  "sample-china-entry-checklist", "insight")
    chk("images 子目录名被抓", any("images/" in m for m in p7), str(p7))
    w8 = _mk_entry(root, "insights", "p8", "probe-entry")
    s = io.open(os.path.join(w8, "content", "zh", "probe-entry.mdx"),
                encoding="utf-8").read()
    io.open(os.path.join(w8, "content", "zh", "probe-entry.mdx"), "w",
            encoding="utf-8", newline="\n").write(
        s + "残留图片引用 images/sample-china-entry-checklist/a.webp\n")
    p8 = submit.skeleton_problems(w8, "probe-entry",
                                  "sample-china-entry-checklist", "insight")
    chk("样例 slug 文本残留被抓",
        any("sample-china-entry-checklist" in m for m in p8), str(p8))

    # ⑥ 合格骨架零误报
    w9 = _mk_entry(root, "insights", "p9", "probe-entry")
    p9 = submit.skeleton_problems(w9, "probe-entry",
                                  "sample-china-entry-checklist", "insight")
    chk("合格骨架 problems=[]", p9 == [], "; ".join(p9))

    # ⑦ E-03 ⑩ 回流（2026-12）：--langs 校验前置一次性报全
    #   （缺 zh、缺 en、未知语种同一条报错列齐，不再逐条 die）
    r7 = os.path.join(root, "langs")
    os.makedirs(r7, exist_ok=True)
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc7 = submit.cmd_start(_ns(kind="insight", slug="langs-demo",
                                   root=r7, entry_name=None, tmp=tmp,
                                   langs="fr", title="标题", title_en="T"))
    m7 = err.getvalue()
    chk("langs 组合校验一次报全",
        rc7 != 0 and "必须包含 zh" in m7 and "未保留 en" in m7,
        m7.strip()[:90])
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc7b = submit.cmd_start(_ns(kind="insight", slug="langs-demo2",
                                    root=r7, entry_name=None, tmp=tmp,
                                    langs="zh,xx", title="标题",
                                    title_en="T"))
    chk("未知语种报出",
        rc7b != 0 and "未知语种 xx" in err.getvalue(),
        err.getvalue().strip()[:90])

    # ⑧ E-03 ⑩ 回流：--langs all 自动展开为 LOCALES 全集（zh、en 前置）
    r8 = os.path.join(r7, "all")
    os.makedirs(r8, exist_ok=True)
    rc8 = submit.cmd_start(_ns(kind="insight", slug="langs-all",
                               root=r8, entry_name=None, tmp=tmp,
                               langs="all", title="标题", title_en="T",
                               excerpt="摘要", excerpt_en="E"))
    content = os.path.join(r8, "insights", "langs-all", "work", "insight",
                           "langs-all", "content")
    n = len([d for d in os.listdir(content)
             if os.path.isdir(os.path.join(content, d))])
    chk("langs all 展开 48 语（zh/en 前置）",
        rc8 == 0 and n == 48, "rc=%s dirs=%d" % (rc8, n))

    print("%s：%d/%d PASS" % (os.path.basename(__file__),
                              total[0] - len(fails), total[0]))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
