# -*- coding: utf-8 -*-
"""빠진 가상 EFEM(로봇 자리 없음·발산)을 새 조건으로 대체해 1,000건을 채움. 깊이 D 는 빠진 건 그대로, 나머지 조건만 다시 뽑음.
python src/fill_generic.py 0 2   (2개로 나눠 그중 0번)  → results/generic_fill0.jsonl, 다시 실행하면 이어서 함"""
import glob, json, os, sys, time
import gen_efem as G
sys.stdout.reconfigure(encoding="utf-8")

def have():
    fs = glob.glob(os.path.join(G.sim.HERE, "results", "elice_generic", "generic_*.jsonl")) + glob.glob(os.path.join(G.sim.HERE, "results", "generic_*.jsonl"))
    return {json.loads(l)["case"] for f in fs for l in open(f, encoding="utf-8") if l.strip()}

if __name__ == "__main__":
    k, n = int(sys.argv[1]), int(sys.argv[2]); old = G.lhs(1000, 0); h = have(); mis = [i for i in range(1000) if i not in h and i % n == k]
    out = os.path.join(G.sim.HERE, "results", f"generic_fill{k}.jsonl"); print("채울 건수", len(mis), flush=True)
    for i in mis:
        for a in range(1, 21):
            c = dict(G.lhs(1, 1000 * a + i)[0], D=old[i]["D"]); t = time.time()     # 시드 = 건 번호 + 시도 번호라 다시 돌려도 같은 조건
            try: r, info = G.run(c)
            except (FloatingPointError, RuntimeError) as e: print(time.strftime("%H:%M:%S"), i, "시도", a, "실패", str(e)[:50], flush=True); continue
            row = dict(case=i, inputs=c, geom=info, flow=r["flow"], particles=r["particles"], sec=round(time.time() - t, 1), refill_try=a)
            with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(time.strftime("%H:%M:%S"), i, "채움, 시도", a, f"D{c['D']:.2f} 수지 {r['flow']['mass_err_pct']}% {row['sec']}s", flush=True); break
        else: print(i, "20번 모두 실패", flush=True)
    print("끝", flush=True)
