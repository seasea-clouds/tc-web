# -*- coding: utf-8 -*-
"""自检：P173 —— 非拉丁语向标题/摘要逐字相同 ≥3（模板样稿残留指纹）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

SAME_TITLE = "进出口食品安全监督管理办法解读"
SAME_EXCERPT = "海关总署发布新规，要求进口商在报关时提交附表样本并保留两年备查记录。"


def _mut_title_cluster(work):
    """E-02① 形状：样稿铺满 48 语——3 个非拉丁语向标题逐字相同。"""
    for lg in ("zh", "ja", "ar"):
        H.patch_fm(H.lang_file(work, lg), "title", SAME_TITLE)


def _mut_excerpt_cluster(work):
    for lg in ("zh", "ja", "hi"):
        H.patch_fm(H.lang_file(work, lg), "excerpt", SAME_EXCERPT)


def _mut_pair_only(work):
    for lg in ("zh", "ja"):
        H.patch_fm(H.lang_file(work, lg), "title", SAME_TITLE)


def _neg_case():
    """负控：仅 2 语逐字相同（zh/ja 共享汉字短标题的合法巧合）不得报红。"""
    why = []
    dest, work = H._copy_fixture("insight")
    try:
        snap = H._snapshot(work)
        _mut_pair_only(work)
        changed, zones, langs = H.classify(snap, work)
        hits = H._rules_hit(work, "P173")
        H._restore(work, snap)
        base = H._rules_hit(work, "P173")
        if hits:
            why.append("2 语相同误报 %d 条" % len(hits))
        if base:
            why.append("基线已红 %d 条" % len(base))
        if not changed:
            why.append("注入未改动字节")
        sc = H.scope_error("P173", zones, langs)
        if sc:
            why.append(sc)
    except Exception as exc:                               # noqa: BLE001
        why.append("运行异常 %s: %s" % (type(exc).__name__, exc))
    finally:
        H._archive(dest)
    ok = not why
    print("  %-4s P173 %-30s %s" % ("OK" if ok else "FAIL",
                                    "负控 2 语相同不报", why[0] if why else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    fails = H.main([
        ("P173", _mut_title_cluster, "3 语标题逐字相同→error"),
        ("P173", _mut_excerpt_cluster, "3 语摘要逐字相同→error"),
    ])
    fails += _neg_case()
    raise SystemExit(1 if fails else 0)
