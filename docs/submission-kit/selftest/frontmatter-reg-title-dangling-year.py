# -*- coding: utf-8 -*-
"""R62 自检臂：把官方尺副本 es 版标题改成「…, 2026」收尾，断言报 warning 级红。"""
import _harness as H


def arm_year_tail(work):
    p = H.lang_file(work, "es", "regulation")
    H.patch_fm(p, "title", "China eases compliance duties, 2026")


H.main([("R62", arm_year_tail, "es 标题改成「逗号+年份」尾")])
