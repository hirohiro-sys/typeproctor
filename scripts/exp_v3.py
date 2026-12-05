# 시행착오 3단계: softmax 사전학습 + batch-all 트리플렛의 설정 비교
exec(open('scripts/exp_v2.py').read().split("out = {}")[0])
out = {}
for margin in (0.2, 0.5):
    for epochs in (20, 40, 80):
        t0 = time.time()
        m, L = g['train_custom'](lossfn=g['batch_all_triplet_loss'](margin), epochs=epochs, lr=3e-4, init_from=g['mlp'])
        e = g['evaluate'](g['siamese_score_factory'](m, g['scaler']), g['VAL'], 10)[0]
        out[f"pretrain+batch_all_m{margin}_ep{epochs}"] = round(e, 4)
        print(margin, epochs, round(e, 4), round(time.time()-t0), flush=True)
json.dump(out, open('../results/exp_v3_pretrain_sweep.json', 'w'), indent=2)
