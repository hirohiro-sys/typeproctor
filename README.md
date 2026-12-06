# TypeProctor (타자 감독관)

[![test](https://github.com/hirohiro-sys/typeproctor/actions/workflows/test.yml/badge.svg)](https://github.com/hirohiro-sys/typeproctor/actions/workflows/test.yml)

**타자 리듬으로 대리시험을 잡아내는 AI** — 인공지능 공학 팀 프로젝트 (2026)

온라인 시험을 시작할 때 확인 코드 `.tie5Roanl` 을 한 번 입력하게 하고, 그 **리듬**(키를 누르고 있는 시간, 다음 키까지의 간격)이
학기 초에 등록한 본인의 리듬과 맞는지 신경망으로 판정합니다. 맞지 않으면 부정행위로 단정하지 않고 **「확인 필요」** 로 교수에게 알립니다.

| 항목 | 내용 |
| --- | --- |
| 해결하려는 문제 | 온라인 시험에서 다른 사람이 대신 응시하는 대리시험. 카메라 감독은 학생의 사생활과 교수의 시간을 쓴다 |
| 데이터 | CMU Keystroke Dynamics Benchmark (51명 × 400회, 31개 타이밍 특징) |
| 모델 | MLP 분류로 사전학습 → 트리플렛 손실 Siamese MLP (32차원 임베딩). 처음 보는 사람도 10회 등록으로 판정 |
| 결과 (CMU) | 사람 단위 5-fold 교차검증, 등록 10회: **EER 0.175** (고전 기법 Scaled Manhattan 0.230) |
| 결과 (실제 입력) | 팀원 4명의 브라우저 입력에서는 타인 통과율 96.7%, EER 34% → 데이터 차이(도메인 시프트)가 가장 큰 벽 |
| 시스템 | Flask 웹 앱 (Docker). TensorFlow 없이 NumPy 로 추론 |

---

## 목차

1. [데모](#1-데모)
2. [시스템 구성](#2-시스템-구성)
3. [모델과 학습](#3-모델과-학습)
4. [실험 결과](#4-실험-결과)
5. [실행 방법](#5-실행-방법)
6. [폴더 구성](#6-폴더-구성)
7. [한계와 향후 과제](#7-한계와-향후-과제)
8. [참고 문헌](#8-참고-문헌)

---

## 1. 데모

### 데모 영상

<!--
  영상 넣는 법
  - 10MB 이하: GitHub 웹에서 이 파일을 편집(연필 아이콘)하고, 이 주석 바로 아래 줄에 mp4/mov 파일을 끌어다 놓는다.
    https://github.com/user-attachments/assets/... 주소가 자동으로 들어가고 README 에서 바로 재생된다.
  - 그보다 크면: docs/demo.mp4 로 커밋하면 아래 링크로 내려받을 수 있다.
-->

> 영상: [docs/demo.mp4](docs/demo.mp4) (1분 23초)
> 흐름: 등록(10회 입력) → 본인이 시험 시작 → 「확인 OK」 → 다른 팀원이 같은 학번으로 입력 → 「확인 필요」 → 교수 대시보드

### 화면

| 시험 시작: 본인 | 시험 시작: 리듬이 다른 사람 | 교수 대시보드 |
| --- | --- | --- |
| ![본인 확인 OK](docs/screens/exam_ok.png) | ![확인 필요](docs/screens/exam_review.png) | ![교수 대시보드](docs/screens/teacher.png) |

화면 캡처는 자동 입력 프로그램으로 만든 예시입니다 (임계값 변경 전의 값 1.277 이 표시되어 있음).

---

## 2. 시스템 구성

```mermaid
flowchart LR
  subgraph TRAIN["① 학습 · Google Colab"]
    CMU[("CMU 키스트로크 데이터<br/>51명 × 400회")] --> NB["학습 노트북<br/>EDA · 베이스라인 · Siamese MLP"]
  end

  NB -- "가중치(npz) · scaler · 임계값" --> MODELS[("models/")]

  subgraph APP["② 웹 앱 · Docker (Flask + gunicorn)"]
    FEAT["common/features.py<br/>31개 특징 계산"] --> INF["app/inference.py<br/>NumPy 임베딩 · 거리"]
    INF --> DEC{"거리 ≤ 임계값?"}
    DB[("SQLite<br/>템플릿 · 대조 로그")]
  end

  MODELS --> INF
  STU["학생 브라우저<br/>keydown / keyup 시각"] -- "POST /api/enroll<br/>POST /api/verify" --> FEAT
  DEC -- "OK / 확인 필요" --> STU
  DEC --> DB
  TEA["교수 브라우저<br/>대시보드"] -- "GET /api/results<br/>POST /api/threshold" --> DB
```

### 판정 흐름

```mermaid
sequenceDiagram
  actor S as 학생
  participant B as 브라우저 (keystroke.js)
  participant A as Flask 서버
  participant D as SQLite
  actor T as 교수

  Note over S,D: 학기 초 — 등록
  S->>B: 확인 코드 10회 입력
  B->>A: POST /api/enroll (키별 누른/뗀 시각 × 10)
  A->>A: 31개 특징 → 임베딩 10개 → 평균 = 템플릿
  A->>D: 템플릿 저장

  Note over S,T: 시험 당일 — 확인
  S->>B: 확인 코드 1회 입력
  B->>A: POST /api/verify
  A->>D: 템플릿 조회
  A->>A: 임베딩과 템플릿의 거리 계산
  A->>D: 대조 로그 저장
  A-->>B: OK 또는 확인 필요 (시험은 계속 진행)
  T->>A: 대시보드에서 「확인 필요」 목록 확인, 임계값 조정
```

### 설계에서 정한 것

| 결정 | 이유 |
| --- | --- |
| 브라우저는 키를 누른/뗀 **시각만** 보내고, 특징 계산은 서버에서 | 학습 노트북과 웹 앱이 같은 함수(`common/features.py`)를 쓰게 해 학습·운영 불일치를 막는다 |
| 웹 앱은 TensorFlow 없이 **NumPy 로 추론** | Docker 이미지가 가볍고 M1 Mac 에서도 그대로 동작. Keras 출력과의 최대 오차 1.2×10⁻⁷ (`results/metrics.json`) |
| 판정은 「부정행위」가 아니라 **「확인 필요」** | 본인을 잘못 거부할 수 있으므로 최종 판단은 교수가 한다. 시험은 중단되지 않는다 |
| 모델은 **분류기가 아니라 임베딩(Siamese)** | 분류기는 새 학생이 올 때마다 재학습이 필요. 임베딩은 등록(템플릿 저장)만으로 새 사람을 판정 |
| 화면은 Flask + Jinja2 + 순수 JavaScript | 화면이 5개뿐이고, 키 입력 기록에는 브라우저 기본 API(`keydown`/`keyup`, `performance.now()`)면 충분 |

---

## 3. 모델과 학습

```mermaid
flowchart LR
  E["키 이벤트<br/>(누른/뗀 시각)"] --> F["31개 특징<br/>H × 11 · DD × 10 · UD × 10"]
  F --> P["전처리<br/>H·DD 로그 변환 + 표준화"]
  P --> M["Siamese MLP<br/>31 → 128 → 64 → 32, L2 정규화"]
  M --> T["등록 10회의 임베딩 평균<br/>= 템플릿"]
  M --> Q["시험 때 1회의 임베딩"]
  T --> DIST["유클리드 거리"]
  Q --> DIST
  DIST --> J{"임계값 이하?"}
```

- **특징**: H = 키를 누르고 있던 시간, DD = 누른 뒤 다음 키를 누르기까지, UD = 뗀 뒤 다음 키를 누르기까지 (겹쳐 치면 음수, 전체의 약 11%)
- **학습 방법**: 학습용 33명으로 MLP 분류기(5장)를 먼저 학습하고, 그 은닉층에서 출발해 batch-all 트리플렛 손실(4장 3.2.3)로 미세조정 (margin 0.5, 20 epoch, 학습률 0.0003)
- **평가 방법**: 사람 단위 분할(학습 33명 / 검증 8명 / 테스트 10명). 등록은 세션 1의 첫 K회, 본인 확인은 세션 5–8 — 「학기 초 등록 → 몇 주 뒤 시험」과 같은 조건
- **노트북**: [`notebooks/01_train_colab.ipynb`](notebooks/01_train_colab.ipynb) (실행 결과 포함). 6장에 시행착오가 겪은 순서대로 남아 있습니다

---

## 4. 실험 결과

모든 수치는 실제로 실행한 결과입니다. 과정 전체는 [`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md) 에 있습니다.

### 4.1 CMU 데이터 — 사람 단위 5-fold 교차검증 (EER, 낮을수록 좋음)

| 등록 횟수 | 고전 기법 (Scaled Manhattan) | MLP 은닉층 임베딩 | **Siamese MLP** |
| --- | --- | --- | --- |
| 5회 | 0.246 | 0.223 | **0.205** |
| 10회 | 0.230 | 0.186 | **0.175** |
| 20회 | 0.211 | **0.143** | 0.149 |

fold 간 편차가 ±0.03~0.05 이므로 「등록이 적을수록 Siamese 가 유리한 경향」으로 해석합니다.
원 논문 방식(등록 200회)으로는 고전 기법 EER 0.0955 를 재현해(논문 0.096) 평가 코드를 검증했습니다.

<img src="results/cv5_compare.png" width="560" alt="5-fold 교차검증 EER 비교">

### 4.2 시행착오

| 문제 | 발견 | 대응 |
| --- | --- | --- |
| 트리플렛 학습 붕괴 | 그리드 서치에서 여러 설정이 같은 EER, 손실이 margin 근처에서 정체 | MLP 분류로 사전학습 + batch-all 손실 |
| 과적합 | 100 epoch 에서 학습 손실은 내려가지만 검증 EER 0.433 | 20 epoch, 작은 학습률 |
| 검증·테스트 순위 역전 | 검증 8명에서 1위인 Siamese 가 테스트 10명에서 꼴찌 | 51명 사람 단위 5-fold 교차검증으로 다시 비교 |

### 4.3 실제 브라우저 입력 (팀 자체 데이터)

웹 앱 `/collect` 로 팀원 4명이 직접 입력한 데이터(본인 30회, 다른 3명 각 10회)를 앱과 같은 모델로 평가했습니다 (`scripts/eval_browser.py`).

| 조건 | 본인 거부율 | 타인 통과율 | EER |
| --- | --- | --- | --- |
| CMU 테스트 10명 (임계값 1.277) | 18.9% | 35.4% | — |
| 팀 자체 데이터 (임계값 1.277) | 0% | **96.7%** | 34.2% |

판정 방법(Siamese / 고전 기법)과 등록에 쓰는 회(1~10회째 / 11~20회째 / 1~20회째)를 바꾼 6가지 조건 모두 EER 약 40% 로 차이가 없었습니다.
모델이나 설정이 아니라 **데이터 차이**(CMU 는 같은 코드를 400회·같은 장비, 우리는 30회 이하·브라우저)가 원인이라고 판단했고,
앱의 기본 임계값을 자체 데이터의 EER 지점 부근인 **0.6** 으로 바꿨습니다 (`docker-compose.yml`). 원 타자 데이터는 저장소에 올리지 않았습니다.

---

## 5. 실행 방법

### 5.1 웹 앱 (Docker)

`models/` 에 학습된 모델이 들어 있으므로 학습 없이 바로 실행됩니다.

```bash
git clone https://github.com/hirohiro-sys/typeproctor.git
cd typeproctor
docker compose up --build
```

브라우저에서 http://localhost:8000 을 엽니다. (macOS 는 5000번 포트를 AirPlay 가 쓰는 경우가 있어 8000번을 사용)

| 화면 | 주소 | 용도 |
| --- | --- | --- |
| 등록 | `/enroll` | 학생이 확인 코드를 10회 입력해 리듬 등록 |
| 시험 시작 | `/exam` | 1회 입력 → 「확인 OK」 또는 「확인 필요」 |
| 교수 대시보드 | `/teacher` | 대조 로그, 임계값 슬라이더, 수집 데이터 CSV 내려받기 |
| 데이터 수집 | `/collect` | 자체 데이터 수집 (재평가용) |

입력할 때는 영어 입력 상태(한/영 키, 일본어 키보드는 英数 키)여야 하고, 대문자 R 은 Shift 를 누른 채 입력합니다.

<details>
<summary>Docker 없이 실행</summary>

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-app.txt
APP_THRESHOLD=0.6 python app/app.py      # http://localhost:8000
```
</details>

### 5.2 학습 (Google Colab)

1. Colab 에서 `notebooks/01_train_colab.ipynb` 를 엽니다 (첫 셀이 이 저장소를 clone 합니다).
2. 「런타임 → 모두 실행」. CPU 로 약 15~20분, GPU 불필요.
3. 생성된 `models/` 의 파일(`embedding_weights.npz`, `scaler.json`, `config.json`, `threshold_curve.json`, `embedding_model.keras`)을 로컬 `models/` 에 덮어쓰면 웹 앱이 새 모델을 사용합니다.

CMU 데이터는 노트북이 자동으로 내려받습니다. 직접 받으려면 `data/DSL-StrongPasswordData.csv` 로 저장합니다.

- 공식: https://www.cs.cmu.edu/~keystroke/DSL-StrongPasswordData.csv
- 저자 GitHub 사본: https://raw.githubusercontent.com/roymaxion/roymaxion.github.io/master/projects/keystroke-benchmark/DSL-StrongPasswordData.csv
- MD5: `470235f96568f28f9ea0da62234ec857`

### 5.3 자체 데이터 평가

`/collect` 로 데이터를 모은 뒤, 앱과 같은 모델·임계값으로 본인 거부율과 타인 통과율을 계산합니다.

```bash
docker compose run --rm -v "$PWD/scripts:/srv/scripts:ro" web python /srv/scripts/eval_browser.py
```

### 5.4 테스트

특징 계산, NumPy 추론, 웹 앱 API, 평가 스크립트를 확인합니다. CMU 데이터 없이 실행되며 GitHub Actions 에서 push 마다 자동 실행됩니다.

```bash
pip install -r requirements-dev.txt
ruff check .
python -m pytest -q tests
```

---

## 6. 폴더 구성

```
typeproctor/
├─ common/features.py            # 31개 특징 계산과 전처리 (노트북과 웹 앱이 함께 사용)
├─ notebooks/01_train_colab.ipynb # 학습 노트북 (Colab, 실행 결과 포함)
├─ models/                       # 학습된 모델 (웹 앱이 읽음)
├─ app/
│  ├─ app.py                     # Flask 화면과 API
│  ├─ inference.py               # NumPy 임베딩·거리 계산
│  ├─ db.py                      # SQLite (템플릿, 대조 로그, 수집 데이터, 설정)
│  ├─ static/keystroke.js        # 키를 누른/뗀 시각 기록
│  └─ templates/                 # 화면 5개
├─ scripts/
│  ├─ eval_browser.py            # 자체 데이터 평가 (실험 7·8)
│  ├─ build_notebook.py          # 학습 노트북 생성 스크립트
│  ├─ experiments/               # 탐색용 실험 (붕괴 대응, 설정 비교, 5-fold 교차검증)
│  └─ dev/capture_screens.py     # 화면 캡처용 자동 입력
├─ results/                      # 그래프, metrics.json, 실험 결과 CSV/JSON
├─ tests/                        # pytest
├─ docs/                         # 실험 로그, 화면 캡처
├─ slides/                       # 발표 자료 (PowerPoint)와 생성 스크립트
├─ data/                         # CMU 데이터 / SQLite (git 에 올리지 않음)
└─ Dockerfile, docker-compose.yml
```

---

## 7. 한계와 향후 과제

**막을 수 없는 것**: 본인이 응시하면서 AI 나 다른 사람에게 답을 묻는 경우. 카메라 감독·문제 설계와 함께 쓰는 「한 계층」입니다.

**확인된 한계**
- 연구실 데이터로 만든 모델은 실제 브라우저 입력으로 옮겨지지 않았다 (타인 통과율 96.7%)
- 30회 이하의 입력으로는 리듬이 안정되지 않는다
- 자체 데이터는 4명뿐이라 수치의 불확실성이 크다

**향후 과제**
- 실제 환경에서 여러 날에 걸쳐 1인 수백 회 데이터를 모으고, 그 데이터로 미세조정(도메인 적응)
- 더 긴 확인 코드나 여러 문장으로 판정
- 답안을 작성하는 동안에도 확인하는 연속 인증

**개인정보**: 타자 리듬은 본인 확인에 쓰는 행동 생체 정보입니다. 동의를 받은 경우에만 저장하고, 수집한 데이터는 발표 후 삭제합니다.

---

## 8. 참고 문헌

- K. S. Killourhy and R. A. Maxion, "Comparing Anomaly-Detection Algorithms for Keystroke Dynamics," *IEEE/IFIP DSN*, 2009. — 데이터셋과 Scaled Manhattan 기법
- F. Schroff, D. Kalenichenko, J. Philbin, "FaceNet: A Unified Embedding for Face Recognition and Clustering," *CVPR*, 2015. — 트리플렛 손실
- A. Hermans, L. Beyer, B. Leibe, "In Defense of the Triplet Loss for Person Re-Identification," 2017. — batch-hard / batch-all
