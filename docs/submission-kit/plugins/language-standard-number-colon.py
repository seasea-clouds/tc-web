# -*- coding: utf-8 -*-
"""P170：编号/标准号里的全角冒号（U+FF1A）

REG428 实证：zh 母版 7 处、ja 7 处把「CNCA-C09-01:2023」写成「CNCA-C09-01：2023」，
单篇 check 全绿；47 语照抄母版后，编号锚在 ja/zh 的 4 个号段集体失配，只有自写
核对脚本才暴露。中文正文的「要求如下：」前是汉字、属正常全角冒号，不能一概判。

判据：全角冒号「：」若紧邻其前是拉丁字母/数字/斜杠/连字符组成的编号串，
且其后紧跟数字或拉丁字母 → error（标准号、文号、证书号一律半角「:」）。
代码块、行内代码、URL 先遮罩；汉字、引号、空白后的全角冒号不判。
"""
import re

RULE = "P170"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

_LANGS = ["zh", "en", "de", "fr", "es", "it", "pt", "nl", "ru", "uk", "be", "bg", "sr",
          "pl", "cs", "sk", "sl", "hr", "hu", "ro", "el", "da", "sv", "no", "fi", "ca",
          "af", "sw", "bn", "ne", "hi", "si", "ta", "ja", "ko", "ar", "he", "fa", "ur",
          "tr", "az", "ka", "hy", "th", "vi", "id", "ms", "sq"]

COVERAGE = {"langs": ["zh", "en", "de", "fr", "es", "it", "pt", "nl", "ru", "uk", "be", "bg", "sr", "pl", "cs", "sk", "sl", "hr", "hu", "ro", "el", "da", "sv", "no", "fi", "ca", "af", "sw", "bn", "ne", "hi", "si", "ta", "ja", "ko", "ar", "he", "fa", "ur", "tr", "az", "ka", "hy", "th", "vi", "id", "ms", "sq"], "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-13 REG428 回流：标准号/文号的全角冒号此前无判据。母版把"
          "CNCA-C09-01:2023 写成全角「：」，47 语照抄，数字锚静默失配，全绿漏网。"
          "本条只判「编号串+全角冒号+数字/拉丁」这一确定性组合，汉字后的正常"
          "全角冒号（要求如下：）不判，链接与代码遮罩，避免误伤。"
          "F-11 回流（2026-12-15）：zh 标题行（Markdown # 开头）内的「标题分隔」"
          "全角冒号同样命中（前接拉丁词、后接数字），但标题里改半角冒号依然别扭，"
          "正解是空格连接（如「一个 worked example 30 万枚标签怎么消化」）。"
          "报文按命中点所在块区分：标题行给「改用空格连接」改法，正文给「改半角」。",
}

_COLON = "\uff1a"
_NUMTAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9./\-]*$")


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"https?://\S+", lambda m: " " * len(m.group(0)), text)
    return text


def _ctx(blk, i):
    a, b = max(0, i - 26), min(len(blk), i + 26)
    return blk[a:b].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            hits = []
            for bi, blk in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in blk:
                    continue
                text = _mask(blk)
                is_head = blk.lstrip().startswith("#")
                for m in re.finditer(_COLON, text):
                    i = m.start()
                    before = text[:i].rstrip()
                    after = text[i + 1:]
                    if not after[:1] or not (after[0].isascii() and after[0].isalnum()):
                        continue
                    if not _NUMTAIL.search(before):
                        continue
                    frag = _NUMTAIL.search(before).group(0)
                    if not re.search(r"[0-9]", frag) and not re.search(r"[A-Za-z]{2,}", frag):
                        continue
                    hits.append((bi, "%s：%s" % (frag, after.lstrip()[:12]), _ctx(text, i), is_head))
            if not hits:
                continue
            parts = ["第%d块 %s" % (b, x) for b, x, _, _ in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            if any(h[3] for h in hits):
                tip = ("应改半角「:」；若为标题行内的分隔（非编号），请改用空格连接，"
                       "如「## 一个 worked example 30 万枚标签怎么消化」")
            else:
                tip = "应改半角「:」"
            emit(RULE, "error", "%s/%s" % (lg, art.slug),
                 "%s 正文编号/标准号用了全角冒号「：」%d 处（%s）—— %s%s"
                 % (lg, len(hits), tip, "；".join(parts), more))
