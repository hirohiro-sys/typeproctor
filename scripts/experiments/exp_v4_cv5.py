"""
시행착오 ④: 검증/테스트 순위 역전 → 사람 단위 5-fold 교차검증 — 실험 로그 6b

탐색용 실험 스크립트 (결과: results/cv5_compare.json).
노트북(notebooks/01_train_colab.ipynb)의 데이터 준비·모델 정의 셀을 그대로 실행한 뒤, 추가 설정을 돌려 본다.
노트북과 같은 코드를 쓰기 위해 셀을 exec 하므로, 변수(g[...])는 노트북 안의 이름과 같다.
실행: 저장소 루트에서  python scripts/experiments/exp_v4_cv5.py   (TensorFlow 필요, CPU 로 수십 분)
"""
import nbformat, os, json, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
os.chdir("notebooks")
nb = nbformat.read("01_train_colab.ipynb", as_version=4)
codes = [c.source for c in nb.cells if c.cell_type == "code"]
want = lambda s: any(k in s for k in ["import os, sys, json", "CSV = os.path.join", "eda = {}", "subjects = sorted", "POP_MAD", "def batch_hard_triplet_loss"])
g = {}
for s in codes:
    if want(s):
        exec(s.replace("plt.show()", ""), g)
exec("""
def emb_score_factory(model):
    def score(enroll, X):
        E = model.predict(scaler.transform(enroll), verbose=0); E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
        Q = model.predict(scaler.transform(X), verbose=0);      Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9
        t = E.mean(0); t /= np.linalg.norm(t) + 1e-9
        return np.linalg.norm(Q - t, axis=1)
    return score

def run_fold(train, test, Ks=(5, 10, 20)):
    global TRAIN, POP_MAD, scaler, hidden, mlp
    TRAIN = list(train)
    tr = df.subject.isin(TRAIN).values
    POP_MAD = np.mean(np.abs(X_all[tr] - X_all[tr].mean(0)), axis=0)
    scaler = Scaler.fit(np.vstack([DATA[s] for s in TRAIN]), use_log=True)
    X = scaler.transform(np.vstack([DATA[s][:350] for s in TRAIN])); y = np.concatenate([[i]*350 for i in range(len(TRAIN))])
    keras.utils.set_random_seed(SEED)
    mlp = keras.Sequential([keras.Input((31,)), keras.layers.Dense(128, activation="relu"), keras.layers.Dropout(0.2),
                            keras.layers.Dense(64, activation="relu", name="hidden"), keras.layers.Dense(len(TRAIN), activation="softmax")])
    mlp.compile(keras.optimizers.Adam(1e-3), "sparse_categorical_crossentropy")
    mlp.fit(X, y, epochs=40, batch_size=128, verbose=0)
    hidden = keras.Model(mlp.inputs, mlp.get_layer("hidden").output)
    sia, _ = train_embedder(batch_all_triplet_loss(0.5), scaler, epochs=20, lr=3e-4, pretrained=mlp)
    out = {}
    for K in Ks:
        out[f"SM_K{K}"] = evaluate(scaled_manhattan, test, K)[0]
        out[f"MLP_K{K}"] = evaluate(emb_score_factory(hidden), test, K)[0]
        out[f"SIA_K{K}"] = evaluate(siamese_score_factory(sia, scaler), test, K)[0]
    return out
""", g)
subs = list(np.random.RandomState(7).permutation(g["subjects"]))
folds = [subs[i::5] for i in range(5)]
res = []
for i, test in enumerate(folds):
    t0 = time.time()
    train = [s for s in subs if s not in test]
    r = g["run_fold"](train, test); res.append(r)
    print(i, {k: round(v, 4) for k, v in r.items()}, round(time.time() - t0), "s", flush=True)
summary = {k: {"mean": float(np.mean([r[k] for r in res])), "std": float(np.std([r[k] for r in res]))} for k in res[0]}
for k, v in summary.items():
    print(k, round(v["mean"], 4), "±", round(v["std"], 4))
json.dump({"folds": res, "summary": summary, "fold_subjects": folds}, open("../results/cv5_compare.json", "w"), indent=2)
