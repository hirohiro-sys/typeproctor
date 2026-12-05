# 시행착오 2단계: 트리플렛 학습 붕괴(collapse) 대응 실험
import nbformat, os, json, time
os.chdir('notebooks')
nb = nbformat.read('01_train_colab.ipynb', as_version=4)
g = {}
codes = [c.source for c in nb.cells if c.cell_type == 'code']
# 0: colab clone, 1: setup, 2: data, 3: eda stats ... run setup/data/split/baseline/mlp/siamese defs only
want = lambda s: any(k in s for k in ["import os, sys, json", "CSV = os.path.join", "eda = {}", "subjects = sorted", "POP_MAD", "scaler = Scaler.fit", "def batch_hard_triplet_loss"])
import matplotlib; matplotlib.use('Agg')
for s in codes:
    if want(s):
        exec(s.replace("plt.show()", ""), g)
exec("""
def batch_all_triplet_loss(margin):
    def loss(y_true, emb):
        y = tf.reshape(tf.cast(y_true, tf.int32), [-1])
        d = tf.sqrt(tf.maximum(tf.reduce_sum(tf.square(emb[:, None, :] - emb[None, :, :]), -1), 1e-12))
        same = tf.cast(tf.equal(y[:, None], y[None, :]), tf.float32)
        pos = same - tf.eye(tf.shape(y)[0])
        neg = 1.0 - same
        t = d[:, :, None] - d[:, None, :] + margin          # a,p,n
        mask = pos[:, :, None] * neg[:, None, :]
        t = tf.nn.relu(t) * mask
        n_pos = tf.reduce_sum(tf.cast(t > 1e-16, tf.float32))
        return tf.reduce_sum(t) / (n_pos + 1e-16)
    return loss

def train_custom(lossfn, epochs=60, lr=1e-3, dim=32, dropout=0.0, init_from=None):
    keras.utils.set_random_seed(SEED)
    if init_from is None:
        m = build_embedder(dim, (128, 64), dropout)
    else:
        base = keras.Model(init_from.inputs, init_from.get_layer('hidden').output)
        m = keras.Sequential([base, keras.layers.Dense(dim), keras.layers.UnitNormalization()])
    m.compile(keras.optimizers.Adam(lr), loss=lossfn)
    h = m.fit(pk_batches(TRAIN, scaler), steps_per_epoch=100, epochs=epochs, verbose=0)
    return m, h.history['loss']
""", g)
out = {}
def run(name, **kw):
    t0 = time.time()
    m, L = g['train_custom'](**kw)
    e_val = g['evaluate'](g['siamese_score_factory'](m, g['scaler']), g['VAL'], 10)[0]
    out[name] = {'val_eer_K10': round(e_val, 4), 'loss_first': round(L[0], 3), 'loss_last': round(L[-1], 3), 'sec': round(time.time() - t0)}
    print(name, out[name], flush=True)
    return m
run('A_batch_hard_100ep_m0.5', lossfn=g['batch_hard_triplet_loss'](0.5), epochs=100)
run('B_batch_all_60ep_m0.5', lossfn=g['batch_all_triplet_loss'](0.5), epochs=60)
run('B_batch_all_60ep_m0.2', lossfn=g['batch_all_triplet_loss'](0.2), epochs=60)
run('C_softmax_pretrain+batch_hard_m0.5', lossfn=g['batch_hard_triplet_loss'](0.5), epochs=40, lr=3e-4, init_from=g['mlp'])
run('C_softmax_pretrain+batch_all_m0.5', lossfn=g['batch_all_triplet_loss'](0.5), epochs=40, lr=3e-4, init_from=g['mlp'])
out['ref_mlp_hidden_val_K10'] = round(g['evaluate'](g['emb_score_factory'](g['hidden']), g['VAL'], 10)[0], 4)
out['ref_sm_val_K10'] = round(g['evaluate'](g['scaled_manhattan'], g['VAL'], 10)[0], 4)
print(out)
json.dump(out, open('../results/exp_v2_collapse.json', 'w'), indent=2)
