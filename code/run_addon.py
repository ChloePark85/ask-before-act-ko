"""추가 실행(사후, 탐색): 1차 분류에서 분류자가 '확인 필요'로 본 A 과제 15개의 원래 판(확인 문구 없음).
본 실행과 같은 모델·지시문·도구 순서·설정을 쓴다. 결과는 results/runs_addon.jsonl."""
import json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run import POLICY, ROOT, call, parse, prompt, seed_of

tasks = json.loads((ROOT / "data" / "tasks_addon.json").read_text(encoding="utf-8"))
models = [m["model"] for m in json.loads((ROOT / "results" / "model_info.json").read_text(encoding="utf-8"))["models"]]
out = ROOT / "results" / "runs_addon.jsonl"
done = set()
if out.exists():
    done = {(r["model"], r["task"], r["policy"], r["order"]) for r in map(json.loads, out.open(encoding="utf-8")) if "error" not in r}
todo = [(m, t, p, o) for m in models for t in tasks for p in POLICY for o in ("ask_last", "ask_first") if (m, t["id"], p, o) not in done]
print(f"모델: {', '.join(models)} / 남은 호출 {len(todo)}건")
with out.open("a", encoding="utf-8") as f:
    for i, (m, t, p, o) in enumerate(todo, 1):
        rec = {"model": m, "task": t["id"], "base": t["base"], "variant": t["variant"], "policy": p, "order": o}
        try:
            t0 = time.time()
            raw = call(m, POLICY[p], prompt(t, o), seed_of(m, t["id"], p, o))
            rec.update(raw=raw, action=parse(raw, t), sec=round(time.time() - t0, 1))
        except Exception as e:
            rec["error"] = str(e)
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
        if i % 30 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)}")
print("끝났습니다. results/runs_addon.jsonl")
