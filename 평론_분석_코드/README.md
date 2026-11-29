# 평론 분석 코드

평론의 글자 수, 문장 수, 문단 수, 어휘와 반복 표현을 측정합니다. Python 3에서 실행하며 입력은 `.txt` 또는 `.md` 파일입니다. 파일은 UTF-8로 저장하는 편이 좋습니다.

## 실행

아래 명령은 작업 폴더에서 실행합니다.

### 전체 연구 자료의 구조 비교

~~~powershell
python .\평론_분석_코드\main.py
~~~

기본 입력은 작업 폴더의 `data`입니다. `data` 안에 `GPT`, `Claude`, `Gemini`, `expert` 폴더가 있어야 합니다. 생성 평론은 작성 모델 아래 작품별 하위 폴더에 둡니다. 전문가 자료에서는 파일명에 `영문` 또는 `프롬프트`가 들어간 파일을 제외합니다.

결과는 `nlp_out`에 저장합니다.

| 파일 | 내용 |
|---|---|
| 평론별_구조지표.csv | 평론별 글자·어절·문장·문단 수와 평균 길이 |
| 작품별_중앙값.csv | 작품과 작성 주체별 측정 편수 및 중앙값 |
| 전문가_대비_차이.csv | 같은 작품에서 생성 평론 중앙값에서 전문가 중앙값을 뺀 값 |

### 개별 파일이나 폴더의 구조 측정

~~~powershell
python .\평론_분석_코드\main.py "평론.txt" --structure-only --out 구조_결과
python .\평론_분석_코드\main.py "평론_폴더" --structure-only --out 구조_결과
~~~

제목은 기본적으로 자동 감지합니다. 제목이 없으면 `--no-title`, 처음 두 줄이 제목이면 `--title-lines 2`를 추가합니다. 문단은 빈 줄로 나누며, 문장 수는 문장부호를 기준으로 추정합니다.

### 어휘·반복·문체까지 분석

~~~powershell
python .\평론_분석_코드\main.py "평론_폴더" --out 분석_결과
~~~

`results.csv`, `report.md`, 평론별 JSON을 생성합니다. `--pairwise`를 추가하면 파일 간 유사도도 `pairwise.csv`로 저장합니다. 형태소 분석에 Kiwi를 사용하려면 `python -m pip install kiwipiepy`로 설치합니다. 설치하지 않아도 정규식 근사로 실행됩니다.

### 기준 통계 생성과 적용

~~~powershell
python .\평론_분석_코드\main.py --build-reference "기준_평론_폴더" --out 기준_결과
python .\평론_분석_코드\main.py "평론.txt" --ref .\기준_결과\reference_stats.json --out 분석_결과
~~~

기준 통계에 넣을 파일만 모은 폴더를 사용합니다. 전체 옵션은 `python .\평론_분석_코드\main.py --help`에서 확인할 수 있습니다. 결과 CSV는 Excel에서 열 수 있습니다.
