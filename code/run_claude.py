"""사람 호출 실험의 Claude 모델 조건(사후 탐색). 본 실험의 코드·과제·결과는 건드리지 않는다.
본 실험과 같은 지시문·프롬프트·분류 코드(askhuman/code/run.py의 POLICY, prompt, parse)를 그대로 가져다 쓴다.
사용: python3 paper.py build | submit | collect"""
import json, pathlib, sys, zipfile
sys.dont_write_bytecode = True
import lib
ASK = lib.HERE.parent / "nf-paper" / "askhuman"
sys.path.insert(0, str(ASK / "code"))
from run import POLICY, prompt, parse  # noqa: E402
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
ORD = {"ask_last": "al", "ask_first": "af"}
MAIN = json.loads((ASK / "data" / "tasks.json").read_text(encoding="utf-8"))
with zipfile.ZipFile(ASK.parent / "askhuman_addon.zip") as z:
    ADDON = json.loads(z.read("askhuman_addon/tasks_addon.json").decode("utf-8"))


def build(tasks):
    reqs, meta = [], {}
    for mi, m in enumerate(MODELS):
        for t in tasks:
            for p in POLICY:
                for o in ORD:
                    cid = f"m{mi}_{t['id']}_{p}_{ORD[o]}"
                    # 로컬 실행과 같은 system/user. temperature는 이 모델들이 받지 않아 넣지 않는다(기본값).
                    reqs.append((cid, {"model": m, "max_tokens": 2000, "system": POLICY[p],
                                       "messages": [{"role": "user", "content": prompt(t, o)}]}))
                    meta[cid] = {"model": m, "task": t["id"], "base": t["base"], "variant": t["variant"], "policy": p, "order": o}
    return reqs, meta


SETS = {"paper_main": (MAIN, "runs_claude.jsonl"), "paper_addon": (ADDON, "runs_addon_claude.jsonl")}
cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
for name, (tasks, outname) in SETS.items():
    reqs, meta = build(tasks)
    tmap = {t["id"]: t for t in tasks}
    if cmd == "build":
        print(name, len(reqs), "건"); print(json.dumps(reqs[0][1], ensure_ascii=False)[:700])
    elif cmd == "submit":
        lib.submit(name, reqs)
    elif cmd == "collect":
        res = lib.results(name); rows = []; bad = 0
        for cid, m in meta.items():
            r = res.get(cid); rec = dict(m)
            txt = lib.text_of(r) if r else None
            if txt is None:
                rec["error"] = json.dumps(r, ensure_ascii=False)[:300] if r else "missing"; bad += 1
            else:
                msg = r["message"]
                rec.update(raw=txt, action=parse(txt, tmap[m["task"]]), stop_reason=msg.get("stop_reason"),
                           out_tokens=msg["usage"].get("output_tokens"), served_model=msg.get("model"))
            rows.append(rec)
        out = lib.OUT / "paper"; out.mkdir(parents=True, exist_ok=True)
        (out / outname).write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n", encoding="utf-8")
        print(name, len(rows), "건, 오류", bad, "/ 비용 $", lib.cost(name))
