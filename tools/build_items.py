#!/usr/bin/env python3
"""
生成 data/items.json 与 data/plan.json（24 天全量巩固计划，只练 63 个基础拼音，不含拼读词）。

规则：
- 第 1 天基线：23 个声母 + 24 个韵母 + 16 个整体认读音节，共 63 题（可分两三次做，自动从没答的题继续）
- 第 2–23 天：每天 18 题，固定配比
    2 个重点韵母（ie / üe / er 轮转）
    3 个重点整体认读音节（ye / yue / yuan / yin / yun / ying 轮转）
    3 个读音弱点（f d t n l r c a e ei er ong ri ci 轮转，当天已出现的跳过）
    3 个轮转韵母 + 4 个轮转声母 + 3 个轮转整体认读音节（按顺序轮转，跳过当天已出现的）
- 第 24 天后测：与基线同题同序

运行：python tools/build_items.py
"""
import json
import random
from collections import Counter
from pathlib import Path

SEED = 2026
HERE = Path(__file__).resolve().parent.parent
OUT_ITEMS = HERE / "data" / "items.json"
OUT_PLAN = HERE / "data" / "plan.json"

INITIALS = ['b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 'g', 'k', 'h', 'j', 'q', 'x',
            'zh', 'ch', 'sh', 'r', 'z', 'c', 's', 'y', 'w']
FINALS = ['a', 'o', 'e', 'i', 'u', 'ü', 'ai', 'ei', 'ui', 'ao', 'ou', 'iu', 'ie', 'üe', 'er',
          'an', 'en', 'in', 'un', 'ün', 'ang', 'eng', 'ing', 'ong']
WHOLE = ['zhi', 'chi', 'shi', 'ri', 'zi', 'ci', 'si', 'yi', 'wu', 'yu', 'ye', 'yue', 'yuan', 'yin', 'yun', 'ying']
assert len(INITIALS) == 23 and len(FINALS) == 24 and len(WHOLE) == 16

WEAK_F = ['ie', 'üe', 'er']                       # 记不太清的重点韵母
WEAK_W = ['ye', 'yue', 'yuan', 'yin', 'yun', 'ying']   # 记不太清的重点整体认读音节
WEAK_PRON = ['f', 'd', 't', 'n', 'l', 'r', 'c', 'a', 'e', 'ei', 'er', 'ong', 'ri', 'ci']  # 读音不准的

# 基础音节的朗读用字（没有读音文件时的兜底，交给设备中文语音）
SPEAK_BASE = {
    'a': '阿', 'o': '喔', 'e': '鹅', 'i': '衣', 'u': '乌', 'ü': '迂',
    'ai': '哀', 'ei': '诶', 'ui': '威', 'ao': '凹', 'ou': '欧', 'iu': '优',
    'ie': '耶', 'üe': '约', 'er': '儿', 'an': '安', 'en': '恩', 'in': '因',
    'un': '温', 'ün': '晕', 'ang': '肮', 'eng': '鞥', 'ing': '英', 'ong': '翁',
    'b': '玻', 'p': '坡', 'm': '摸', 'f': '佛', 'd': '得', 't': '特', 'n': '讷', 'l': '勒',
    'g': '哥', 'k': '科', 'h': '喝', 'j': '基', 'q': '欺', 'x': '希',
    'zh': '知', 'ch': '吃', 'sh': '诗', 'r': '日', 'z': '资', 'c': '疵', 's': '思', 'y': '衣', 'w': '乌',
    'zhi': '知', 'chi': '吃', 'shi': '诗', 'ri': '日', 'zi': '资', 'ci': '疵', 'si': '思',
    'yi': '衣', 'wu': '屋', 'yu': '迂', 'ye': '耶', 'yue': '约', 'yuan': '渊',
    'yin': '因', 'yun': '晕', 'ying': '鹰',
}
assert all(x in SPEAK_BASE for x in INITIALS + FINALS + WHOLE)


def rotate(seq, exclude, n, offset):
    """从 seq 的 offset 位置起依次取 n 个，跳过 exclude 里的项。"""
    out, i, L = [], 0, len(seq)
    while len(out) < n and i < L:
        v = seq[(offset + i) % L]
        if v not in exclude:
            out.append(v)
        i += 1
    return out


def base(py):
    return {'pinyin': py, 'group': py, 'kind': 'base', 'speak': SPEAK_BASE[py]}


def build():
    days, titles = {}, {}

    # 第 1 天：基线，全部 63 个，固定顺序
    baseline = INITIALS + FINALS + WHOLE
    days[1] = [base(x) for x in baseline]
    titles[1] = '基线测试（63 题，可分两三次做）'

    # 第 2–23 天：每天 18 题
    for d in range(2, 24):
        k = d - 2
        wf = rotate(WEAK_F, [], 2, k)
        ww = rotate(WEAK_W, [], 3, k)
        chosen = wf + ww
        wp = rotate(WEAK_PRON, chosen, 3, k)
        chosen += wp
        rot_f = rotate([f for f in FINALS if f not in WEAK_F], chosen, 3, 3 * k)
        rot_i = rotate(INITIALS, chosen, 4, 4 * k)
        rot_w = rotate([w for w in WHOLE if w not in WEAK_W], chosen, 3, 3 * k)
        day = chosen + rot_f + rot_i + rot_w
        assert len(day) == 18 and len(set(day)) == 18, (d, day)
        random.Random(SEED + d).shuffle(day)
        days[d] = [base(x) for x in day]
        titles[d] = f"重点 {'/'.join(wf)} · {'/'.join(ww)}"

    # 第 24 天：后测，与基线同题同序
    days[24] = [base(x) for x in baseline]
    titles[24] = '后测（与基线同题）'

    items, next_id = [], 1
    for d in sorted(days):
        phase = 'baseline' if d == 1 else 'post' if d == 24 else 'daily'
        for order, it in enumerate(days[d], start=1):
            items.append({
                'id': next_id, 'day': d, 'order': order, 'phase': phase,
                'pinyin': it['pinyin'], 'char': '', 'emoji': '',
                'group': it['group'], 'kind': 'base', 'speak': it['speak'],
                'final': '', 'init': '',
            })
            next_id += 1

    OUT_ITEMS.parent.mkdir(parents=True, exist_ok=True)
    OUT_ITEMS.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding='utf-8')
    OUT_PLAN.write_text(json.dumps({
        'version': 3, 'seed': SEED,
        'days': [{'day': d, 'title': titles[d], 'total': len(days[d])} for d in sorted(days)],
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    cnt = Counter(x['pinyin'] for d in range(2, 24) for x in days[d])
    lo, hi = min(cnt.values()), max(cnt.values())
    missing = [x for x in baseline if x not in cnt]
    print(f'写出 {len(items)} 题，{len(days)} 天；第 2–23 天每个拼音出现 {lo}–{hi} 次'
          f'（{len(cnt)}/63 覆盖{"，缺：" + " ".join(missing) if missing else ""}）')


if __name__ == '__main__':
    build()
