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

def train_embedder(lossfn, sc, epochs=30, lr=1e-3, dim=32, dropout=0.0, pretrained=None, seed=SEED):
    \"\"\"pretrained 에 MLP 분류기를 주면, 그 은닉층 위에 임베딩 층을 얹어 미세조정한다.\"\"\"
    keras.utils.set_random_seed(seed)
    if pretrained is None:
        m = build_embedder(dim, (128, 64), dropout)
    else:
        base = keras.models.clone_model(keras.Model(pretrained.inputs, pretrained.get_layer("hidden").output))
        base.set_weights(keras.Model(pretrained.inputs, pretrained.get_layer("hidden").output).get_weights())
        m = keras.Sequential([base, keras.layers.Dense(dim), keras.layers.UnitNormalization()])
    m.compile(keras.optimizers.Adam(lr), loss=lossfn)
    h = m.fit(pk_batches(TRAIN, sc, seed=seed), steps_per_epoch=100, epochs=epochs, verbose=0)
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
