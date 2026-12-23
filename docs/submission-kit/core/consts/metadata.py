# -*- coding: utf-8 -*-
"""core.consts.metadata — 常量与词表分片。

按依赖顺序切出的分片；跨片依赖在此显式导入。
本包是全仓最低层：不得 import 其他 core 模块，也不得 import plugins（A9 守卫）。
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。

import re

# v1.71：同一数词在部分语言有屈折/性别变体。只登记有实证的形状，
# 不整类放行；P19 查词时与原表并集匹配。
NUMBER_WORD_ALTS = {
    # ar：14 的阴性形（أربع عشرة）用于阴性名词（حزمة عمل）；原表只收阳性形
    "ar": {14: ("أربع عشرة", "أربعة عشر")},
    # he：14 的阴性形
    "he": {14: ("ארבע עשרה",)},
}


LOCALES = ["en", "zh", "es", "fr", "de", "ja", "pt", "ru", "ar", "ko",
           "it", "nl", "tr", "vi", "id", "th", "hi", "pl", "sv", "el",
           "cs", "ro", "hu", "fi", "da", "no", "uk", "bg", "hr", "sr",
           "sk", "sl", "ms", "ka", "he", "sw", "bn", "ca", "fa", "ur",
           "ta", "af", "sq", "az", "hy", "be", "ne", "si"]


CATEGORIES = ["Brand Protection", "Compliance Guide", "Cosmetics", "E-commerce",
              "Food & Beverage", "Label Compliance", "Product Certification"]












# v1.66：法规所有「能限定成集合」的字段一律限定死，不接受自由文本。
# category 直接沿用博客那 7 个分类（用户 2026-10-29：「分类是否可以参照文章的分类」），
# 站内只有一套分类体系，48 语言标签也共用（cat_* 已存在，无需新翻）。
REG_CATEGORIES = ("Product Certification", "Compliance Guide", "Label Compliance",
                  "Brand Protection", "Cosmetics", "E-commerce", "Food & Beverage")


# 发文机关用官方英文缩写（全站统一，不翻译）




# R23（v3.1）：已登记的**存量** source_url 漂移，键 =(slug, lang)。
# 全库 15 份法规 submission.json 逐语扫描（tmp/.../scan_r23.py）只有这两处：
#   REG8/id 的 frontmatter PDF 时间戳写短（缺 1412）；
#   REG9/sk 的日期路径写成 2023/06/30（submission 是 2023-06/30）。
# 二者都是真实缺陷，但属已交付稿，改稿会碰另一会话在途条目的同批文件；
# 故只允许这两处降级为 warning，任何**未登记**的新漂移一律 error。
# 这是待修清单而非永久豁免：稿件侧对齐官方 URL 后须从本表删除对应条目。



ORIGINAL_MARKER = "<!-- original -->"



MAX_TITLE = 85


MAX_EXCERPT = 185


# P50（v1.55）CTA 末行终止标点：末块是给读者落地的一步，句号缺失在页面上
# 表现为「句子没写完」。M1 47 语审校实测 th/he/fa/af/ca/sw/bn/ta/vi/nl/tr/it/ur
# 十四语缺终止标点（bn 用 ।、hy 用 ։、ur 用 ۔、he 用 。→.、其余用 .）。
# 泰文没有句点惯例（th 六篇一致缺，属正字法而非漏写），整语向豁免。
# v1.69：法规（kind="regulation"）整类不判——公告类法规以落款日期收尾，
# 日期行天生不带句号，补句号反而是改动官方文本的呈现（见 check_body）。
P50_TERMINAL = ".!?。！？．…؟۔।॥։"












# P65（v2.18）官方文本里的拉丁学名必须逐字保留。
# REG16 47 语重译实证：bn 把 7 个学名整块音译成孟加拉文、旧稿把 Lobesia botrana
# 译成「椋鸟」、多处把属名/种加词拆开改写。P30 只管「拉丁残留过多」，管不到
# 「该保留的拉丁串被抹掉」；P23 只看块型与规模。学名是检疫对象的唯一标识，
# 音译后无法与议定书原文对照，因此单独立规。
# 形如「属名首字母大写 + 种加词全小写」的二元组；STOPWORDS 排除英文声明/机构名
# 里形似的普通词组（This consignment / Fruits from / General Administration…）。
SCI_BINOMIAL_RE = re.compile(r"\b([A-Z][a-z]{3,})\s+([a-z]{4,})\b")




# 判据只由「语向 +
# 词类 + 结构」决定，任何判据源码里不再出现篇目 slug。查欠账：
#   （按篇豁免已取消：判据一律按当前规则判）
# 清账：改完稿把该行 status 置 closed，不删除行（保留交付痕迹）。


SCI_STOPWORDS = frozenset("""
    This The These Those That Fruits Stone Fresh Export Exported Protocol
    Requirements Phytosanitary Quarantine China Chinese People Republic
    General Administration International Standard Measures Customs
    Announcement Import Imports Exportation Plum Apricot European Turanian
    Great Brown Peach Scale Moth Wasp Sawfly Aphid Pest Pests Area Areas
    Cold Treatment Transit Storage Shipment Lot Lots
""".split())


MAX_MDX_BYTES = 100 * 1024



MAX_PACKAGE_BYTES = 60 * 1024 * 1024












__all__ = ['CATEGORIES', 'LOCALES', 'MAX_EXCERPT', 'MAX_MDX_BYTES', 'MAX_PACKAGE_BYTES', 'MAX_TITLE', 'NUMBER_WORD_ALTS', 'ORIGINAL_MARKER', 'P50_TERMINAL', 'REG_CATEGORIES', 'SCI_BINOMIAL_RE', 'SCI_STOPWORDS']
