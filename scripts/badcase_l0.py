#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Badcase L0 规则引擎 v1.0 —— video-badcase-qa skill 内置确定性预筛

只实现已冻结口径的确定性规则（schema v2.5）：
  C2 零锚点格 / E2 格式缺失 / A7 无证据绝对化(粗筛) / A5 音频词 / E1 空白 / D3(重)尾字未完

三级分流契约：
  AUTO_JUDGE —— 直接判（要求 100% 精确率，宁缺毋滥）
  AUTO_CLEAN —— 直接放（不再人工审）
  NEED_L1    —— 语义边界，转 L1（单镜头全程/集合大小/程度词/比喻语境）

用法：
  python3 badcase_l0.py review <评测文本.txt>   # 逐行一条；维度名单独一行可设置所属维度
  python3 badcase_l0.py selftest                # 内置判例回归（改规则后必跑）
"""
import re
import sys
import json
import os

TIMECODE = re.compile(r"\d{1,2}\s*[:：]\s{0,2}\d{2}(?:\s*[:：]\s*\d{2})?|\d+\s*[sS](?![a-zA-Z])|\d+\s*秒")
TIMERANGE = re.compile(r"\d+\s*(?:[:：]\s*\d{2}|[sS]|秒)\s*[-–—~至到]\s*\d+\s*(?:[:：]\s*\d{2}|[sS]|秒)?")
ABSOLUTE = ["全程", "所有", "完全", "全部", "一直", "都以", "全场", "全片", "整片", "始终", "总是", "都"]
E2_PARTS = {
    "问题": re.compile(r"视频\s*存在|存在的\s*问题"),
    "表现": re.compile(r"表\s*现\s*为|表\s*现\s*在|具体\s*表\s*现\s*为"),
    "影响": re.compile(r"导\s*致"),
    "建议": re.compile(r"建\s*议|此处\s*应该|此处\s*应为|可以\s*改|改\s*为|改\s*成|应该"),
}
AUDIO = re.compile(r"音效|音乐|BGM|配音|音频|背景音乐|声音")
EMPTY_OK = {"", "无", "没有", "无问题", "无明显问题", "ok", "OK", "好"}
TAIL_BAD = ("：", ":", "，", ",", "、", "；", ";")
DIMENSIONS = {"表演与动作反馈", "分镜剪辑", "动线与运镜调度", "包装与特效", "环境动态", "内容与脚本一致性"}


def l0_scan(text):
    """返回 [(label, tier, 证据)]，tier ∈ AUTO_JUDGE / AUTO_CLEAN / NEED_L1"""
    out = []
    t = text.strip()

    if t.rstrip("。. ") in EMPTY_OK:
        out.append(("E1", "NEED_L1", "整格空白或只写'无'（须看完整答卷确认）"))
        return out

    anchors = TIMECODE.findall(t)
    n_anchor = len(anchors)

    if n_anchor == 0:
        out.append(("C2", "AUTO_JUDGE", "整格无 mm:ss / Ns / N秒 时间码"))

    missing = [k for k, p in E2_PARTS.items() if not p.search(t)]
    if missing:
        out.append(("E2", "AUTO_JUDGE", "四件套缺：" + "/".join(missing)))

    for w in ABSOLUTE:
        if w in t:
            has_range = bool(TIMERANGE.search(t))
            if has_range:
                out.append(("A7", "AUTO_CLEAN", f"'{w}' 范围被时间窗封闭"))
            elif n_anchor >= 2:
                out.append(("A7", "AUTO_CLEAN", f"'{w}' 有 {n_anchor} 个锚点支撑"))
            elif w == "全程" and n_anchor == 0:
                out.append(("A7", "AUTO_JUDGE", f"'{w}' 跨段开放且零锚点（判例：雾气全程静止）"))
            else:
                out.append(("A7", "NEED_L1",
                            f"'{w}' 锚点 {n_anchor} 个：需 L1 判边界（单镜头全程/封闭小集合/程度词）"))
            break

    m = AUDIO.search(t)
    if m:
        out.append(("A5", "NEED_L1", f"检出音频词 '{m.group(0)}'，需排除比喻语境"))

    if t.endswith(TAIL_BAD):
        out.append(("D3(重)", "AUTO_JUDGE", f"句子止于 '{t[-1]}'，疑未完"))

    return out


def review(path):
    """逐行扫描评测文本；维度名单独一行 → 设置后续条目的所属维度。"""
    dim = ""
    results = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s in DIMENSIONS:
                dim = s
                continue
            if "关注" in s and "视频存在" not in s:  # 维度定义行，跳过
                continue
            hits = l0_scan(s)
            if hits:
                results.append({"dimension": dim, "text": s[:60] + ("…" if len(s) > 60 else ""),
                                "hits": [{"label": h[0], "tier": h[1], "evidence": h[2]} for h in hits]})
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    from collections import Counter
    c = Counter(h["label"] for r in results for h in r["hits"] if h["tier"] == "AUTO_JUDGE")
    n_l1 = sum(1 for r in results for h in r["hits"] if h["tier"] == "NEED_L1")
    print(f"\n== 摘要：{len(results)} 条有命中；AUTO_JUDGE {dict(sorted(c.items())) or '{}'}；NEED_L1 {n_l1} 项转 L1 ==",
          file=sys.stderr)


def selftest():
    cases = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "l0_selftest_cases.json"), encoding="utf-8"))
    fails = 0
    for c in cases:
        got = {(h[0], h[1]) for h in l0_scan(c["text"])}
        want = {(w[0], w[1]) for w in c["expect"]}
        absent = {(w[0],) for w in c.get("expect_absent", [])}
        ok = want <= got and not any(l == g[0] for l in absent for g in got)
        if not ok:
            fails += 1
            print(f"FAIL [{c['name']}]\n  期望含 {want} 禁含 {absent}\n  实际 {got}")
        else:
            print(f"PASS [{c['name']}]")
    print("selftest：" + ("全部通过" if fails == 0 else f"{fails} 项失败"))
    return fails


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "selftest":
        raise SystemExit(selftest())
    if len(sys.argv) == 3 and sys.argv[1] == "review":
        review(sys.argv[2])
        raise SystemExit(0)
    print(__doc__)
    raise SystemExit(2)
