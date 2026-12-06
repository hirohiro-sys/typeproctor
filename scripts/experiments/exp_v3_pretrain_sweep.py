"""
시행착오 ③: MLP 사전학습 + batch-all 트리플렛의 margin·epoch 비교 — 실험 로그 5

탐색용 실험 스크립트 (결과: results/exp_v3_pretrain_sweep.json).
노트북(notebooks/01_train_colab.ipynb)의 데이터 준비·모델 정의 셀을 그대로 실행한 뒤, 추가 설정을 돌려 본다.
노트북과 같은 코드를 쓰기 위해 셀을 exec 하므로, 변수(g[...])는 노트북 안의 이름과 같다.
실행: 저장소 루트에서  python scripts/experiments/exp_v3_pretrain_sweep.py   (TensorFlow 필요, CPU 로 수십 분)
"""
# exp_v2_collapse.py 의 준비 부분(노트북 셀 실행 + 학습 함수 정의)을 재사용한다
exec(open('scripts/experiments/exp_v2_collapse.py').read().split("out = {}")[0])
out = {}
for margin in (0.2, 0.5):
    for epochs in (20, 40, 80):
        t0 = time.time()
        m, L = g['train_custom'](lossfn=g['batch_all_triplet_loss'](margin), epochs=epochs, lr=3e-4, init_from=g['mlp'])
        e = g['evaluate'](g['siamese_score_factory'](m, g['scaler']), g['VAL'], 10)[0]
        out[f"pretrain+batch_all_m{margin}_ep{epochs}"] = round(e, 4)
        print(margin, epochs, round(e, 4), round(time.time()-t0), flush=True)
json.dump(out, open('../results/exp_v3_pretrain_sweep.json', 'w'), indent=2)
