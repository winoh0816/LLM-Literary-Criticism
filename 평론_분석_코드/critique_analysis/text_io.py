"""평론 파일 수집, 디코딩 및 본문 읽기."""
import os
import re
from pathlib import Path


SRC_RE = re.compile(r'^\s*[\[\(]?\s*(출처|참고\s*문헌|참고\s*자료|Sources?)\b')


def read_text(path):
    data = Path(path).read_bytes()
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('cp949')


def load(path, no_title):
    text = read_text(path)
    blocks = [b.strip() for b in re.split(r'\n\s*\n', text.strip()) if b.strip()]
    blocks = [b for b in blocks if not re.fullmatch(r'[-=*_━\s]+', b)]
    title = ''
    if not no_title and blocks:
        lines = blocks[0].split('\n')
        title = lines[0].strip().lstrip('#').strip()
        blocks = ([' '.join(l.strip() for l in lines[1:])] if len(lines) > 1 else []) + blocks[1:]
    cut = len(blocks)
    for i, b in enumerate(blocks):
        if SRC_RE.match(b.split('\n')[0]):
            cut = i
            break
    paras, heads = [], []
    for b in blocks[:cut]:
        one = '\n' not in b
        if (one and len(b) <= 30 and not re.search(r'[\.\?\!다요”"]$', b)) or b.startswith('#'):
            heads.append(b)
        else:
            paras.append(re.sub(r'\s+', ' ', b))
    return title, paras, heads


def collect(paths):
    files = set()
    for path in map(Path, paths):
        if path.is_dir():
            for directory, children, names in os.walk(path):
                children[:] = [name for name in children if name not in {'나중에쓸거', '나중에 쓸거'}]
                files.update(Path(directory) / name for name in names if Path(name).suffix.lower() in {'.txt', '.md'})
        elif path.is_file():
            files.add(path)
    return sorted(files)
