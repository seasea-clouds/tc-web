# -*- coding: utf-8 -*-
"""P180：非拉丁脚本译语标题用英文 China 充当中国锚点（须写本语国名）

F-07 蜂产品注册篇 47 语落稿时实测：ru/uk/be/bg/sr/sl 六个西里尔语向、da/no/sv
三语，以及 bn/hi/ne/ta 四个南亚语向，为满足「标题须可辨中国」的口径，直接
把英文 "China" 写进标题（如 `… China …`），而正文与摘要都已用本语国名。
词形、标点、数字锚、结构全部对齐，R27（只判法规线）、P169（只判正文）、
L06（只比互抄）都不覆盖——标题层的拉丁插入是最空的盲区。

判据：语向属非拉丁脚本（zh/ja/ko 除外），frontmatter.title 命中独立拉丁词
`China / Chinese / China's / PRC` 即报 error，并在消息里给出该语国名词形。
拉丁稿（sq/ca/sw 等）不判；英文稿不判；标题里 `GB`、`HACCP` 等标准号/缩写
不受影响（只匹配中国国名的四个词形，且要求词边界）。
"""
import re

RULE = "P180"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"
ENABLED = True

COVERAGE = {"langs": ["ru", "uk", "be", "bg", "sr", "el", "hy", "ka", "ar", "fa",
                      "ur", "he", "hi", "ne", "bn", "ta", "si", "th"],
            "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "F-07 蜂产品在华注册篇人工终审回流（2026-12-13）：47 语落稿后逐语直读"
          "标题，发现多语为满足「标题可辨中国」而把英文 China 直接写进非拉丁脚本"
          "标题（ru/uk/be/bg/sr/sl、bn/hi/ne/ta 等），正文与摘要却都用本语国名，"
          "同一篇里出现两套国名写法，读者一眼看出机器拼接痕迹；而 R27 只判法规线、"
          "P169 只判正文、L06 只判互抄，标题层无人管。本条把「标题国名不得用英文形」"
          "固化为机检：非拉丁脚本语向标题出现独立 China/Chinese/China's/PRC 即报红，"
          "并给出该语国名词形；拉丁稿、英文稿、日韩中三语不判，避免误伤。",
}

# news：本语国名词形（仅用于报红消息提示，不参与判定）
_CN = {
    "ru": "Китай", "uk": "Китай", "be": "Кітай", "bg": "Китай", "sr": "Кина",
    "el": "Κίνα", "hy": "Չինաստան", "ka": "ჩინეთი", "ar": "الصين", "fa": "چین",
    "ur": "چین", "he": "סין", "hi": "चीन", "ne": "चीन", "bn": "চীন",
    "ta": "சீனா", "si": "චීනය", "th": "จีน",
}

_ASCII_CN = re.compile(r"(?<![A-Za-z])(?:china|chinese|china['\u2019]s|prc)(?![A-Za-z])",
                       re.IGNORECASE)


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            if lg not in _CN:
                continue
            title = str((art.fm(lg) or {}).get("title") or "")
            m = _ASCII_CN.search(title)
            if not m:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "标题用英文「%s」充当中国锚点（非拉丁脚本标题须写本语国名 "
                 "「%s」）—— 标题：%s" % (m.group(0), _CN[lg], title[:60]))






