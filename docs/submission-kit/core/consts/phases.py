# -*- coding: utf-8 -*-
"""core.consts.phases — 插件执行阶段词表（PHASE 常量的合法值）。

Phase 是保序 IntEnum：值即执行顺序（core/loader.discover 按
(phase, id) 排序，小者先跑）。此前 PHASE 是不受控整数——任何插件都能写
任意幻数，拼错一位就悄悄改变执行顺序且无人报错。具名枚举把合法值冻结成
一份词表；合法性校验函数唯一定义在 core/plugin_contract.py（与
COVERAGE 词表同模式），`rules import` 静态门、doctor 架构守卫门、装载器
运行时门三处同取，不再各抄一套。

分档语义（按 2026-12-06 全量扫描 271 个插件的实值分布归纳，证据＝各档
代表插件；新档位须先在这里登记，经 L3 流程）：

  5   PRECHECK     文件级预处理，先于一切内容检查
                    （structure-lf-blankline-precheck）
  10  PACKAGE      包结构与输入面：编码/文件类型/行尾/语向已知/包尺寸
                    （input-encoding、structure-file-type、
                     structure-line-ending、structure-package-size）
  20  FRONTMATTER  frontmatter 元数据与资产登记
                    （frontmatter-*、assets-reg-*、structure-asset-path）
  30  GLOSSARY     词库依赖检查（glossary-* 全族）
  40  BODY_A       正文通用检查（最大群：language/text/structure/hygiene
                    及 frontmatter-reg-meta-align 等 96 个）
  41  BODY_B       正文群插队 B（法规条款主句、概念对照、引文残留）
  42  BODY_C       正文群插队 C（术语等价、暂行草案、进出口指向）
  50  NUMBERS_A    数字规范（numbers-code-identity、date-*、long-scale）
  51  NUMBERS_B    数字群插队 B（标题序号一致）
  55  NUMBERS_C    数字群插队 C（个位数字一致）
  60  LANG_A       语言专项（逐语向：el 分号、fa ZWNJ、ko 日期空格等
                    64 个）
  61  LANG_B       语言群插队 B（标题序号匹配）
  62  LANG_C       语言群插队 C（个位一致）
  64  LANG_D       语言群插队 D（hu 冠词一致）
  66  LANG_E       语言群插队 E（否定比较拆分）
  70  COMPLETENESS 完整性收尾：未翻译/相似度/泄漏检查
                    （language-excerpt-untranslated、cjk-leak、
                     body-similarity）
  80  ASSETS       资产终检：图片存在/规格/计数/外链（assets-* 全族，
                    打包前最后一道）
"""
# 治理声明：本文件属机制层，不承载策略数据；改动须走 README「治理」节的 L3 流程
#（先登记理由 → 行为级等价断言 → selftest --kit 全量），提交说明带 [arch]
#（commit-msg 钩子强制）。策略变更请改 plugins/ 判据或经 submit.py glossary 改库。
import enum


class Phase(enum.IntEnum):
    """插件执行阶段（保序）：PHASE 常量的合法值集合。"""

    PRECHECK = 5
    PACKAGE = 10
    FRONTMATTER = 20
    GLOSSARY = 30
    BODY_A = 40
    BODY_B = 41
    BODY_C = 42
    NUMBERS_A = 50
    NUMBERS_B = 51
    NUMBERS_C = 55
    LANG_A = 60
    LANG_B = 61
    LANG_C = 62
    LANG_D = 64
    LANG_E = 66
    COMPLETENESS = 70
    ASSETS = 80
