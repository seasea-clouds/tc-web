# -*- coding: utf-8 -*-
"""P158：title 的标点形态必须与母版同构（逗号数相等、禁分隔符）

标题在列表页是一行到底的销售位：母版用「主标题，副标题」一个逗号把两件事
并置，译语若把副标题再拆一次（`…, … ve …, …`）或多加一个逗号，读者看到的
是三项并列，题目的主张就被改写了；`;` `/` `|` `:` 出现在 title 里同理会把
标题切成标签串。长度类判据（F03）只看 ≤85，看不见标点数变化。

D-23（《皮张 I 到 IV 级输华，哪级要准入哪级只要注册》，2026-12-11）实测：
nl 标题一度写成两个逗号的三段并列、tr/vi 标题被外部改写后也出现双逗号，
F03 全绿而题面语义已被改写。

## 判据口径
只在同篇存在母版（zh）且母版 title 合规时生效：
  * 取母版 title 的 ASCII 逗号数 N（通常为 1）；
  * 任一译语 title 的 ASCII 逗号数 ≠ N → warning；
  * 任一译语 title 含 `;` `|` `/` `：` `:`（半角/全角分隔符）→ warning。
标题长度、是否含数字由 F03 负责，本条不重复判。
"""
import re

RULE = "P158"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "D-23（2026-12-11）回流：母版标题「皮张 I 到 IV 级输华，哪级要准入哪级"
          "只要注册」用一个逗号并置两件事；nl 一度写成两个逗号的三段并列，"
          "tr/vi 被外部改写后也出现双逗号，F03（≤85）全绿。标点数变化会改变"
          "题目主张的并列关系，且这类改写常来自「压长度」的一次性操作，"
          "属跨篇复发的操作风险。本条按「译语 title 逗号数 ≠ 母版逗号数」或"
          "「title 含 ; | / : 分隔符」判 warning，母版缺失时不判，单语包不误伤。"
          "F-06 回流（2026-12-17）：母版 title 零逗号时整条逗号校验跳过——零逗号"
          "意味着母版没有「主标题，副标题」并置结构，中文用无分隔语序并列多个品名，"
          "拉丁语系必须加逗号分隔，属本语排印而非主张改写。全库 410 篇零逗号母版中"
          "27 篇译语加逗号，逐篇回读无一处真缺陷（de 3 逗号列举三品名、en 副标题式"
          "1 逗号均为合法）。真缺陷仍由分隔符分支与 F03 长度覆盖。",
}

_TITLE_SEP = re.compile(r"[;|/：:]")
# 逗号变体归一：全角「，」、日文「、」、阿拉伯「،」都算一次并置
_COMMA_VARIANTS = (",", "，", "、", "،")


def _commas(s):
    return sum(s.count(ch) for ch in _COMMA_VARIANTS)


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        if not master:
            continue
        try:
            mtitle = str((art.fm(master) or {}).get("title") or "")
        except Exception:                                    # noqa: BLE001
            continue
        if not mtitle:
            continue
        want = _commas(mtitle)
        for lg in art.langs:
            if lg == master:
                continue
            title = str((art.fm(lg) or {}).get("title") or "")
            if not title:
                continue
            got = _commas(title)
            # 只判「多切了一刀」：sv/ja 等语用 och/と 并列、不用逗号属本语习惯，
            # 少一个逗号不是缺陷；多一个逗号才会把副标题再切成两项。
            #
            # F-06 回流（2026-12-17）：母版 title 逗号数为 0 时不校验逗号数。
            # 母版零逗号说明标题没有「主标题，副标题」并置结构——中文靠语序并列
            # 三个品名（「西班牙蜂花粉蜂胶输华先查准入名单三项条目」），拉丁语系
            # 必须用逗号分隔（de「Honig, Pollen, Propolis aus Spanien nach China,
            # Liste je Warengruppe prüfen」3 个逗号、af/az/bg/bn/ca/cs/da… 同形）。
            # 全库实测：zh title 零逗号篇目 410 篇，其中 27 篇译语加逗号，逐篇回读
            # 均为本语列举/副标题习惯，无一处把母版主张切成并列标签串（真缺陷仍由
            # 下方分隔符分支 `; | / :` 与 F03 长度、P158 母版非零逗号分支覆盖）。
            if want > 0 and got > want:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "title 的并置逗号数 %d 多于母版 %d——母版用"
                     "「主标题，副标题」一个逗号并置两件事，多一个逗号会把"
                     "副标题再切成两项，题目的并列关系被改写（长度类判据"
                     "看不见这一层）：%r"
                     % (got, want, title[:60]))
            m = _TITLE_SEP.search(title)
            if m:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "title 出现分隔符 %r，标题会被读成标签串而不是一句话，"
                     "请改成母版的「主标题，副标题」句式：%r"
                     % (m.group(0), title[:60]))
