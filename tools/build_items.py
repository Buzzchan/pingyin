#!/usr/bin/env python3
"""
生成 data/items.json 与 data/plan.json（24 天全量巩固计划）。

规则：
- 第 1 天基线：24 个韵母 + 16 个整体认读音节，共 40 题（可分两次做）
- 第 2–23 天：每天 15 题，固定配比
    1 个弱点韵母（ie/üe/er 轮转）
    2 个弱点整体认读音节（ye/yue/yuan/yin/yun/ying 轮转）
    3 个轮转韵母、3 个轮转声母、2 个轮转整体认读音节（按顺序轮转，覆盖全部）
    3 个弱点词 + 4 个轮转词
- 第 24 天后测：与基线同题同序

运行：python tools/build_items.py
"""
import json
import random
from pathlib import Path

SEED = 2026
HERE = Path(__file__).resolve().parent.parent
OUT_ITEMS = HERE / "data" / "items.json"
OUT_PLAN = HERE / "data" / "plan.json"

FINALS = ['a', 'o', 'e', 'i', 'u', 'ü', 'ai', 'ei', 'ui', 'ao', 'ou', 'iu', 'ie', 'üe', 'er',
          'an', 'en', 'in', 'un', 'ün', 'ang', 'eng', 'ing', 'ong']
INITIALS = ['b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 'g', 'k', 'h', 'j', 'q', 'x',
            'zh', 'ch', 'sh', 'r', 'z', 'c', 's', 'y', 'w']
WHOLE = ['zhi', 'chi', 'shi', 'ri', 'zi', 'ci', 'si', 'yi', 'wu', 'yu', 'ye', 'yue', 'yuan', 'yin', 'yun', 'ying']
WEAK_F = ['ie', 'üe', 'er']
WEAK_W = ['ye', 'yue', 'yuan', 'yin', 'yun', 'ying']

# 基础音节的朗读用字（呼读音近似，交给设备中文语音朗读）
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

# 拼读词：(拼音, 汉字, emoji, 韵母, 声母)。整体认读音节的字会自动归到对应音节分组。
WORDS = [
    ('bà', '爸', '👨', 'a', 'b'), ('mā', '妈', '👩', 'a', 'm'), ('dà', '大', '', 'a', 'd'),
    ('bō', '波', '🌊', 'o', 'b'), ('mò', '墨', '🖋️', 'o', 'm'),
    ('é', '鹅', '🦢', 'e', ''), ('chē', '车', '🚗', 'e', 'ch'), ('hē', '喝', '🥤', 'e', 'h'),
    ('mǐ', '米', '🌾', 'i', 'm'), ('jī', '机', '🤖', 'i', 'j'),
    ('shū', '书', '📖', 'u', 'sh'), ('mù', '木', '🪵', 'u', 'm'), ('tù', '兔', '🐰', 'u', 't'),
    ('nǚ', '女', '👧', 'ü', 'n'), ('lǜ', '绿', '🟢', 'ü', 'l'),
    ('bái', '白', '⚪', 'ai', 'b'), ('hǎi', '海', '🌊', 'ai', 'h'), ('pāi', '拍', '👏', 'ai', 'p'),
    ('fēi', '飞', '✈️', 'ei', 'f'), ('měi', '美', '🌸', 'ei', 'm'), ('gěi', '给', '🎁', 'ei', 'g'),
    ('shuǐ', '水', '💧', 'ui', 'sh'), ('guī', '龟', '🐢', 'ui', 'g'), ('huí', '回', '🔙', 'ui', 'h'),
    ('māo', '猫', '🐱', 'ao', 'm'), ('bāo', '包', '🎒', 'ao', 'b'), ('gāo', '高', '📈', 'ao', 'g'), ('cǎo', '草', '🌿', 'ao', 'c'),
    ('gǒu', '狗', '🐶', 'ou', 'g'), ('dòu', '豆', '🫘', 'ou', 'd'), ('zǒu', '走', '🚶', 'ou', 'z'),
    ('niú', '牛', '🐮', 'iu', 'n'), ('qiú', '球', '⚽', 'iu', 'q'), ('liù', '六', '6️⃣', 'iu', 'l'),
    ('jiě', '姐', '👩', 'ie', 'j'), ('xiě', '写', '✍️', 'ie', 'x'), ('xié', '鞋', '👟', 'ie', 'x'), ('dié', '蝶', '🦋', 'ie', 'd'),
    ('xuě', '雪', '❄️', 'üe', 'x'), ('xué', '学', '📚', 'üe', 'x'), ('jué', '觉', '😴', 'üe', 'j'), ('quē', '缺', '🧩', 'üe', 'q'),
    ('ér', '儿', '👶', 'er', ''), ('ěr', '耳', '👂', 'er', ''), ('èr', '二', '2️⃣', 'er', ''),
    ('shān', '山', '⛰️', 'an', 'sh'), ('lán', '蓝', '🔵', 'an', 'l'), ('sān', '三', '3️⃣', 'an', 's'),
    ('mén', '门', '🚪', 'en', 'm'), ('běn', '本', '📓', 'en', 'b'), ('fēn', '分', '➗', 'en', 'f'), ('wén', '文', '📄', 'en', 'w'),
    ('xīn', '心', '❤️', 'in', 'x'), ('lín', '林', '🌲', 'in', 'l'), ('pīn', '拼', '🧩', 'in', 'p'),
    ('cūn', '村', '🏘️', 'un', 'c'), ('chūn', '春', '🌸', 'un', 'ch'), ('lún', '轮', '🛞', 'un', 'l'),
    ('jūn', '军', '🪖', 'ün', 'j'), ('qún', '群', '👥', 'ün', 'q'), ('xún', '寻', '🔍', 'ün', 'x'),
    ('táng', '糖', '🍬', 'ang', 't'), ('fáng', '房', '🏠', 'ang', 'f'), ('yáng', '羊', '🐑', 'ang', 'y'),
    ('dēng', '灯', '💡', 'eng', 'd'), ('fēng', '风', '🌬️', 'eng', 'f'),
    ('xīng', '星', '⭐', 'ing', 'x'), ('bīng', '冰', '🧊', 'ing', 'b'), ('míng', '明', '☀️', 'ing', 'm'),
    ('hóng', '红', '🔴', 'ong', 'h'), ('lóng', '龙', '🐉', 'ong', 'l'), ('zhōng', '中', '🇨🇳', 'ong', 'zh'),
    ('huā', '花', '🌸', 'ua', 'h'), ('guā', '瓜', '🍉', 'ua', 'g'), ('huà', '画', '🖼️', 'ua', 'h'),
    ('huǒ', '火', '🔥', 'uo', 'h'), ('guǒ', '果', '🍎', 'uo', 'g'), ('zuò', '坐', '🪑', 'uo', 'z'),
    ('niǎo', '鸟', '🐦', 'iao', 'n'), ('qiáo', '桥', '🌉', 'iao', 'q'), ('xiào', '笑', '😄', 'iao', 'x'),
    ('tiān', '天', '🌤️', 'ian', 't'), ('miàn', '面', '🍜', 'ian', 'm'), ('diǎn', '点', '👉', 'ian', 'd'),
    ('xiāng', '香', '🌼', 'iang', 'x'), ('qiáng', '墙', '🧱', 'iang', 'q'),
    ('guāng', '光', '✨', 'uang', 'g'), ('huáng', '黄', '💛', 'uang', 'h'), ('chuáng', '床', '🛏️', 'uang', 'ch'),
    ('xióng', '熊', '🐻', 'iong', 'x'),
    ('kuài', '块', '🧱', 'uai', 'k'), ('guài', '怪', '👾', 'uai', 'g'),
    ('quán', '全', '✅', 'üan', 'q'), ('quán', '泉', '⛲', 'üan', 'q'), ('juǎn', '卷', '🧻', 'üan', 'j'),
    # 整体认读音节的字（分组自动归到 ye / yue / yuan / yin / yun / ying / yi / wu / yu 等）
    ('yé', '爷', '👴', 'ie', 'y'), ('yè', '叶', '🍃', 'ie', 'y'), ('yè', '夜', '🌙', 'ie', 'y'), ('yě', '也', '', 'ie', 'y'),
    ('yuè', '月', '🌕', 'üe', 'y'), ('yuē', '约', '🤝', 'üe', 'y'), ('yuè', '阅', '📖', 'üe', 'y'), ('yuè', '越', '🏃', 'üe', 'y'),
    ('yuán', '圆', '⭕', 'üan', 'y'), ('yuán', '园', '🌳', 'üan', 'y'), ('yuǎn', '远', '🏔️', 'üan', 'y'), ('yuán', '元', '💴', 'üan', 'y'),
    ('yīn', '音', '🎵', 'in', 'y'), ('yīn', '阴', '☁️', 'in', 'y'), ('yín', '银', '🥈', 'in', 'y'), ('yìn', '印', '🖨️', 'in', 'y'),
    ('yún', '云', '☁️', 'ün', 'y'), ('yùn', '运', '🚚', 'ün', 'y'),
    ('yīng', '鹰', '🦅', 'ing', 'y'), ('yíng', '蝇', '🪰', 'ing', 'y'), ('yǐng', '影', '🌑', 'ing', 'y'),
    ('yìng', '硬', '🪨', 'ing', 'y'), ('yíng', '赢', '🏆', 'ing', 'y'),
    ('yī', '衣', '👕', 'i', 'y'), ('wǔ', '五', '5️⃣', 'u', 'w'), ('yú', '鱼', '🐟', 'ü', 'y'),
    ('zhī', '知', '🧠', 'i', 'zh'), ('chī', '吃', '🍚', 'i', 'ch'), ('shī', '诗', '📜', 'i', 'sh'), ('rì', '日', '☀️', 'i', 'r'),
    ('zì', '字', '🔤', 'i', 'z'), ('cí', '词', '📝', 'i', 'c'), ('sī', '思', '💭', 'i', 's'), ('shì', '是', '✅', 'i', 'sh'), ('sì', '四', '4️⃣', 'i', 's'),
]

TONE_TABLE = str.maketrans('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜńňǹ', 'aaaaeeeeiiiioooouuuuüüüünnn')


def strip_tone(p):
    return p.translate(TONE_TABLE)


def group_of(pinyin, final):
    base = strip_tone(pinyin)
    return base if base in WHOLE else final


def rotate(seq, exclude, n, k, offset):
    """从 seq 中按 offset 取 n 个，跳过 exclude 里的项。"""
    out, i, L = [], 0, len(seq)
    while len(out) < n and i < 2 * L:
        v = seq[(offset + i) % L]
        if v not in exclude:
            out.append(v)
        i += 1
    return out


def build():
    all_words = [
        {'pinyin': p, 'char': c, 'emoji': e, 'final': f, 'init': ini, 'group': group_of(p, f), 'kind': 'word', 'speak': c}
        for p, c, e, f, ini in WORDS
    ]
    weak_words = [w for w in all_words if w['group'] in WEAK_W or w['final'] in WEAK_F]
    general_words = [w for w in all_words if w not in weak_words]

    def base(py):
        return {'pinyin': py, 'char': '', 'emoji': '', 'final': '', 'init': '', 'group': py, 'kind': 'base', 'speak': SPEAK_BASE[py]}

    days = {}
    titles = {}

    # 第 1 天：基线
    days[1] = [base(f) for f in FINALS] + [base(w) for w in WHOLE]
    titles[1] = '基线测试（40 题，可分两次做）'

    # 第 2–23 天：混合
    for d in range(2, 24):
        k = d - 2
        wf = WEAK_F[k % 3]
        ww = [WEAK_W[(2 * k) % 6], WEAK_W[(2 * k + 1) % 6]]
        rot_f = rotate(FINALS, WEAK_F, 3, k, 3 * k)
        rot_i = [INITIALS[(3 * k + i) % len(INITIALS)] for i in range(3)]
        rot_w = rotate(WHOLE, WEAK_W, 2, k, 2 * k)
        day_words = [weak_words[(3 * k + i) % len(weak_words)] for i in range(3)]
        day_words += [general_words[(4 * k + i) % len(general_words)] for i in range(4)]
        day = [base(wf)] + [base(w) for w in ww] + [base(f) for f in rot_f] \
            + [base(i) for i in rot_i] + [base(w) for w in rot_w] + day_words
        random.Random(SEED + d).shuffle(day)
        days[d] = day
        titles[d] = f"混合 · {wf} · {'/'.join(ww)}"

    # 第 24 天：后测，同基线同序
    days[24] = [base(f) for f in FINALS] + [base(w) for w in WHOLE]
    titles[24] = '后测（与基线同题）'

    items, next_id = [], 1
    for d in sorted(days):
        phase = 'baseline' if d == 1 else 'post' if d == 24 else 'daily'
        for order, it in enumerate(days[d], start=1):
            items.append({
                'id': next_id, 'day': d, 'order': order, 'phase': phase,
                'pinyin': it['pinyin'], 'char': it['char'], 'emoji': it['emoji'],
                'group': it['group'], 'kind': it['kind'], 'speak': it['speak'],
                'final': it['final'], 'init': it['init'],
            })
            next_id += 1

    OUT_ITEMS.parent.mkdir(parents=True, exist_ok=True)
    OUT_ITEMS.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding='utf-8')
    OUT_PLAN.write_text(json.dumps({
        'version': 2, 'seed': SEED,
        'days': [{'day': d, 'title': titles[d], 'total': len(days[d])} for d in sorted(days)],
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'写出 {len(items)} 题，{len(days)} 天；单词 {len(all_words)} 个（弱点词 {len(weak_words)}）')


if __name__ == '__main__':
    build()
