"""평론 분석의 통합 명령줄 진입점."""
import argparse
import sys
from pathlib import Path

from critique_analysis.analysis import analyze
from critique_analysis.reference import build_reference, export_reference, find_ref
from critique_analysis.reports import export_analysis
from critique_analysis.scoring import DEFAULT_TH
from critique_analysis.structure import corpus_inputs, export_structure
from critique_analysis.text_io import collect


def main(argv=None):
    ap = argparse.ArgumentParser(description='평론 객관 지표 분석')
    ap.add_argument('paths', nargs='*')
    ap.add_argument('--out', default='nlp_out')
    ap.add_argument('--no-title', action='store_true')
    ap.add_argument('--structure-only', action='store_true', help='본문 구조 지표를 CSV로 저장')
    ap.add_argument('--title-lines', type=int, choices=range(0, 6), help='구조 측정 시 제외할 첫 제목 줄 수')
    ap.add_argument('--corpus', type=Path, help='GPT·Claude·Gemini·expert 하위 폴더의 작품별 구조 비교')
    ap.add_argument('--ref')
    ap.add_argument('--pairwise', action='store_true')
    ap.add_argument('--build-reference')
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    if a.corpus is not None:
        inputs = corpus_inputs(a.corpus)
        if not inputs:
            ap.error('비교할 평론 파일이 없습니다.')
        export_structure(inputs, out, compare=True)
        return
    if a.structure_only:
        mode = 0 if a.no_title else a.title_lines
        files = collect(a.paths)
        if not files:
            ap.error('분석할 .txt 또는 .md 평론 파일이 없습니다.')
        export_structure([('', '', '', path, mode) for path in files], out)
        return

    if a.build_reference:
        files = collect([a.build_reference])
        res = [analyze(f, no_title=True) for f in files]
        ref = build_reference(res)
        export_reference(res, ref, out)
        return

    files = collect(a.paths)
    if not files:
        print('분석할 파일이 없습니다.')
        return
    ref, ref_path = find_ref(a.ref, a.paths, a.out)
    th = ref['thresholds'] if ref else DEFAULT_TH
    results = [analyze(f, a.no_title, th=th) for f in files]
    export_analysis(results, out, ref, ref_path, compare=a.pairwise)


if __name__ == '__main__':
    code_dir = Path(__file__).resolve().parent
    data_dir = code_dir / 'data'
    if not data_dir.is_dir():
        data_dir = code_dir.parent / 'data'
    main(sys.argv[1:] or ['--corpus', str(data_dir), '--out', str(data_dir.parent / 'nlp_out')])
