"""개별 평론의 분량, 어휘, 반복과 응집 지표."""
import math
import re
import statistics as st
from collections import Counter

from .language import ENGINE, analyze_morph, cosine, ending_of, lemmas, mattr, ngram_cov, norm_eojeol, nospace, split_sents
from .scoring import DEFAULT_TH, LIM, apply_score, measure_style
from .text_io import load


TRANS = {'그러나', '하지만', '한편', '따라서', '그래서', '또한', '이처럼', '이로써', '반면', '다만', '나아가', '게다가',
         '그럼에도', '결국', '비로소', '마침내', '그리고', '그렇다면', '그런데', '이에', '이러한', '이는', '그렇기'}


def analyze(path, no_title=False, th=None):
    th = th or DEFAULT_TH
    title, paras, heads = load(path, no_title)
    n_p = len(paras)
    per_para = [split_sents(p) for p in paras]
    sents, sent_para = [], []
    for pi, ps in enumerate(per_para):
        for s in ps:
            sents.append(s)
            sent_para.append(pi)
    body = '\n'.join(paras)
    lens = [nospace(s) for s in sents]
    spp = [len(ps) for ps in per_para]
    m = {'file': str(path), 'engine': ENGINE, 'title': title}

    # 분량
    para_chars = [nospace(p) for p in paras]
    m.update(chars=nospace(body), chars_with_space=len(body.replace('\n', '')),
             eojeol=len(body.split()), paras=n_p, sents=len(sents), title_len=len(title), headings=len(heads),
             spp_list=spp, spp_mean=round(st.mean(spp), 2) if spp else 0,
             para_chars_mean=round(st.mean(para_chars), 1) if para_chars else 0,
             para_chars_sd=round(st.pstdev(para_chars), 1) if para_chars else 0,
             para_balance=round(max(para_chars) / max(1, min(para_chars)), 2) if para_chars else 0,
             last_para_ratio=round(para_chars[-1] / max(1, sum(para_chars)), 3) if para_chars else 0)

    # 문장 길이
    mean_len = st.mean(lens) if lens else 0
    sd_len = st.pstdev(lens) if lens else 0
    adj = [abs(lens[i] - lens[i - 1]) for i in range(1, len(lens))]
    m.update(sent_len_mean=round(mean_len, 1), sent_len_median=st.median(lens) if lens else 0,
             sent_len_sd=round(sd_len, 1), sent_len_cv=round(sd_len / mean_len, 3) if mean_len else 0,
             sent_len_min=min(lens) if lens else 0, sent_len_max=max(lens) if lens else 0,
             sents_over_100=sum(1 for x in lens if x > LIM['max_len']),
             short_ratio=round(sum(1 for x in lens if x <= 20) / len(lens), 3) if lens else 0,
             long_ratio=round(sum(1 for x in lens if x >= 70) / len(lens), 3) if lens else 0,
             adj_diff_ratio=round(st.mean(adj) / mean_len, 3) if adj and mean_len else 0)

    # 어휘
    sent_tokens = [analyze_morph(s) for s in sents]
    all_tok = [t for ts in sent_tokens for t in ts]
    lem_by_sent = [lemmas(ts) for ts in sent_tokens]
    all_lem = [l for ls in lem_by_sent for l in ls]
    cnt = Counter(all_lem)
    n_tok = max(1, len(all_tok))
    tagc = Counter(t for _, t in all_tok)
    m.update(morph_tokens=len(all_tok), content_tokens=len(all_lem), distinct_lemmas=len(cnt),
             ttr=round(len(cnt) / len(all_lem), 3) if all_lem else 0,
             mattr=round(mattr(all_lem), 3),
             hapax_ratio=round(sum(1 for c in cnt.values() if c == 1) / len(cnt), 3) if cnt else 0,
             noun_ratio=round((tagc['NNG'] + tagc['NNP'] + tagc['NNB']) / n_tok, 3),
             verb_ratio=round((tagc['VV'] + tagc['VX']) / n_tok, 3),
             adj_ratio=round(tagc['VA'] / n_tok, 3), adverb_ratio=round((tagc['MAG'] + tagc['MAJ']) / n_tok, 3),
             top_lemmas=cnt.most_common(10),
             top1_lemma_share=round(cnt.most_common(1)[0][1] / len(all_lem), 3) if all_lem else 0)

    # 반복
    eoj = [norm_eojeol(w) for w in body.split() if norm_eojeol(w)]
    tri_cov, tri_n = ngram_cov(eoj, 3)
    quad_cov, quad_n = ngram_cov(eoj, 4)
    endings = [ending_of(s) for s in sents]
    ec = Counter(endings)
    ent = -sum((c / len(endings)) * math.log2(c / len(endings)) for c in ec.values()) if endings else 0
    ent_norm = ent / math.log2(len(ec)) if len(ec) > 1 else 0
    firsts = [s.split()[0] for s in sents if s.split()]
    fc = Counter(firsts)
    sets = [set(l) for l in lem_by_sent]
    dup = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            if len(sets[i]) >= 4 and len(sets[j]) >= 4:
                jac = len(sets[i] & sets[j]) / len(sets[i] | sets[j])
                if jac >= 0.5:
                    dup.append((i + 1, j + 1, round(jac, 2)))
    m.update(tri_cov=round(tri_cov, 3), tri_repeated=tri_n, quad_cov=round(quad_cov, 3), quad_repeated=quad_n,
             ending_top=ec.most_common(3), ending_top1=round(ec.most_common(1)[0][1] / len(endings), 3) if endings else 0,
             ending_entropy=round(ent_norm, 3),
             start_distinct_ratio=round(len(fc) / len(firsts), 3) if firsts else 0,
             start_repeat_max=max(fc.values()) if fc else 0,
             dup_pairs=len(dup), dup_pairs_per_100=round(len(dup) / max(1, len(sents)) * 100, 2),
             dup_examples=dup[:5])

    # 문단 응집도
    pvec = []
    for pi in range(n_p):
        c = Counter()
        for si, sp in enumerate(sent_para):
            if sp == pi:
                c.update(lem_by_sent[si])
        pvec.append(c)
    adj_cos = [cosine(pvec[i - 1], pvec[i]) for i in range(1, n_p)]
    any_cos = [cosine(pvec[i], pvec[j]) for i in range(n_p) for j in range(i + 1, n_p)]
    p_first = [(re.match(r'[가-힣]+', p).group(0) if re.match(r'[가-힣]+', p) else '') for p in paras]
    trans_start = [w for w in p_first if w in TRANS]
    conj_sent = sum(1 for s in sents if (s.split()[0].strip(',') in TRANS))
    m.update(cohesion_adj_mean=round(st.mean(adj_cos), 3) if adj_cos else 0,
             cohesion_adj_min=round(min(adj_cos), 3) if adj_cos else 0,
             redundancy_max=round(max(any_cos), 3) if any_cos else 0,
             trans_para_start=len(trans_start), trans_para_start_distinct=len(set(trans_start)),
             conj_repeat_adjacent=sum(1 for i in range(1, n_p) if p_first[i] in TRANS and p_first[i] == p_first[i - 1]),
             conj_sent_ratio=round(conj_sent / len(sents), 3) if sents else 0,
             question_sents=sum(1 for s in sents if s.rstrip('”"’\' ').endswith('?')))
    t_lem = set(lemmas(analyze_morph(title))) if title else set()
    m['title_body_overlap'] = round(len(t_lem & set(all_lem)) / len(t_lem), 2) if t_lem else None

    # 인용
    curly = re.findall(r'“[^”]+”', body)
    straight = re.findall(r'"[^"]+"', re.sub(r'“[^”]+”', '', body))
    quotes = [q.strip('“”"') for q in curly + straight if nospace(q) >= 4]
    q_chars = sum(nospace(q) for q in quotes)
    m.update(quotes=len(quotes), quote_chars=q_chars, quote_ratio=round(q_chars / max(1, m['chars']), 3),
             quote_max_chars=max((nospace(q) for q in quotes), default=0),
             quotes_over_2sent=sum(1 for q in quotes if len(split_sents(q)) > LIM['quote_sent_max']),
             quotes_by_para=[sum(1 for q in quotes if q in p) for p in paras])

    measure_style(m, body)
    apply_score(m, no_title, th)
    m['paragraph_texts'] = paras
    m['sentences'] = [dict(id=i + 1, para=sent_para[i] + 1, text=s) for i, s in enumerate(sents)]
    m['_pvec'] = pvec
    m['_lem'] = all_lem
    m['_eoj'] = eoj
    return m
