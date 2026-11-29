"""전문가 기준 통계, 기준 탐색 및 표준점수."""
import csv
import json
import statistics as st
from pathlib import Path

from .language import ENGINE


REF_METRICS = ['sent_len_mean', 'sent_len_sd', 'sent_len_cv', 'adj_diff_ratio', 'mattr', 'hapax_ratio',
               'noun_ratio', 'verb_ratio', 'tri_cov', 'quad_cov', 'ending_top1', 'ending_entropy',
               'start_distinct_ratio', 'dup_pairs_per_100', 'quote_ratio', 'conj_sent_ratio']


def build_reference(results):
    ref = {'engine': ENGINE, 'n': len(results), 'files': [Path(r['file']).name for r in results], 'metrics': {}}
    for k in REF_METRICS:
        v = [r[k] for r in results if r.get(k) is not None]
        ref['metrics'][k] = dict(mean=round(st.mean(v), 4), sd=round(st.pstdev(v), 4), min=min(v), max=max(v))
    mt, tc = ref['metrics']['mattr'], ref['metrics']['tri_cov']
    ref['thresholds'] = dict(mattr_min=round(mt['mean'] - 1.5 * mt['sd'], 3),
                             tri_cov_max=round(tc['mean'] + 1.5 * tc['sd'], 3))
    return ref


def zscores(m, ref):
    out = {}
    for k, s in ref['metrics'].items():
        sd = s['sd'] or 1e-9
        out[k] = round((m[k] - s['mean']) / sd, 2)
    return out


def find_ref(explicit, paths, out):
    cands = [explicit] if explicit else []
    code_dir = Path(__file__).resolve().parents[1]
    cands += [Path(out) / 'reference_stats.json', Path('reference_stats.json'),
              code_dir / 'reference_stats.json', code_dir.parent / 'reference_stats.json']
    for p in paths:
        pp = Path(p)
        cands.append((pp if pp.is_dir() else pp.parent) / 'reference_stats.json')
    for c in cands:
        if c and Path(c).exists():
            return json.loads(Path(c).read_text(encoding='utf-8')), str(c)
    return None, None


def export_reference(results, ref, out):
    (out / 'reference_stats.json').write_text(json.dumps(ref, ensure_ascii=False, indent=2), encoding='utf-8')
    with open(out / 'reference_files.csv', 'w', newline='', encoding='utf-8-sig') as fp:
        w = csv.writer(fp)
        w.writerow(['file'] + REF_METRICS)
        for r in results:
            w.writerow([Path(r['file']).name] + [r[k] for k in REF_METRICS])
    print(f'기준값 저장: {out}/reference_stats.json  (n={len(results)}, engine={ENGINE})')
    for k, s in ref['metrics'].items():
        print(f"  {k:22s} 평균 {s['mean']:<8} SD {s['sd']:<8} 범위 {s['min']}~{s['max']}")
    print('  임계값:', ref['thresholds'])
