#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""节奏体检：把「AI 味」里唯一能量化的部分量出来。
用法: python3 rhythm.py <文章.md>
红线（2026-11-30 用户定，据库里 9 篇成稿的中位值反推）:
  句均 ≥ 40 汉字   短句(<15 汉字)占比 ≤ 8%   段均 ≥ 100 汉字   最长句 ≥ 150 汉字
不达标就重写句子结构，不是加标点。
"""
import sys, re, statistics

p = sys.argv[1]
s = open(p, encoding="utf-8").read()
s = s.split("**注释")[0].split("还有几件事没有核到")[0]
paras = [x.strip() for x in s.split("\n")
         if x.strip() and not x.startswith(("#", "!", "|", "---", "- ", "> "))]
sents = [x for x in re.split(r"[。！？]", s) if len(re.findall(r"[\u4e00-\u9fa5]", x)) > 3]
L = [len(re.findall(r"[\u4e00-\u9fa5]", x)) for x in sents]
P = [len(re.findall(r"[\u4e00-\u9fa5]", x)) for x in paras]

m_s, sd_s, m_p, mx = statistics.mean(L), statistics.pstdev(L), statistics.mean(P), max(L)
short = sum(1 for x in L if x < 15) / len(L)

rules = [("句均", m_s, 40, "≥"), ("短句占比", short, 0.08, "≤"), ("段均", m_p, 100, "≥"), ("最长句", mx, 150, "≥")]
ok = True
print(f"节奏体检: {p}")
for name, val, thr, op in rules:
    good = val >= thr if op == "≥" else val <= thr
    ok &= good
    shown = f"{val:.0%}" if name == "短句占比" else f"{val:.1f}"
    print(f"  {'✓' if good else '❌'} {name} {shown}（红线 {op} {thr if name!='短句占比' else '8%'}）")
print(f"  句标准差 {sd_s:.1f}，段数 {len(P)}，最长段 {max(P)}")
if not ok:
    print("  → 不达标：合并短句、拉长段落、让长句承担推演。不许靠加逗号凑长度。")
sys.exit(0 if ok else 1)
