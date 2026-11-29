"""기존 실행 명령과 import를 위한 호환 진입점."""
from main import main
from critique_analysis.analysis import TRANS, analyze
from critique_analysis.language import CONTENT, ENGINE, KIWI, analyze_morph, cosine, ending_of, lemmas, mattr, ngram_cov, norm_eojeol, norm_quotes, nospace, split_sents
from critique_analysis.reference import REF_METRICS, build_reference, find_ref, zscores
from critique_analysis.reports import flat, pairwise, write_report
from critique_analysis.scoring import ADV, BANNED, DEFAULT_TH, FIRST, LIM, PAGEREF, SIMPLE, TONGHAE, os_, rs
from critique_analysis.structure import MARKDOWN_HEADING, SECTION_END, STRUCTURE_HEADER, STRUCTURE_METRICS, corpus_inputs, export_structure, measure_structure, write_structure_csv
from critique_analysis.text_io import SRC_RE, collect, load, read_text


if __name__ == '__main__':
    main()
