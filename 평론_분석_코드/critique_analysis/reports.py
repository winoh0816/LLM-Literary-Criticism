"""개별 분석 보고서와 평론 간 유사도 표."""
import csv
import json
from collections import Counter
from pathlib import Path

from .language import ENGINE, cosine
from .reference import REF_METRICS, zscores


def flat(m):
    skip = {'items', 'paragraph_texts', 'sentences', '_pvec', '_lem', '_eoj'}
    out = {}
    for k, v in m.items():
        if k in skip:
            continue
        out[k] = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict, tuple)) else v
    return out


def write_report(results, out, ref, ref_path):
    L = ['# 평론 객관 지표 분석 보고서', '',
         f'- 분석 엔진: {ENGINE}' + (' (정규식 근사 — kiwipiepy 설치 권장)' if ENGINE == 'regex' else ' (kiwipiepy 형태소 분석)'),
         f'- 대상: {len(results)}편',
         f'- 기준값: {ref_path} (참고 평론 {ref["n"]}편)' if ref else '- 기준값: 없음 (--build-reference 로 생성하면 z점수가 표시됩니다)', '']
    for m in results:
        L += [f"## {Path(m['file']).name} — 「{m['title'] or '제목 없음'}」", '',
              f"**코드 채점 {m['code_score']}/{m['code_max']}**", '',
              '| 영역 | 항목 | 측정값 | 기준 | 득점 |', '|---|---|---|---|---|']
        for it in m['items']:
            mark = '' if it['score'] >= it['max'] else ' ⚠'
            L.append(f"| {it['group']} | {it['item']} | {it['value']} | {it['crit']} | {it['score']}/{it['max']}{mark} |")
        L += ['', '### 분량·리듬', '',
              f"- 글자 {m['chars']} (공백 포함 {m['chars_with_space']}), 어절 {m['eojeol']}, 문단 {m['paras']}, 문장 {m['sents']}",
              f"- 문단별 문장 수 {m['spp_list']}, 문단 글자 평균 {m['para_chars_mean']} (SD {m['para_chars_sd']}), 최장/최단 문단 비 {m['para_balance']}, 마지막 문단 비중 {m['last_para_ratio']:.1%}",
              f"- 문장 길이 평균 {m['sent_len_mean']} / 중앙 {m['sent_len_median']} / SD {m['sent_len_sd']} / 변동계수 {m['sent_len_cv']} / 최장 {m['sent_len_max']}",
              f"- 짧은 문장(≤20자) {m['short_ratio']:.0%}, 긴 문장(≥70자) {m['long_ratio']:.0%}, 인접 문장 길이 차 비율 {m['adj_diff_ratio']}",
              '', '### 어휘', '',
              f"- 형태소 {m['morph_tokens']}, 내용어 {m['content_tokens']}, 서로 다른 내용어 {m['distinct_lemmas']}",
              f"- TTR {m['ttr']}, **MATTR(100) {m['mattr']}**, 1회 출현어 비율 {m['hapax_ratio']}",
              f"- 명사 {m['noun_ratio']:.1%}, 동사 {m['verb_ratio']:.1%}, 형용사 {m['adj_ratio']:.1%}, 부사 {m['adverb_ratio']:.1%}",
              f"- 최다 내용어: {', '.join(f'{w}({c})' for w, c in m['top_lemmas'][:8])}",
              '', '### 반복', '',
              f"- 3어절 반복 구 {m['tri_repeated']}종 (본문 덮임 {m['tri_cov']:.1%}), 4어절 {m['quad_repeated']}종 ({m['quad_cov']:.1%})",
              f"- 문장 끝(마지막 2글자) 최다 {m['ending_top']}, 최다 비율 {m['ending_top1']:.0%}, 엔트로피 {m['ending_entropy']}",
              f"- 문장 첫 어절 종류 비율 {m['start_distinct_ratio']}, 같은 첫 어절 최대 {m['start_repeat_max']}회",
              f"- 내용이 겹치는 문장 쌍(내용어 Jaccard≥0.5) {m['dup_pairs']}쌍 {m['dup_examples']}",
              '', '### 구조·응집', '',
              f"- 인접 문단 어휘 응집도(코사인) 평균 {m['cohesion_adj_mean']}, 최저 {m['cohesion_adj_min']}, 문단 쌍 최대 유사 {m['redundancy_max']}",
              f"- 접속어로 시작하는 문단 {m['trans_para_start']}개(종류 {m['trans_para_start_distinct']}), 접속어 시작 문장 비율 {m['conj_sent_ratio']:.0%}, 의문문 {m['question_sents']}개",
              f"- 제목 내용어가 본문에 나타나는 비율 {m['title_body_overlap']}",
              f"- 인용 {m['quotes']}개 (글자 {m['quote_chars']}, 본문 대비 {m['quote_ratio']:.1%}, 최장 {m['quote_max_chars']}자, 문단별 {m['quotes_by_para']})"]
        L.append(f"- 쪽수 표기 {m['page_refs']}회")
        if ref:
            z = zscores(m, ref)
            flag = {k: v for k, v in z.items() if abs(v) >= 2}
            L += ['', '### 참고 평론 대비 (z점수, |z|≥2 는 이탈)', '',
                  '| 지표 | 값 | 참고 평균 | 참고 SD | z |', '|---|---|---|---|---|']
            for k in REF_METRICS:
                s = ref['metrics'][k]
                L.append(f"| {k} | {m[k]} | {s['mean']} | {s['sd']} | {z[k]}{' ⚠' if k in flag else ''} |")
        L.append('')
    (Path(out) / 'report.md').write_text('\n'.join(L), encoding='utf-8')


def pairwise(results, out):
    names = [f"{Path(r['file']).parent.name}/{Path(r['file']).name}" for r in results]
    rows = [['a', 'b', '내용어 코사인', '3어절 Jaccard']]
    for i in range(len(results)):
        for j in range(i + 1, len(results)):
            ca, cb = Counter(results[i]['_lem']), Counter(results[j]['_lem'])
            ga = {tuple(results[i]['_eoj'][k:k + 3]) for k in range(len(results[i]['_eoj']) - 2)}
            gb = {tuple(results[j]['_eoj'][k:k + 3]) for k in range(len(results[j]['_eoj']) - 2)}
            jac = len(ga & gb) / len(ga | gb) if ga | gb else 0
            rows.append([names[i], names[j], round(cosine(ca, cb), 3), round(jac, 3)])
    with open(Path(out) / 'pairwise.csv', 'w', newline='', encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows(rows)
    return rows


def export_analysis(results, out, ref, ref_path, compare=False):
    (out / 'json').mkdir(exist_ok=True)
    for m in results:
        j = {k: v for k, v in m.items() if not k.startswith('_')}
        (out / 'json' / (Path(m['file']).stem + '.json')).write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding='utf-8')
    with open(out / 'results.csv', 'w', newline='', encoding='utf-8-sig') as fp:
        rows = [flat(m) for m in results]
        cols = list(rows[0].keys())
        w = csv.DictWriter(fp, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    write_report(results, out, ref, ref_path)
    for m in results:
        print(f"{Path(m['file']).name}: 코드 채점 {m['code_score']}/{m['code_max']} | 문단 {m['paras']} 문장 {m['sents']} "
              f"글자 {m['chars']} | 문장길이 {m['sent_len_mean']}±{m['sent_len_sd']} | MATTR {m['mattr']} | 3어절 반복 {m['tri_cov']:.1%}")
    if compare and len(results) > 1:
        pairwise(results, out)
    print(f'\n저장: {out}/report.md, results.csv, json/*.json' + (', pairwise.csv' if compare else ''))
