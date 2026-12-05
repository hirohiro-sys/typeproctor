"""학습 노트북(notebooks/01_train_colab.ipynb)을 생성하는 스크립트."""
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# TypeProctor 학습 노트북 — 타자 리듬으로 대리시험을 잡아내는 AI

이 노트북 하나로 다음을 모두 수행합니다.

1. CMU Keystroke Dynamics Benchmark 데이터 불러오기
2. EDA (결측값, 음수 UD, 분포, 세션별 변화, PCA)
3. 고전 베이스라인 (Scaled Manhattan) — 원 논문 EER 재현
4. MLP 분류 모델 — "새 학생을 추가할 때마다 재학습" 문제 확인
5. Siamese MLP (트리플렛 손실) — 처음 보는 사람을 K회 입력만으로 등록
6. 하이퍼파라미터·전처리 비교, 임계값 결정
7. 웹 앱용 모델 저장 (`models/`)

**Colab 에서 실행하는 경우:** 맨 위 셀에서 팀 GitHub 저장소를 clone 합니다.
`common/features.py` 를 웹 앱과 공유해야 하기 때문입니다 (학습과 운영의 계산을 동일하게 유지).
""")

code("""
# --- (Colab 전용) 저장소 가져오기 -------------------------------------------
# 팀 저장소 주소로 바꿔서 실행하세요. 로컬(Jupyter)에서는 이 셀을 건너뛰어도 됩니다.
import os, sys
REPO_URL = "https://github.com/hirohiro-sys/typeproctor.git"
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB and not os.path.exists("typeproctor"):
    os.system(f"git clone {REPO_URL}")
if IN_COLAB:
    os.chdir("typeproctor")
    os.system("apt-get -qq install -y fonts-nanum > /dev/null")   # 그래프 한글 폰트
""")

code("""
import os, sys, json, hashlib, random, time, urllib.request
ROOT = os.path.abspath("..") if os.path.basename(os.getcwd()) == "notebooks" else os.getcwd()
sys.path.insert(0, ROOT)

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager
import tensorflow as tf
import keras
from sklearn.decomposition import PCA
from sklearn.metrics import roc_curve

from common.features import FEATURE_COLUMNS, KEYS, PASSCODE, Scaler

SEED = 42
random.seed(SEED); np.random.seed(SEED); tf.random.set_seed(SEED)
DATA_DIR, MODEL_DIR, RESULT_DIR = (os.path.join(ROOT, d) for d in ("data", "models", "results"))
for d in (DATA_DIR, MODEL_DIR, RESULT_DIR):
    os.makedirs(d, exist_ok=True)

# 한글 폰트 설정 (Colab: NanumGothic, Mac/Linux: Noto Sans CJK KR 또는 AppleGothic)
for name in ["NanumGothic", "Noto Sans CJK KR", "AppleGothic", "Malgun Gothic"]:
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
print("TensorFlow", tf.__version__, "/ Keras", keras.__version__)
""")

md("## 1. 데이터 불러오기\n공식 사이트에서 내려받고, 실패하면 저자들이 공개한 GitHub 사본을 사용합니다. MD5 로 원본과 같은지 확인합니다.")
code("""
CSV = os.path.join(DATA_DIR, "DSL-StrongPasswordData.csv")
URLS = ["https://www.cs.cmu.edu/~keystroke/DSL-StrongPasswordData.csv",
        "https://raw.githubusercontent.com/roymaxion/roymaxion.github.io/master/projects/keystroke-benchmark/DSL-StrongPasswordData.csv"]
OFFICIAL_MD5 = "470235f96568f28f9ea0da62234ec857"   # 공식 사이트에 게시된 값

if not os.path.exists(CSV):
    for url in URLS:
        try:
            urllib.request.urlretrieve(url, CSV); print("다운로드:", url); break
        except Exception as e:
            print("실패:", url, e)
md5 = hashlib.md5(open(CSV, "rb").read()).hexdigest()
print("MD5 일치:", md5 == OFFICIAL_MD5)

df = pd.read_csv(CSV)
assert list(df.columns[3:]) == FEATURE_COLUMNS, "컬럼 순서가 common/features.py 와 다릅니다"
print(df.shape, "피험자 수:", df.subject.nunique())
df.head()
""")

md("## 2. EDA")
code("""
eda = {}
eda["rows"], eda["cols"] = df.shape
eda["subjects"] = int(df.subject.nunique())
eda["missing"] = int(df.isna().sum().sum())
UD_COLS = [c for c in FEATURE_COLUMNS if c.startswith("UD.")]
H_COLS = [c for c in FEATURE_COLUMNS if c.startswith("H.")]
DD_COLS = [c for c in FEATURE_COLUMNS if c.startswith("DD.")]
eda["ud_negative_ratio"] = float((df[UD_COLS] < 0).values.mean())
X_all = df[FEATURE_COLUMNS].values
eda["long_pause_ratio_over_2s"] = float((df[DD_COLS] > 2.0).values.mean())
total = df[DD_COLS].sum(axis=1)               # 첫 키 ~ Enter 까지 걸린 시간
eda["total_time_median_by_session"] = total.groupby(df.sessionIndex).median().round(3).to_dict()
print(json.dumps(eda, ensure_ascii=False, indent=1))
df[FEATURE_COLUMNS].describe().T.head(8)
""")

code("""
fig, axes = plt.subplots(1, 3, figsize=(15, 4))
v = df["H.t"]
axes[0].hist(v, bins=80, color="#4C78A8"); axes[0].set_title("H.t (원래 값, 초)")
axes[1].hist(np.log(v), bins=80, color="#F58518"); axes[1].set_title("H.t (로그 변환 후)")
axes[2].hist(df["UD.i.e"], bins=80, color="#54A24B"); axes[2].axvline(0, color="k", lw=1)
axes[2].set_title(f"UD.i.e — 음수 = 겹쳐 치기 (전체 UD 중 {eda['ud_negative_ratio']*100:.1f}%)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "eda_distributions.png"), dpi=150); plt.show()
""")

code("""
fig, ax = plt.subplots(figsize=(7, 4))
med = total.groupby(df.sessionIndex).median()
ax.plot(med.index, med.values, marker="o")
ax.set_xlabel("세션 번호"); ax.set_ylabel("입력 시간 중앙값 (초)")
ax.set_title("세션이 진행될수록 빨라진다 (익숙해짐)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "eda_session_trend.png"), dpi=150); plt.show()
""")

code("""
scaler_eda = Scaler.fit(X_all, use_log=True)
Z = scaler_eda.transform(X_all)
pick = sorted(df.subject.unique())[:8]
mask = df.subject.isin(pick).values
P = PCA(n_components=2, random_state=SEED).fit_transform(Z[mask])
fig, ax = plt.subplots(figsize=(7, 5))
for s in pick:
    m = (df.subject.values[mask] == s)
    ax.scatter(P[m, 0], P[m, 1], s=6, alpha=.5, label=s)
ax.legend(markerscale=3, fontsize=8); ax.set_title("PCA: 원래 특징 공간 (8명)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "eda_pca_raw.png"), dpi=150); plt.show()
""")

md("""
## 3. 데이터 분할과 평가 방법

- 51명을 **학습 33명 / 검증 8명 / 테스트 10명** 으로 사람 단위로 나눕니다 (테스트 10명은 학습에 전혀 사용하지 않음).
- 등록: 그 사람의 첫 K회 입력 (세션 1).
- 본인 시도: 세션 5–8 (201–400번째 입력) — 등록보다 나중에 친 입력.
- 타인 시도: 같은 그룹의 다른 사람 각각에서 세션 5–8 중 무작위 50회.
- 지표: 사람별 EER 의 평균 (원 논문과 같은 방식) + 전체 ROC.
""")
code("""
subjects = sorted(df.subject.unique())
rng = np.random.RandomState(SEED)
perm = list(rng.permutation(subjects))
TEST, VAL, TRAIN = perm[:10], perm[10:18], perm[18:]
print(len(TRAIN), len(VAL), len(TEST))

DATA = {s: df[df.subject == s].sort_values(["sessionIndex", "rep"])[FEATURE_COLUMNS].values for s in subjects}

def eer_from_scores(gen, imp):
    \"\"\"점수는 '거리' (클수록 타인). EER 과 그때의 임계값을 반환.\"\"\"
    y = np.r_[np.zeros(len(gen)), np.ones(len(imp))]
    s = np.r_[gen, imp]
    fpr, tpr, thr = roc_curve(y, s)          # 양성 = 타인
    frr_imp = 1 - tpr                        # 타인을 통과시킨 비율 (= FAR)
    i = np.nanargmin(np.abs(frr_imp - fpr))  # fpr = 본인을 거부한 비율 (= FRR)
    return float((frr_imp[i] + fpr[i]) / 2), float(thr[i])

def make_protocol(group, K, n_imp=50, seed=SEED):
    r = np.random.RandomState(seed)
    out = []
    for s in group:
        enroll = DATA[s][:K]
        genuine = DATA[s][200:400]
        imp = np.vstack([DATA[o][200:400][r.choice(200, n_imp, replace=False)] for o in group if o != s])
        out.append((s, enroll, genuine, imp))
    return out

def evaluate(score_fn, group, K):
    \"\"\"score_fn(enroll, X) -> 거리. 사람별 EER 평균, 전체 점수 반환.\"\"\"
    eers, G, I = [], [], []
    for s, enroll, gen, imp in make_protocol(group, K):
        g, i = score_fn(enroll, gen), score_fn(enroll, imp)
        eers.append(eer_from_scores(g, i)[0]); G.append(g); I.append(i)
    return float(np.mean(eers)), np.concatenate(G), np.concatenate(I)

RESULTS = {}
""")

md("## 4. 고전 베이스라인: Scaled Manhattan (신경망 없음)\n먼저 원 논문의 평가 방식(등록 200회, 타인은 다른 50명의 첫 5회)으로 EER 약 9.6% 를 재현해 평가 코드가 맞는지 확인합니다.")
code("""
POP_MAD = np.mean(np.abs(X_all[df.subject.isin(TRAIN)] - X_all[df.subject.isin(TRAIN)].mean(0)), axis=0)

def scaled_manhattan(enroll, X):
    mu = enroll.mean(0)
    mad = np.mean(np.abs(enroll - mu), axis=0) if len(enroll) >= 5 else POP_MAD   # K<5 는 표본이 적어 학습 집단의 값을 사용
    mad = np.maximum(mad, 1e-4)
    return np.sum(np.abs(X - mu) / mad, axis=1)

# 원 논문 방식 재현 (51명 전원)
paper_eers = []
for s in subjects:
    enroll, gen = DATA[s][:200], DATA[s][200:]
    imp = np.vstack([DATA[o][:5] for o in subjects if o != s])
    paper_eers.append(eer_from_scores(scaled_manhattan(enroll, gen), scaled_manhattan(enroll, imp))[0])
RESULTS["sm_paper_protocol_eer"] = float(np.mean(paper_eers))
print(f"원 논문 방식 재현 EER = {RESULTS['sm_paper_protocol_eer']:.4f}  (논문 보고값 0.096)")

for K in (1, 5, 10):
    e, _, _ = evaluate(scaled_manhattan, TEST, K)
    RESULTS[f"sm_test_K{K}"] = e
    print(f"테스트 10명, 등록 K={K:2d}: EER = {e:.4f}")
""")

md("## 5. MLP 분류 모델 (5장)\n학습 33명을 맞히는 33-클래스 분류기를 만듭니다. 정확도는 높아도, **새 학생이 오면 출력층부터 다시 학습해야** 합니다. 은닉층을 임베딩으로 떼어 내 처음 보는 사람에게 쓸 수 있는지도 확인합니다.")
code("""
scaler = Scaler.fit(np.vstack([DATA[s] for s in TRAIN]), use_log=True)
def XY(group, sl=slice(None)):
    X = np.vstack([DATA[s][sl] for s in group]); y = np.concatenate([[i] * len(DATA[s][sl]) for i, s in enumerate(group)])
    return scaler.transform(X), y

Xtr, ytr = XY(TRAIN, slice(0, 350))     # 세션 1~7 학습
Xho, yho = XY(TRAIN, slice(350, 400))   # 세션 8 평가
keras.utils.set_random_seed(SEED)
mlp = keras.Sequential([keras.Input((31,)),
                        keras.layers.Dense(128, activation="relu"), keras.layers.Dropout(0.2),
                        keras.layers.Dense(64, activation="relu", name="hidden"),
                        keras.layers.Dense(len(TRAIN), activation="softmax")])
mlp.compile(keras.optimizers.Adam(1e-3), "sparse_categorical_crossentropy", metrics=["accuracy"])
hist = mlp.fit(Xtr, ytr, validation_data=(Xho, yho), epochs=40, batch_size=128, verbose=0)
RESULTS["mlp_train_subject_acc_session8"] = float(hist.history["val_accuracy"][-1])
print("학습 33명 식별 정확도 (세션 8):", round(RESULTS["mlp_train_subject_acc_session8"], 4))

hidden = keras.Model(mlp.inputs, mlp.get_layer("hidden").output)
def emb_score_factory(model):
    def score(enroll, X):
        E = model.predict(scaler.transform(enroll), verbose=0); E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
        Q = model.predict(scaler.transform(X), verbose=0);      Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9
        t = E.mean(0); t /= np.linalg.norm(t) + 1e-9
        return np.linalg.norm(Q - t, axis=1)
    return score
for K in (1, 5, 10):
    e, _, _ = evaluate(emb_score_factory(hidden), TEST, K)
    RESULTS[f"mlp_hidden_test_K{K}"] = e
    print(f"MLP 은닉층 임베딩, 테스트 K={K:2d}: EER = {e:.4f}")
""")

md("""
## 6. Siamese MLP (트리플렛 손실, 4장 3.2.3)
같은 사람은 가깝게, 다른 사람은 멀게 놓이도록 임베딩을 학습합니다.
이 섹션은 **실제로 겪은 시행착오 순서 그대로** 기록되어 있습니다 (자세한 내용은 `docs/EXPERIMENT_LOG.md`).
""")
code("""
def batch_hard_triplet_loss(margin):
    \"\"\"배치 안에서 '가장 먼 본인'과 '가장 가까운 타인'만 사용하는 손실.\"\"\"
    def loss(y_true, emb):
        y = tf.reshape(tf.cast(y_true, tf.int32), [-1])
        d = tf.sqrt(tf.maximum(tf.reduce_sum(tf.square(emb[:, None, :] - emb[None, :, :]), -1), 1e-12))
        same = tf.cast(tf.equal(y[:, None], y[None, :]), tf.float32)
        eye = tf.eye(tf.shape(y)[0])
        hardest_pos = tf.reduce_max(d * (same - eye), axis=1)
        hardest_neg = tf.reduce_min(d + 1e3 * same, axis=1)
        return tf.reduce_mean(tf.nn.relu(hardest_pos - hardest_neg + margin))
    return loss

def batch_all_triplet_loss(margin):
    \"\"\"배치 안의 유효한 (앵커, 본인, 타인) 조합을 모두 사용하는 손실 — 학습이 더 안정적.\"\"\"
    def loss(y_true, emb):
        y = tf.reshape(tf.cast(y_true, tf.int32), [-1])
        d = tf.sqrt(tf.maximum(tf.reduce_sum(tf.square(emb[:, None, :] - emb[None, :, :]), -1), 1e-12))
        same = tf.cast(tf.equal(y[:, None], y[None, :]), tf.float32)
        pos = same - tf.eye(tf.shape(y)[0]); neg = 1.0 - same
        t = tf.nn.relu(d[:, :, None] - d[:, None, :] + margin) * (pos[:, :, None] * neg[:, None, :])
        return tf.reduce_sum(t) / (tf.reduce_sum(tf.cast(t > 1e-16, tf.float32)) + 1e-16)
    return loss

def build_embedder(dim=32, hidden=(128, 64), dropout=0.2):
    layers = [keras.Input((31,))]
    for h in hidden:
        layers += [keras.layers.Dense(h, activation="relu")]
        if dropout: layers += [keras.layers.Dropout(dropout)]
    layers += [keras.layers.Dense(dim), keras.layers.UnitNormalization()]
    return keras.Sequential(layers)

def pk_batches(group, sc, P=16, Kb=8, seed=SEED):
    \"\"\"P명 x Kb회씩 뽑아 배치를 만든다 (같은 사람이 반드시 여러 개 들어가야 트리플렛을 만들 수 있음).\"\"\"
    r = np.random.RandomState(seed)
    Xs = {i: sc.transform(DATA[s][:350]) for i, s in enumerate(group)}
    ids = list(Xs)
    def gen():
        while True:
            chosen = r.choice(ids, P, replace=False)
            xb = np.vstack([Xs[c][r.choice(len(Xs[c]), Kb, replace=False)] for c in chosen])
            yield xb.astype("float32"), np.repeat(chosen, Kb).astype("int32")
    return tf.data.Dataset.from_generator(gen, output_signature=(tf.TensorSpec((None, 31), tf.float32), tf.TensorSpec((None,), tf.int32)))

def train_embedder(lossfn, sc, epochs=30, lr=1e-3, dim=32, dropout=0.0, pretrained=None, seed=SEED, group=None):
    \"\"\"pretrained 에 MLP 분류기를 주면, 그 은닉층 위에 임베딩 층을 얹어 미세조정한다.\"\"\"
    keras.utils.set_random_seed(seed)
    if pretrained is None:
        m = build_embedder(dim, (128, 64), dropout)
    else:
        base = keras.models.clone_model(keras.Model(pretrained.inputs, pretrained.get_layer("hidden").output))
        base.set_weights(keras.Model(pretrained.inputs, pretrained.get_layer("hidden").output).get_weights())
        m = keras.Sequential([base, keras.layers.Dense(dim), keras.layers.UnitNormalization()])
    m.compile(keras.optimizers.Adam(lr), loss=lossfn)
    h = m.fit(pk_batches(group or TRAIN, sc, seed=seed), steps_per_epoch=100, epochs=epochs, verbose=0)
    return m, h.history["loss"]

def siamese_score_factory(model, sc):
    def score(enroll, X):
        E = model.predict(sc.transform(enroll), verbose=0)
        t = E.mean(0); t /= np.linalg.norm(t) + 1e-9
        return np.linalg.norm(model.predict(sc.transform(X), verbose=0) - t, axis=1)
    return score

TRIALS = {}
""")

md("""
### 6-1. 첫 시도: 처음부터 batch-hard 트리플렛 + 그리드 서치 (검증 8명, K=10)
수업 4.10 의 그리드 서치를 그대로 적용했습니다. **결과: 고전 베이스라인보다 나쁨.**
여러 설정이 소수점 넷째 자리까지 같은 EER 이 나온 것이 이상해서 학습 곡선을 확인했습니다 (다음 셀).
""")
code("""
grid = []
t0 = time.time()
for dim in (16, 32, 64):
    for margin in (0.2, 0.5):
        for dropout in (0.0, 0.2):
            m, _ = train_embedder(batch_hard_triplet_loss(margin), scaler, epochs=30, dim=dim, dropout=dropout)
            e, _, _ = evaluate(siamese_score_factory(m, scaler), VAL, 10)
            grid.append({"dim": dim, "margin": margin, "dropout": dropout, "val_eer_K10": round(e, 4)})
            print(grid[-1])
grid_df = pd.DataFrame(grid).sort_values("val_eer_K10")
grid_df.to_csv(os.path.join(RESULT_DIR, "grid_search_batch_hard.csv"), index=False)
TRIALS["6-1_best_batch_hard_grid"] = float(grid_df.val_eer_K10.min())
TRIALS["ref_scaled_manhattan_val"] = evaluate(scaled_manhattan, VAL, 10)[0]
TRIALS["ref_mlp_hidden_val"] = evaluate(emb_score_factory(hidden), VAL, 10)[0]
print(f"그리드 최고 {TRIALS['6-1_best_batch_hard_grid']:.4f} / 고전 {TRIALS['ref_scaled_manhattan_val']:.4f} / MLP 은닉층 {TRIALS['ref_mlp_hidden_val']:.4f}  ({time.time()-t0:.0f}초)")
""")

md("### 6-2. 원인 조사: 학습 곡선 — 손실이 margin 값 근처에서 오래 멈춘다 (임베딩 붕괴)")
code("""
m_long, L_long = train_embedder(batch_hard_triplet_loss(0.5), scaler, epochs=100, dim=32)
TRIALS["6-2_batch_hard_100ep_val"] = evaluate(siamese_score_factory(m_long, scaler), VAL, 10)[0]
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(L_long); ax.axhline(0.5, color="gray", ls=":", label="margin = 0.5")
ax.set_xlabel("epoch"); ax.set_ylabel("학습 손실"); ax.legend()
ax.set_title(f"batch-hard 100 epoch: 손실은 {L_long[-1]:.3f} 까지 내려가지만 검증 EER = {TRIALS['6-2_batch_hard_100ep_val']:.3f}")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "trial_collapse_overfit.png"), dpi=150); plt.show()
print("해석: 처음 20 epoch 정도는 모든 입력이 한 점에 모여 손실이 margin 근처에 머문다(붕괴).")
print("      오래 학습하면 학습용 33명은 외워 버리지만(손실↓) 처음 보는 사람에게는 오히려 나빠진다(과적합).")
""")

md("""
### 6-3. 해결 시도: MLP 분류기로 먼저 학습(사전학습) → 그 위에서 batch-all 트리플렛으로 미세조정
- 붕괴 대책: 분류 학습으로 이미 '사람을 구별하는 특징'을 가진 은닉층에서 출발한다.
- 과적합 대책: 모든 유효 조합을 쓰는 batch-all 손실 + 짧은 학습 + 작은 학습률.
""")
code("""
sweep = []
for margin in (0.2, 0.5):
    for epochs in (20, 40):
        m, _ = train_embedder(batch_all_triplet_loss(margin), scaler, epochs=epochs, lr=3e-4, pretrained=mlp)
        e = evaluate(siamese_score_factory(m, scaler), VAL, 10)[0]
        sweep.append({"margin": margin, "epochs": epochs, "val_eer_K10": round(e, 4)}); print(sweep[-1])
sweep_df = pd.DataFrame(sweep).sort_values("val_eer_K10")
sweep_df.to_csv(os.path.join(RESULT_DIR, "sweep_pretrain_batch_all.csv"), index=False)
best = sweep_df.iloc[0].to_dict()
cfg = {"dim": 32, "margin": float(best["margin"]), "epochs": int(best["epochs"]), "lr": 3e-4, "pretrain": "MLP softmax (33명)", "loss": "batch-all triplet"}
TRIALS["6-3_best_pretrain_batch_all"] = float(best["val_eer_K10"])
print("선택한 설정:", cfg)
""")

md("### 6-4. 전처리 비교: 로그 변환의 효과 (6-3 설정 고정)")
code("""
scaler_nolog = Scaler.fit(np.vstack([DATA[s] for s in TRAIN]), use_log=False)
Xtr2 = scaler_nolog.transform(np.vstack([DATA[s][:350] for s in TRAIN]))
keras.utils.set_random_seed(SEED)
mlp_nolog = keras.models.clone_model(mlp); mlp_nolog.compile(keras.optimizers.Adam(1e-3), "sparse_categorical_crossentropy")
mlp_nolog.fit(Xtr2, ytr, epochs=40, batch_size=128, verbose=0)
m_nolog, _ = train_embedder(batch_all_triplet_loss(cfg["margin"]), scaler_nolog, epochs=cfg["epochs"], lr=cfg["lr"], pretrained=mlp_nolog)
TRIALS["6-4_val_log"] = TRIALS["6-3_best_pretrain_batch_all"]
TRIALS["6-4_val_nolog"] = evaluate(siamese_score_factory(m_nolog, scaler_nolog), VAL, 10)[0]
print(f"로그 변환 O: {TRIALS['6-4_val_log']:.4f} / X: {TRIALS['6-4_val_nolog']:.4f}")
use_log = TRIALS["6-4_val_log"] <= TRIALS["6-4_val_nolog"]
final_scaler = scaler if use_log else scaler_nolog
pre_model = mlp if use_log else mlp_nolog
json.dump(TRIALS, open(os.path.join(RESULT_DIR, "trials.json"), "w"), ensure_ascii=False, indent=2)
""")

md("""
### 6-5. 최종 모델과 테스트 평가 (처음 보는 10명)
검증 8명만으로 고른 설정이라 우연일 수 있습니다. 그래서 **시드를 3개 바꿔** 학습하고 평균과 표준편차를 보고합니다.
웹 앱에는 첫 번째 시드의 모델을 사용합니다.
""")
code("""
seed_eers = {K: [] for K in (1, 5, 10, 20)}
for i, sd in enumerate((SEED, SEED + 1, SEED + 2)):
    m, L = train_embedder(batch_all_triplet_loss(cfg["margin"]), final_scaler, epochs=cfg["epochs"], lr=cfg["lr"], pretrained=pre_model, seed=sd)
    if i == 0:
        final_model, loss_curve = m, L
    for K in seed_eers:
        seed_eers[K].append(evaluate(siamese_score_factory(m, final_scaler), TEST, K)[0])
score_fn = siamese_score_factory(final_model, final_scaler)
curves = {}
for K in (1, 5, 10, 20):
    e, G, I = evaluate(score_fn, TEST, K)
    curves[K] = (G, I)
    RESULTS[f"siamese_test_K{K}"] = float(np.mean(seed_eers[K]))
    RESULTS[f"siamese_test_K{K}_std"] = float(np.std(seed_eers[K]))
    print(f"Siamese, 테스트 K={K:2d}: EER = {np.mean(seed_eers[K]):.4f} ± {np.std(seed_eers[K]):.4f}  (시드별 {np.round(seed_eers[K], 4)})")
RESULTS[f"sm_test_K20"] = evaluate(scaled_manhattan, TEST, 20)[0]
RESULTS[f"mlp_hidden_test_K20"] = evaluate(emb_score_factory(hidden), TEST, 20)[0]
RESULTS.update({f"trial_{k}": v for k, v in TRIALS.items()})

fig, ax = plt.subplots(figsize=(6, 3.5)); ax.plot(loss_curve); ax.set_xlabel("epoch"); ax.set_ylabel("batch-all triplet loss"); ax.set_title("최종 모델 학습 곡선 (사전학습 후 미세조정)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "siamese_loss.png"), dpi=150); plt.show()
""")

md("""
## 7. 임계값 결정 (검증 8명으로 정하고 테스트 10명에 적용)
- **기본값: 검증 데이터의 EER 지점** — 본인 거부와 타인 통과가 비슷해지는 점
- 참고: 본인 거부율 5% 이하 지점 — 본인을 거의 거부하지 않지만 타인도 많이 통과한다
""")
code("""
_, Gv, Iv = evaluate(score_fn, VAL, 10)
_, THR_EER = eer_from_scores(Gv, Iv)
THR_FRR5 = float(np.quantile(Gv, 0.95))
THRESHOLD = THR_EER
Gt, It = curves[10]
for name, thr in (("eer", THR_EER), ("frr5", THR_FRR5)):
    RESULTS[f"threshold_{name}"] = float(thr)
    RESULTS[f"test_FRR_at_{name}"] = float((Gt > thr).mean())
    RESULTS[f"test_FAR_at_{name}"] = float((It <= thr).mean())
    print(f"[{name}] 임계값 {thr:.4f}: 테스트 본인 거부율 {RESULTS[f'test_FRR_at_{name}']:.3f}, 타인 통과율 {RESULTS[f'test_FAR_at_{name}']:.3f}")

ths = np.linspace(min(Gt.min(), It.min()), max(np.quantile(It, .99), Gt.max()), 300)
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(ths, [(Gt > t).mean() for t in ths], label="본인 거부율 (FRR)")
ax.plot(ths, [(It <= t).mean() for t in ths], label="타인 통과율 (FAR)")
ax.axvline(THR_EER, color="k", ls="--", lw=1, label="기본 임계값 (검증 EER 지점)")
ax.axvline(THR_FRR5, color="gray", ls=":", lw=1, label="본인 거부 5% 지점")
ax.set_xlabel("거리 임계값"); ax.set_ylabel("비율"); ax.legend(fontsize=8); ax.set_title("임계값에 따른 FRR / FAR (테스트 10명, K=10)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "far_frr_threshold.png"), dpi=150); plt.show()
""")

md("## 8. 결과 정리 그래프")
code("""
Ks = [1, 5, 10, 20]
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(Ks, [RESULTS[f"sm_test_K{k}"] for k in Ks], marker="o", label="Scaled Manhattan (고전)")
ax.plot(Ks, [RESULTS[f"mlp_hidden_test_K{k}"] for k in Ks], marker="o", label="MLP 은닉층 임베딩")
ax.plot(Ks, [RESULTS[f"siamese_test_K{k}"] for k in Ks], marker="o", label="Siamese MLP (트리플렛)")
ax.set_xticks(Ks); ax.set_xlabel("등록 입력 횟수 K"); ax.set_ylabel("EER (낮을수록 좋음)")
ax.set_title("처음 보는 10명: 등록 횟수별 EER"); ax.legend()
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "eer_vs_k.png"), dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(5.5, 5))
for name, fn in [("Scaled Manhattan", scaled_manhattan), ("MLP 은닉층", emb_score_factory(hidden)), ("Siamese MLP", score_fn)]:
    _, G, I = evaluate(fn, TEST, 10)
    fpr, tpr, _ = roc_curve(np.r_[np.zeros(len(G)), np.ones(len(I))], np.r_[G, I])
    ax.plot(fpr, tpr, label=name)
ax.plot([0, 1], [0, 1], "k:", lw=1); ax.set_xlabel("본인 거부율"); ax.set_ylabel("타인 탐지율"); ax.set_title("ROC (테스트 10명, K=10)"); ax.legend()
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "roc_k10.png"), dpi=150); plt.show()

Zt = final_model.predict(final_scaler.transform(np.vstack([DATA[s][200:400] for s in TEST[:8]])), verbose=0)
lab = np.repeat(TEST[:8], 200)
P2 = PCA(2, random_state=SEED).fit_transform(Zt)
fig, ax = plt.subplots(figsize=(7, 5))
for s in TEST[:8]:
    ax.scatter(P2[lab == s, 0], P2[lab == s, 1], s=6, alpha=.5, label=s)
ax.legend(markerscale=3, fontsize=8); ax.set_title("PCA: Siamese 임베딩 공간 (처음 보는 8명)")
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "pca_embedding.png"), dpi=150); plt.show()
""")

md("""
## 8-1. 교차검증으로 다시 비교 (사람 단위 5-fold, 4장)
검증 8명에서는 Siamese 가 가장 좋았지만, 테스트 10명에서는 고전 기법보다 나빴습니다. 8명·10명은 너무 적어서 **누가 뽑혔는지에 따라 순위가 바뀝니다.**
그래서 51명을 5그룹으로 나눠, 각 그룹을 한 번씩 테스트로 쓰는 교차검증으로 세 방법을 다시 비교합니다 (fold 마다 약 41명으로 학습).
""")
code("""
def cv_fold(train, test, Ks=(5, 10, 20)):
    sc = Scaler.fit(np.vstack([DATA[s] for s in train]), use_log=True)
    X = sc.transform(np.vstack([DATA[s][:350] for s in train])); y = np.concatenate([[i] * 350 for i in range(len(train))])
    keras.utils.set_random_seed(SEED)
    clf = keras.Sequential([keras.Input((31,)), keras.layers.Dense(128, activation="relu"), keras.layers.Dropout(0.2),
                            keras.layers.Dense(64, activation="relu", name="hidden"), keras.layers.Dense(len(train), activation="softmax")])
    clf.compile(keras.optimizers.Adam(1e-3), "sparse_categorical_crossentropy"); clf.fit(X, y, epochs=40, batch_size=128, verbose=0)
    hid = keras.Model(clf.inputs, clf.get_layer("hidden").output)
    sia, _ = train_embedder(batch_all_triplet_loss(cfg["margin"]), sc, epochs=cfg["epochs"], lr=cfg["lr"], pretrained=clf, group=list(train))
    def mlp_score(enroll, Q):
        E = hid.predict(sc.transform(enroll), verbose=0); E /= np.linalg.norm(E, axis=1, keepdims=True)
        Z = hid.predict(sc.transform(Q), verbose=0);      Z /= np.linalg.norm(Z, axis=1, keepdims=True)
        t = E.mean(0); t /= np.linalg.norm(t); return np.linalg.norm(Z - t, axis=1)
    out = {}
    for K in Ks:
        out[f"Scaled Manhattan|{K}"] = evaluate(scaled_manhattan, test, K)[0]
        out[f"MLP 은닉층|{K}"] = evaluate(mlp_score, test, K)[0]
        out[f"Siamese MLP|{K}"] = evaluate(siamese_score_factory(sia, sc), test, K)[0]
    return out

order = list(np.random.RandomState(7).permutation(subjects))
folds = [order[i::5] for i in range(5)]
cv_rows = []
for i, test_f in enumerate(folds):
    r = cv_fold([s for s in order if s not in test_f], test_f); cv_rows.append(r)
    print(i, {k: round(v, 3) for k, v in r.items()})
cv_df = pd.DataFrame(cv_rows)
cv_sum = cv_df.agg(["mean", "std"]).T
cv_sum.to_csv(os.path.join(RESULT_DIR, "cv5_summary.csv"))
for k in cv_sum.index:
    RESULTS[f"cv5|{k}|mean"] = float(cv_sum.loc[k, "mean"]); RESULTS[f"cv5|{k}|std"] = float(cv_sum.loc[k, "std"])

methods = ["Scaled Manhattan", "MLP 은닉층", "Siamese MLP"]; Ks = [5, 10, 20]
fig, ax = plt.subplots(figsize=(8, 4.2)); w = 0.26
for j, mth in enumerate(methods):
    mu = [cv_sum.loc[f"{mth}|{k}", "mean"] for k in Ks]; sd = [cv_sum.loc[f"{mth}|{k}", "std"] for k in Ks]
    ax.bar(np.arange(3) + (j - 1) * w, mu, w, yerr=sd, capsize=3, label=mth)
ax.set_xticks(range(3)); ax.set_xticklabels([f"등록 K={k}" for k in Ks]); ax.set_ylabel("EER (낮을수록 좋음)")
ax.set_title("사람 단위 5-fold 교차검증 (51명, 평균 ± 표준편차)"); ax.legend()
plt.tight_layout(); plt.savefig(os.path.join(RESULT_DIR, "cv5_compare.png"), dpi=150); plt.show()
cv_sum.round(4)
""")

md("## 9. 웹 앱용으로 저장\n- `embedding_model.keras` : 수업 6.4.5 방식의 Keras 모델\n- `embedding_weights.npz` : 웹 앱은 TensorFlow 없이 NumPy 로 같은 계산을 한다 (Docker 이미지가 가볍고, M1 Mac·버전 차이 문제가 없다)\n- `scaler.json`, `config.json`")
code("""
final_model.save(os.path.join(MODEL_DIR, "embedding_model.keras"))
def dense_layers(model):
    out = []
    for l in model.layers:
        if isinstance(l, keras.Model): out += dense_layers(l)
        elif isinstance(l, keras.layers.Dense): out.append(l)
    return out
dense = dense_layers(final_model)
np.savez(os.path.join(MODEL_DIR, "embedding_weights.npz"),
         **{f"W{i}": l.get_weights()[0] for i, l in enumerate(dense)},
         **{f"b{i}": l.get_weights()[1] for i, l in enumerate(dense)})
open(os.path.join(MODEL_DIR, "scaler.json"), "w").write(final_scaler.to_json())
config = {"passcode": PASSCODE, "enroll_count": 10, "threshold": THRESHOLD, "threshold_frr5": THR_FRR5,
          "model": cfg, "use_log": bool(use_log),
          "n_layers": len(dense), "trained_with": {"tensorflow": tf.__version__, "keras": keras.__version__},
          "split": {"train": TRAIN, "val": VAL, "test": TEST}}
json.dump(config, open(os.path.join(MODEL_DIR, "config.json"), "w"), ensure_ascii=False, indent=2)
# 교수 대시보드의 임계값 슬라이더용: 테스트 10명(K=10)의 본인/타인 거리
Gt10, It10 = curves[10]
json.dump({"genuine": np.round(Gt10, 4).tolist(), "impostor": np.round(It10, 4).tolist(),
           "min": float(np.quantile(Gt10, 0.01)), "max": float(np.quantile(It10, 0.99))},
          open(os.path.join(MODEL_DIR, "threshold_curve.json"), "w"))

# NumPy 추론이 Keras 와 같은 결과를 내는지 확인 (앱에서 쓰는 계산과 동일)
w = np.load(os.path.join(MODEL_DIR, "embedding_weights.npz"))
def np_embed(x):
    h = x
    for i in range(config["n_layers"]):
        h = h @ w[f"W{i}"] + w[f"b{i}"]
        if i < config["n_layers"] - 1: h = np.maximum(h, 0)
    return h / np.linalg.norm(h, axis=1, keepdims=True)
xs = final_scaler.transform(DATA[TEST[0]][:20])
RESULTS["numpy_vs_keras_max_abs_diff"] = float(np.abs(np_embed(xs) - final_model.predict(xs, verbose=0)).max())
print("NumPy vs Keras 최대 오차:", RESULTS["numpy_vs_keras_max_abs_diff"])

RESULTS["eda"] = eda; RESULTS["best_config"] = cfg
json.dump(RESULTS, open(os.path.join(RESULT_DIR, "metrics.json"), "w"), ensure_ascii=False, indent=2)
pd.Series({k: v for k, v in RESULTS.items() if isinstance(v, float)}).round(4)
""")

md("""
## 10. (팀 작업) 브라우저에서 모은 자체 데이터로 다시 평가하기

웹 앱의 교수 대시보드(또는 `/api/export`)에서 내려받은 `browser_samples.csv` 를 `data/` 에 넣고 아래 셀을 실행합니다.
**이 장은 위의 1~9장을 실행하지 않아도 됩니다.** (맨 위의 저장소 clone 셀만 실행)

- 노트북에서 다시 학습한 모델이 아니라, `models/` 에 저장되어 **웹 앱이 실제로 쓰고 있는 모델과 임계값**을 평가합니다 (`scripts/eval_browser.py`, 앱과 같은 `Verifier` 사용).
- `/collect` 에서 모은 데이터(source=collect)만 사용합니다.
- 11회 이상 입력한 사람: 처음 10회로 등록 → 나머지로 본인 거부율(FRR). 다른 사람들의 입력 전부로 타인 통과율(FAR).
- 2009년 연구실 데이터로 학습한 모델이 2026년 브라우저 입력에서도 통하는지 확인하는 단계입니다. 결과가 나쁘면 임계값을 다시 정하거나, 자체 데이터를 학습에 섞어 재학습합니다.
- Docker 로 앱을 띄운 Mac 에서는 CSV 없이 바로 실행할 수도 있습니다:
  `docker compose run --rm -v "$PWD/scripts:/srv/scripts:ro" web python /srv/scripts/eval_browser.py`
""")
code("""
import os, sys, json
ROOT = os.path.abspath("..") if os.path.basename(os.getcwd()) == "notebooks" else os.getcwd()
for p in (ROOT, os.path.join(ROOT, "app"), os.path.join(ROOT, "scripts")):
    if p not in sys.path: sys.path.insert(0, p)
from inference import Verifier
from eval_browser import load_from_csv, evaluate, compare

BROWSER_CSV = os.path.join(ROOT, "data", "browser_samples.csv")
if os.path.exists(BROWSER_CSV):
    verifier = Verifier(os.path.join(ROOT, "models"))
    data, _ = load_from_csv(BROWSER_CSV)
    browser_results = evaluate(data, verifier, threshold=float(verifier.config["threshold"]))
    browser_compare = compare(data, verifier, threshold=float(verifier.config["threshold"]))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump({"eval": browser_results, "compare": browser_compare}, open(os.path.join(ROOT, "results", "browser_eval.json"), "w"), ensure_ascii=False, indent=2)
else:
    print("아직 data/browser_samples.csv 가 없습니다 (Colab 왼쪽 파일 탭에서 typeproctor/data/ 에 업로드한 뒤 다시 실행).")
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb["metadata"]["colab"] = {"provenance": []}
nbf.write(nb, "notebooks/01_train_colab.ipynb")
print("ok")
