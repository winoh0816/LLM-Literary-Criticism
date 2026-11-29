"""본문 구조 측정과 작성 주체별 비교표."""
import csv
import re
import statistics as st
from pathlib import Path

from .language import nospace, split_sents
from .text_io import collect, read_text


STRUCTURE_METRICS = ('공백 제외 글자 수', '공백 포함 글자 수', '어절 수', '문장 수', '문단 수',
                     '평균 문장 길이', '평균 문단 길이', '문단당 평균 문장 수')
STRUCTURE_HEADER = ('작성 주체', '작품', '문서 구분', '파일', '제외한 제목', '상태', *STRUCTURE_METRICS)
MARKDOWN_HEADING = re.compile(r'^#{1,6}\s+(.+?)\s*#*$')
SECTION_END = re.compile(r'^\s*[\[#(\s]*(?:출처|참고\s*(?:문헌|자료)|sources?|references)\s*(?:[\])]|[:：].*|)$', re.I)


def measure_structure(path, title_lines=None):
    text = read_text(path).replace('\r\n', '\n').replace('\r', '\n').strip()
    lines = text.splitlines()
    if title_lines is None:
        first = lines[0].strip() if lines else ''
        more_text = len(lines) > 1 and any(line.strip() for line in lines[1:])
        looks_like_title = (len(lines) > 2 and not lines[1].strip() and 0 < len(first) <= 45
                            and not re.search(r'[.!?。！？다요][”’"\']?$', first))
        title_lines = int(more_text and (MARKDOWN_HEADING.match(first) is not None or looks_like_title))
    titles = []
    while lines and len(titles) < title_lines:
        line = lines.pop(0).strip()
        if line:
            titles.append(line.lstrip('#').strip())
    body_lines = []
    for line in lines:
        line = line.strip()
        if SECTION_END.fullmatch(line):
            break
        if MARKDOWN_HEADING.match(line) or (line and re.fullmatch(r'[-=_*━]{3,}', line)):
            body_lines.append('')
            continue
        body_lines.append(line)
    paragraphs = [' '.join(block.split()) for block in re.split(r'\n[ \t]*\n', '\n'.join(body_lines)) if block.strip()]
    body = '\n'.join(paragraphs)
    chars = nospace(body)
    sentences = sum(max(1, len(split_sents(p))) for p in paragraphs)
    count = len(paragraphs)
    if not count:
        return ' / '.join(titles), '본문 없음', [None] * len(STRUCTURE_METRICS)
    values = [chars, len(body.replace('\n', '')), len(body.split()), sentences, count,
              chars / sentences, chars / count, sentences / count]
    return ' / '.join(titles), '측정 완료', values


def corpus_inputs(root):
    root = Path(root)
    generated = []
    works = set()
    for model in ('GPT', 'Claude', 'Gemini'):
        for path in collect([root / model]):
            work = path.parent.name.replace('작별하지않는다', '작별하지 않는다')
            if work == '난쏘공':
                work = '난장이가 쏘아올린 작은 공'
            works.add(work)
            generated.append((model, work, '생성', path, 1))
    expert_title_lines = {
        '밀란 쿤데라_참을 수 없는 존재의 가벼움': 2,
        '알베르 카뮈_이방인': 2,
        '한강_채식주의자': 2,
        '한강_작별하지 않는다_WLT(번역)': 0,
        '한강_흰_더가디안(번역)': 0,
    }
    for path in collect([root / 'expert']):
        if '영문' in path.stem or '프롬프트' in path.stem:
            continue
        work = next((name for name in sorted(works, key=len, reverse=True) if name in path.stem), '')
        if not work:
            raise ValueError(f'전문가 평론의 작품을 식별할 수 없습니다. {path}')
        generated.append(('전문가', work, '한국어 번역본' if '번역' in path.stem else '한국어판',
                          path, expert_title_lines.get(path.stem, 1)))
    return generated


def write_structure_csv(path, header, rows):
    with path.open('w', newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def export_structure(inputs, out, compare=False):
    rows = []
    for model, work, kind, path, mode in inputs:
        try:
            title, status, values = measure_structure(path, mode)
        except (OSError, UnicodeError) as exc:
            title, status, values = '', str(exc), [None] * len(STRUCTURE_METRICS)
        rows.append([model, work, kind, str(path), title, status, *values])
    write_structure_csv(out / '평론별_구조지표.csv', STRUCTURE_HEADER, rows)
    if compare:
        groups = ('GPT', 'Claude', 'Gemini', '전문가')
        comparisons, differences = [], []
        for work in sorted({row[1] for row in rows}):
            medians = {}
            for group in groups:
                sample = [row[6:] for row in rows if row[:2] == [group, work] and row[5] == '측정 완료']
                median = [st.median(col) for col in zip(*sample)] if sample else [None] * len(STRUCTURE_METRICS)
                medians[group] = median
                comparisons.append([work, group, len(sample), *median])
            for group in groups[:-1]:
                differences.append([work, group, *[a - b if a is not None and b is not None else None
                                                    for a, b in zip(medians[group], medians['전문가'])]])
        write_structure_csv(out / '작품별_중앙값.csv', ('작품', '작성 주체', '측정 편수', *STRUCTURE_METRICS), comparisons)
        write_structure_csv(out / '전문가_대비_차이.csv', ('작품', '작성 주체', *STRUCTURE_METRICS), differences)
    print(f'측정 완료 {sum(row[5] == "측정 완료" for row in rows)}/{len(rows)}편, 저장 위치 {out}')
