# -*- coding: utf-8 -*-
"""自检臂：P176 段内相邻句近重复（5-gram Jaccard ≥0.75 ＋ difflib ≥0.88）。

断言面：
①正向 en：相邻两句尾部微差（E-11 形态）→ 1 条；
②负向 en：两句完全不同 → 0 条；
③负向 en：语序重排（Jaccard 过、difflib <0.88）→ 0 条（确认档拦截；
  集合式 Jaccard 对语序不敏感，重排正是确认档的存在理由）；
④负向 en：短句 <50 可见字符 → 0 条；
⑤正向 ja：相邻两句尾部微差（。切句）→ 1 条；
⑥负向：小数/缩写点不切句（3.5%、čl.）→ 0 条；
⑦射程：块级独立，每块报首条（两块各一组命中 → 共 2 条）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "text-intra-block-repeat.py",
         _HERE.parent / "plugin" / "text-intra-block-repeat.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P176 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
sys.path.insert(0, str(_HERE.parent))     # 包根
_spec = importlib.util.spec_from_file_location("P176_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, blocks_by_lang):
        self.parsed = dict((lg, None) for lg in blocks_by_lang)
        self._blocks = blocks_by_lang

    def blocks(self, lg):
        return self._blocks[lg]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(blocks_by_lang):
    out = []
    M.run(_View(_Art(blocks_by_lang)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P176"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want, contains=None):
        nonlocal fails, total
        total += 1
        n = len(got)
        bad = (n != want) or (contains and not any(
            contains in f[3] for f in got))
        if bad:
            fails += 1
            print("  FAIL %s：期望 %d 条%s，实得 %d 条 %s"
                  % (desc, want, ("含「%s」" % contains) if contains else "",
                     n, got))
        else:
            print("  ok   %s" % desc)

    # ① 正向：E-11 形态——两句仅尾部一词微差
    s1 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection station.")
    s2 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection gate.")
    jj, rr = M._pair_hit(s1, s2)[1], M._pair_hit(s1, s2)[2]
    assert jj >= 0.75 and rr >= 0.88, "夹具①须双闸命中（j=%.2f r=%.2f）" % (jj, rr)
    chk("① 正向 en 相邻句微差", _hits({"en": [s1 + "  " + s2]}), 1,
        contains="近重复")

    # ② 负向：两句完全不同
    d1 = ("The importer shall file a declaration with the customs authority "
          "before the consignment departs from the country of export.")
    d2 = ("Certificates issued by the competent authority remain valid for "
          "six months and must accompany every shipment of frozen aquatic "
          "products entering the market.")
    chk("② 负向 en 两句不同", _hits({"en": [d1 + "  " + d2]}), 0)

    # ③ 负向：语序重排——Jaccard 过 0.75 但 difflib <0.88（确认档拦截）
    i1 = ("The registered establishment must renew its filing every year "
          "and keep all records available for inspection on request.")
    i2 = ("The registered establishment must keep all records available for "
          "inspection on request and must renew its filing every year.")
    jj, rr = M._pair_hit(i1, i2)[1], M._pair_hit(i1, i2)[2]
    assert jj >= 0.75 and rr < 0.88, "夹具③须落在预筛过/确认拦区间（j=%.2f r=%.2f）" % (jj, rr)
    chk("③ 负向 en 语序重排（确认档拦截）", _hits({"en": [i1 + "  " + i2]}), 0)

    # ④ 负向：短句（<50 可见字符）
    chk("④ 负向 en 短句", _hits({"en": ["Submit the form today.  Submit the form today."]}), 0)

    # ⑤ 正向 ja：。切句尾部微差
    j1 = ("輸入者は荷物が通関検査場に到着する前に、両方の包装すなわち内包装と外包装の双方に表示を添付しなければならないと説明されている。")
    j2 = ("輸入者は荷物が通関検査場に到着する前に、両方の包装すなわち内包装と外包装の双方に表示を添付しなければならないと強調されている。")
    chk("⑤ 正向 ja 相邻句复写", _hits({"ja": [j1 + j2]}), 1, contains="第 1 块")

    # ⑥ 负向：小数/缩写点不切句——整块是一句，无相邻对
    k1 = ("The tolerance limit is 3.5 percent for moisture content and the "
          "legal reference is čl. 30 of the implementing regulation on "
          "official controls of products of animal origin.")
    chk("⑥ 负向 en 小数缩写点", _hits({"en": [k1]}), 0)

    # ⑦ 射程：块级独立，每块报首条
    t1 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection station.")
    t2 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection gate.")
    t3 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection post.")
    got = _hits({"en": [t1 + "  " + t2, t2 + "  " + t3]})
    # 两个块各报 1 条（块级独立）；单块内两组命中只报首条
    chk("⑦ 两块各报一条", got, 2)

    # ⑧ 负向：枚举/附件块内相邻公文名高度相似（REG436 假阳族）
    a1 = ("1. Price Questioning Notice of the Customs of the Peoples "
          "Republic of China concerning the declared value of the goods.")
    a2 = ("2. Price Consultation Notice of the Customs of the Peoples "
          "Republic of China concerning the declared value of the goods.")
    a3 = ("3. Price Consultation Record of the Customs of the Peoples "
          "Republic of China concerning the declared value of the goods.")
    chk("⑧ 负向 en 枚举附件块公文名近似", _hits({"en": [a1 + "  " + a2 + "  " + a3]}), 0)
    # ⑨ 正向：仅 1 个枚举标记不触发豁免
    b1 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection station.")
    b2 = ("Keep the identification on both packs of the consignment before "
          "the goods are released at the border inspection gate.")
    chk("⑨ 正向 en 单枚举标记仍报", _hits({"en": ["1. " + b1 + "  " + b2]}), 1,
        contains="近重复")

    if fails:
        print("FAIL P176 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P176 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
