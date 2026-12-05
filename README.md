# TypeProctor (타자 감독관)

**타자 리듬으로 대리시험을 잡아내는 AI** — 인공지능 공학 팀 프로젝트

온라인 시험을 시작할 때 확인 코드 `.tie5Roanl` 을 입력하게 하고, 그 **리듬**(키를 누르고 있는 시간, 다음 키까지의 간격)이
미리 등록한 본인의 리듬과 맞는지 판정합니다. 맞지 않으면 부정행위로 단정하지 않고 「확인 필요」로 교수에게 알립니다.

**데모 영상:** [docs/demo.mov](docs/demo.mov) (등록 → 본인 확인 OK → 다른 사람이 입력하면 「확인 필요」 → 교수 대시보드)

## 폴더 구성

```
typeproctor/
├─ common/features.py        # 31개 특징 계산과 전처리 (노트북과 웹 앱이 같은 함수를 사용)
├─ notebooks/01_train_colab.ipynb   # 학습 노트북 (Colab 에서 실행, 실행 결과 포함)
├─ models/                   # 노트북이 저장한 모델 (웹 앱이 읽음)
├─ results/                  # 그래프, metrics.json, 실험 결과 CSV/JSON
├─ app/                      # Flask 웹 앱 (학생 등록·시험 시작, 교수 대시보드, 데이터 수집)
├─ tests/test_pipeline.py    # 특징 계산과 웹 앱 API 확인
├─ scripts/                  # 노트북 생성 스크립트, 추가 실험 스크립트
├─ slides/                   # 발표 자료 (PowerPoint)
├─ docs/                     # 실험 로그, 인수인계 문서
├─ Dockerfile, docker-compose.yml
└─ data/                     # CMU 데이터 (직접 내려받기, 아래 참고) / SQLite DB
```

## 1. 데이터 받기

CMU Keystroke Dynamics Benchmark (Killourhy & Maxion, 2009)

- 공식: https://www.cs.cmu.edu/~keystroke/DSL-StrongPasswordData.csv
- 저자 GitHub 사본: https://raw.githubusercontent.com/roymaxion/roymaxion.github.io/master/projects/keystroke-benchmark/DSL-StrongPasswordData.csv
- MD5: `470235f96568f28f9ea0da62234ec857` (공식 사이트 게시값)

`data/DSL-StrongPasswordData.csv` 로 저장합니다. 노트북은 파일이 없으면 위 주소에서 자동으로 내려받습니다.

## 2. 학습 (Google Colab)

1. 이 폴더를 팀 GitHub 저장소에 올립니다.
2. Colab 에서 `notebooks/01_train_colab.ipynb` 를 엽니다 (첫 셀의 `REPO_URL` 은 https://github.com/hirohiro-sys/typeproctor.git 로 설정됨).
3. 「런타임 → 모두 실행」 (CPU 로 약 15~20분. GPU 불필요).
4. 생성된 `models/` 폴더의 파일 5개를 내려받아 로컬의 `models/` 에 덮어씁니다.
   (`embedding_weights.npz`, `scaler.json`, `config.json`, `threshold_curve.json`, `embedding_model.keras`)

`models/` 에는 이미 학습된 모델이 들어 있으므로, 학습을 다시 하지 않아도 웹 앱은 바로 실행됩니다.

## 3. 웹 앱 실행 (Docker, M1 Mac)

```bash
docker compose up --build
```

브라우저에서 http://localhost:8000 을 엽니다.

| 화면 | 주소 | 용도 |
| --- | --- | --- |
| 등록 | /enroll | 학생이 확인 코드를 10회 입력해 리듬 등록 |
| 시험 시작 | /exam | 1회 입력 → 「확인 OK」 또는 「확인 필요」 |
| 교수 대시보드 | /teacher | 대조 로그, 임계값 슬라이더, 수집 데이터 CSV 내려받기 |
| 데이터 수집 | /collect | 팀원 자체 데이터 수집 (노트북 10장에서 재평가) |

입력할 때는 **한/영 키로 영어 입력 상태**여야 합니다. 대문자 R 은 Shift 를 누른 채 입력합니다.

### Docker 없이 실행

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-app.txt
cd app && python app.py      # http://localhost:8000
```

## 4. 테스트

```bash
pip install pandas pytest
python -m pytest -q tests
```

## 설계 메모

- 웹 앱은 TensorFlow 없이 NumPy 로 추론합니다 (노트북에서 Keras 출력과 오차 0 확인). Docker 이미지가 가볍고, M1 Mac 이나 TensorFlow 버전 차이로 모델을 못 읽는 문제가 없습니다.
- 31개 특징 계산은 `common/features.py` 한 곳에만 있습니다. 브라우저는 키를 누른/뗀 시각만 보내고, 계산은 서버가 학습 때와 같은 함수로 합니다.
- 실험 과정과 수치는 `docs/EXPERIMENT_LOG.md`, 팀이 할 일은 `docs/HANDOFF.md` 를 보세요.
