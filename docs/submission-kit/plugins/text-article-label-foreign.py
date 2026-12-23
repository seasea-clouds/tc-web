# -*- coding: utf-8 -*-
"""P148：条文标记语种错配——译语用了别国语言的「第 N 条」词形

REG396（《中医药传统知识保护条例》，2026-12-08）主线程逐语终审实证：bg
全篇 32 条条文标记写成 `Статья 3`、`Статья 14`……（俄语词形），保加利亚语
应为 `Член 3`；同一篇 hu 一度把标记写成全角 `（3） cikk`（中文括号套匈牙利
词）。48 语机检全绿——既有判据只管「标记形状 / 条号连续性 / 条号行数同构」，
**不核对标记词属于哪个语种**，于是「俄语词形整套搬进保加利亚语」不会报红。

口径：
  * 射程：regulation body，zh 与日韩不判（「第N条」为汉字形，另有判据）；
  * 取块首行「标记词 + 数字」的标记词（2–12 个非空白非数字字符），casefold；
  * 与内置词表比对：标记词已登记、且当前语向不在其允许集合内 → error；
  * 词表未登记的标记词不判（避免把未收录语种的新词形误判为错配）。
词表只登记「语种专属度足够高」的标记词：`Artikel` 类为 de/nl/da/no/sv/af/
id/ms 共用，`Article` 为 en/fr 共用，均按共用集合放行；`Статья` 只属 ru，
`Стаття` 只属 uk，`Артыкул` 只属 be——这正是本条要拦的形态。

v3（2026-12-12 全量扫描回流）：射程由「条标记」扩到「章标记」。37 个非英语
译稿里 238 处块首仍是英文 `Chapter I`（cs/pl/sv/el 各 13、de/es/fa/he/ka 等
各 8），既有判据只看条标记，章标记无人认领。判据同构：块首「章词 + 罗马或
阿拉伯号码」，章词已登记且当前语向不在其允许集合 → error。
章词表按语族共用关系登记（`kapitel` de/sv/da、`глава` bg/ru/uk/be/sr、
`bab` id/ms、`kapitola` cs/sk …），未登记词形一律不判。
"""
import re

RULE = "P148"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-08 REG396 逐语终审回流：bg 全篇 32 条标记写成俄语 `Статья`"
          "（应为 `Член`），hu 曾把标记写成全角 `（3） cikk`；机检 0 error，"
          "因为既有条标记判据只比形状、条号连续性与行数同构，不判标记词的"
          "语种归属。本条以「标记词→允许语向集合」词表做错配拦截，"
          "未登记词形一律不判，避免误伤。"
          "v2（同篇回流）：加泰罗尼亚语条标记本就是 `Article`，v1 词表只把"
          "article 登记给 en/fr，ca 全篇 32 条被判「用了英语词形」；v2 把 ca"
          " 并入共用集合。"
          "v3（2026-12-12 全量扫描回流）：射程扩到章标记。37 个非英语译稿里"
          "238 处块首是英文 `Chapter I`，条标记判据管不到章标记。同构判定："
          "章词已登记且本语向不在允许集合即报。章词表按语族共用关系登记，"
          "未登记词形不判，避免误伤未收录语种。",
}

_SKIP = {"zh", "ja", "ko"}

# 标记词 -> 允许的语向集合（共用词形按共用集合登记）
_LABEL = {
    u"статья": {"ru"},
    u"стаття": {"uk"},
    u"артыкул": {"be"},
    u"член": {"bg"},
    u"члан": {"sr"},
    u"člen": {"sl"},
    u"článek": {"cs"},
    u"článok": {"sk"},
    u"artykuł": {"pl"},
    u"cikk": {"hu"},
    u"άρθρο": {"el"},
    u"article": {"en", "fr", "ca"},
    u"artikel": {"de", "nl", "da", "no", "sv", "af", "id", "ms"},
    u"artículo": {"es"},
    u"articolo": {"it"},
    u"artigo": {"pt"},
    u"articolul": {"ro"},
    u"articol": {"ro"},
    u"madde": {"tr"},
    u"maddə": {"az"},
    u"neni": {"sq"},
    u"მუხლი": {"ka"},
    u"հոդված": {"hy"},
    u"סעיף": {"he"},
    u"المادة": {"ar"},
    u"ماده": {"fa"},
    u"دفعہ": {"ur"},
    u"अनुच्छेद": {"hi"},
    u"धारा": {"ne"},
    u"ধারা": {"bn"},
    u"பிரிவு": {"ta"},
    u"มาตรา": {"th"},
    u"điều": {"vi"},
    u"kifungu": {"sw"},
    u"වගන්තිය": {"si"},
}

_HEAD = re.compile(u"^([^\\s\\d]{2,12})[\\s\u3000]+(\\d{1,4})(?:\\.|\\s|\u3000)")

# 章标记词 -> 允许语向集合（v3）。按语族共用关系登记，未登记词形不判。
_CH_LABEL = {
    u"chapter": {"en"},
    u"chapitre": {"fr"},
    u"capítol": {"ca"},
    u"capítulo": {"es", "pt"},
    u"capitolo": {"it"},
    u"capitolul": {"ro"},
    u"kapitel": {"de", "sv", "da"},
    u"kapittel": {"no"},
    u"hoofdstuk": {"nl"},
    u"hoofstuk": {"af"},
    u"kapitola": {"cs", "sk"},
    u"rozdział": {"pl"},
    u"poglavlje": {"sl", "hr"},
    u"глава": {"bg", "ru", "uk", "be", "sr"},
    u"κεφάλαιο": {"el"},
    u"bölüm": {"tr"},
    u"fəsil": {"az"},
    u"fejezet": {"hu"},
    u"kapitull": {"sq"},
    u"თავი": {"ka"},
    u"գլուխ": {"hy"},
    u"פרק": {"he"},
    u"الفصل": {"ar"},
    u"فصل": {"fa"},
    u"باب": {"ur"},
    u"अध्याय": {"hi"},
    u"परिच्छेद": {"ne"},
    u"অধ্যায়": {"bn"},
    u"அத்தியாயம்": {"ta"},
    u"บท": {"th"},
    u"chương": {"vi"},
    u"bab": {"id", "ms"},
    u"sura": {"sw"},
    u"luku": {"fi"},
    u"පරිච්ඡේදය": {"si"},
}

# 章标记：块首「章词 + 罗马数字或阿拉伯号码」
_HEAD_CH = re.compile(u"^([^\\s\\d]{2,14})[\\s\u3000]+"
                      u"([IVXLCDM]{1,7}|\\d{1,4})(?=[.\\s\u3000]|$)")


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def run(view, emit):
    for art in view.articles:
        for lang in art.langs:
            if lang in _SKIP:
                continue
            for i, blk in enumerate(_blocks(art.body(lang)), 1):
                head = blk.split("\n")[0]
                m = _HEAD.match(head)
                if m:
                    word = m.group(1).casefold()
                    owners = _LABEL.get(word)
                    if owners and lang not in owners:
                        emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                             "第 %d 块条标记「%s %s」是 %s 的词形，本语向不应使用，"
                             "请换成本语条标记词并全篇统一"
                             % (i, m.group(1), m.group(2), "/".join(sorted(owners))))
                # v3：章标记同构判定
                m2 = _HEAD_CH.match(head)
                if not m2:
                    continue
                w2 = m2.group(1).casefold()
                own2 = _CH_LABEL.get(w2)
                if not own2 or lang in own2:
                    continue
                emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                     "第 %d 块章标记「%s %s」是 %s 的词形，本语向不应使用，"
                     "请换成本语章标记词并全篇统一"
                     % (i, m2.group(1), m2.group(2), "/".join(sorted(own2))))
