"""문장 분리, 형태소 분석 및 어휘 통계."""
import math
import re
import statistics as st
from collections import Counter


try:
    from kiwipiepy import Kiwi
    KIWI = Kiwi()
    ENGINE = 'kiwi'
except Exception:
    KIWI = None
    ENGINE = 'regex'


CONTENT = {'NNG', 'NNP', 'VV', 'VA', 'XR'}


def nospace(s):
    return len(re.sub(r'\s', '', s))


def norm_quotes(text):
    """곧은 따옴표를 둥근 따옴표로 바꿔, 인용문 안의 마침표에서 문장이 잘리지 않게 한다."""
    text = re.sub(r'"([^"]*)"', r'“\1”', text)
    text = re.sub(r"(?<![가-힣A-Za-z])'([^']{1,60})'", r'‘\1’', text)
    return text


def split_sents(text):
    text = norm_quotes(re.sub(r'\s+', ' ', text.strip()))
    if not text:
        return []

    # 인용문 내부 문장부호 보호
    def mask(mt):
        s = mt.group(0)
        inner, tail = s[:-1], s[-1]
        if len(inner) >= 2 and inner[-1] in '.?!':
            inner, last = inner[:-1], inner[-1]
        else:
            last = ''
        inner = inner.replace('.', '').replace('?', '').replace('!', '')
        return inner + last + tail
    text = re.sub(r'“[^”]*”', mask, text)
    # 인용 뒤 조사와 약어를 고려한 문장 분리
    ss = re.split(r'(?:(?<=[\.\?\!])|(?<=[\.\?\!][”’」』\)"]))(?<![A-Z]\.)\s+(?!라고|이라고|며|이며|라며|하며|고\s|는\s|처럼|인\s|의\s|라는|이라는|로\s)', text)
    ss = [s.replace('', '.').replace('', '?').replace('', '!') for s in ss]
    return [s for s in ss if s.strip()]


def analyze_morph(sent):
    """[(form, tag)] — 형태소 분석. regex 모드에서는 어절 단위 근사."""
    if KIWI:
        return [(t.form, t.tag.split('-')[0]) for t in KIWI.tokenize(sent)]
    out = []
    for w in re.findall(r'[가-힣A-Za-z0-9]+', sent):
        out.append((re.sub(r'(은|는|이|가|을|를|의|에|도|로|와|과|에서|으로)$', '', w) or w, 'NNG'))
    return out


def lemmas(tokens):
    res = []
    for f, t in tokens:
        if t in CONTENT:
            res.append(f + ('다' if t in ('VV', 'VA') else ''))
    return res


def cosine(a, b):
    if not a or not b:
        return 0.0
    num = sum(a[k] * b.get(k, 0) for k in a)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def mattr(toks, w=100):
    if not toks:
        return 0.0
    if len(toks) < w:
        return len(set(toks)) / len(toks)
    return st.mean(len(set(toks[i:i + w])) / w for i in range(len(toks) - w + 1))


def ngram_cov(units, n):
    """n-gram 중 2회 이상 반복되는 것이 덮는 위치의 비율, 반복 n-gram 종류 수."""
    if len(units) < n:
        return 0.0, 0
    grams = [tuple(units[i:i + n]) for i in range(len(units) - n + 1)]
    cnt = Counter(grams)
    rep = {g for g, c in cnt.items() if c >= 2}
    cov = set()
    for i, g in enumerate(grams):
        if g in rep:
            cov.update(range(i, i + n))
    return len(cov) / len(units), len(rep)


def norm_eojeol(w):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', w)


def ending_of(sent):
    s = re.sub(r'[\s\.\?\!”"’\'」』\)]+$', '', sent)
    return s[-2:] if len(s) >= 2 else s
