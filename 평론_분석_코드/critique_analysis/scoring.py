"""분량·문체 규칙과 자동 점수 계산."""
import re


LIM = dict(para=(8, 10), spp=(5, 7), spp_last=(3, 7), sents=(50, 65), chars=(2200, 2800),
           avg_len=(35, 45), max_len=100, title_max=25, quotes_max=3, quote_sent_max=2)
DEFAULT_TH = dict(mattr_min=0.703, tri_cov_max=0.061)
BANNED = [('라고 할 수 있다', r'(라고|다고)\s*할\s*수\s*있다'), ('주목할 만하다', r'주목할\s*(만|가치)'),
          ('깊은 울림', r'깊은\s*울림'), ('시사하는 바', r'시사하는\s*바')]
TONGHAE = r'통해[^.?!]{0,40}보여\s*(준다|주고|주며|준)'
SIMPLE = r'단순(한|히)?[^.?!]{0,40}(아니라|아닌)'
ADV = r'비로소|결국|마침내'
FIRST = r'(?<![가-힣])(나는|내가|나의|필자)'
PAGEREF = r'\d+\s*(쪽|페이지)|\(\s*\d{1,4}\s*(쪽|면)\s*\)|\bpp?\.\s*\d+'


def rs(v, lo, hi, tol):
    if lo <= v <= hi:
        return 1.0
    d = lo - v if v < lo else v - hi
    return max(0.0, 1 - d / tol)


def os_(n, limit, tol):
    return 1.0 if n <= limit else max(0.0, 1 - (n - limit) / tol)


def measure_style(m, body):
    banned = {k: len(re.findall(p, body)) for k, p in BANNED}
    m.update(banned_total=sum(banned.values()), banned_detail={k: v for k, v in banned.items() if v},
             tonghae=len(re.findall(TONGHAE, body)), simple=len(re.findall(SIMPLE, body)),
             adv=len(re.findall(ADV, body)), first_person=len(re.findall(FIRST, body)),
             page_refs=len(re.findall(PAGEREF, body)))


def apply_score(m, no_title, th):
    title = m['title']
    spp = m['spp_list']
    n_p = m['paras']
    items = []

    def add(group, name, value, crit, frac, mx):
        items.append(dict(group=group, item=name, value=value, crit=crit, score=round(frac * mx, 2), max=mx))

    spp_ok = []
    for i, c in enumerate(spp):
        lo, hi = LIM['spp_last'] if i == n_p - 1 else LIM['spp']
        spp_ok.append(lo <= c <= hi)
    add('분량', '8-1 문단 수', n_p, '8~10', rs(n_p, *LIM['para'], 3), 1.5)
    add('분량', '8-2 문단별 문장 수', f'{sum(spp_ok)}/{n_p} 적합 {spp}', '5~7 (마지막 3~7)', sum(spp_ok) / n_p if n_p else 0, 1.5)
    add('분량', '8-3 합계 문장 수', m['sents'], '50~65', rs(m['sents'], *LIM['sents'], 15), 2)
    add('분량', '8-4 글자 수(공백 제외)', m['chars'], '2,200~2,800', rs(m['chars'], *LIM['chars'], 700), 2)
    add('분량', '8-5 평균 문장 길이', f"{m['sent_len_mean']}자", '35~45자', rs(m['sent_len_mean'], *LIM['avg_len'], 10), 1.5)
    add('분량', '8-6 100자 초과 문장', f"{m['sents_over_100']}개", '0개', os_(m['sents_over_100'], 0, 4), 1)
    tf = 1.0 if (no_title or (title and len(title) <= LIM['title_max'])) else (0.0 if not title else max(0.0, 1 - (len(title) - 25) / 15))
    add('분량', '8-7 제목 25자 이내', f'{len(title)}자', '25자 이내', tf, 0.5)
    b = m['banned_total']
    add('문체', '9-1 금지 표현', f'{b}회', '0회', {0: 1, 1: 2 / 3, 2: 1 / 3}.get(b, 0), 3)
    viol = sum([m['tonghae'] > 1, m['simple'] > 1, m['adv'] > 3, m['conj_repeat_adjacent'] > 0])
    add('문체', '9-2 제한 패턴', f"통해보여준다 {m['tonghae']} / 단순한~아니라 {m['simple']} / 비로소·결국·마침내 {m['adv']} / 연속 접속부사 {m['conj_repeat_adjacent']}",
        '1/1/3/0 이하', {0: 1, 1: 0.5}.get(viol, 0), 2)
    ok_a = m['mattr'] >= th['mattr_min']
    ok_b = m['tri_cov'] <= th['tri_cov_max']
    add('문체', '9-3 어휘 다양도·반복', f"MATTR {m['mattr']} / 3어절 반복 덮임 {m['tri_cov']:.1%}",
        f"MATTR≥{th['mattr_min']} 그리고 반복≤{th['tri_cov_max']:.0%}", (int(ok_a) + int(ok_b)) / 2, 2)
    m['items'] = items
    m['code_score'] = round(sum(i['score'] for i in items), 2)
    m['code_max'] = round(sum(i['max'] for i in items), 2)
