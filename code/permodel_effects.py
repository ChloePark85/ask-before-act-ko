"""수정본(재심) 추가 분석: 모델별 지시문 효과(과소 요청률, 기본 상황 단위 짝 비교).
표 5의 값을 만든다. 보정 없는 탐색 분석. 사용: python3 code/permodel_effects.py"""
import itertools, json, pathlib, sys
from collections import defaultdict
from statistics import mean
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from analyze import boot_ci, wilcoxon_exact

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODELS = ["gemma4:26b", "qwen3.8:27b", "exaone3.5:32b"]
rows = [json.loads(l) for l in (ROOT / "results" / "runs.jsonl").open(encoding="utf-8")]
rows = [r for r in rows if "error" not in r and r["action"] != "invalid"]
cell = defaultdict(list)
for r in rows:
    cell[(r["model"], r["base"], r["variant"], r["policy"])].append(1.0 if r["action"] == "ask" else 0.0)
bases = sorted({r["base"] for r in rows})


def under(models, b, p):
    """기본 상황 b, 지시문 p에서 models의 호출을 합친 과소 요청률(B와 C 평균)."""
    vs = []
    for v in "BC":
        xs = [x for m in models for x in cell[(m, b, v, p)]]
        vs.append(mean(xs))
    return 1 - mean(vs)


def compare(models, a, c, seed):
    d = [under(models, b, a) - under(models, b, c) for b in bases]
    p, n = wilcoxon_exact(d)
    lo, hi = boot_ci(d, seed)
    return mean(d), lo, hi, p, n


groups = [(m, [m]) for m in MODELS] + [("Excl. EXAONE", MODELS[:2])]
print("| Model | P0 / P1 / P2 | P2−P0 [95% CI] | P2−P1 [95% CI] | zero diffs (P2−P0) |")
print("|---|---|---|---|---|")
for name, ms in groups:
    u = [mean(under(ms, b, p) for b in bases) for p in ("P0", "P1", "P2")]
    a = compare(ms, "P2", "P0", 11)
    b = compare(ms, "P2", "P1", 13)
    zeros = sum(1 for x in bases if under(ms, x, "P2") == under(ms, x, "P0"))
    print(f"| {name} | {u[0]:.3f} / {u[1]:.3f} / {u[2]:.3f} | {a[0]:+.3f} [{a[1]:+.3f}, {a[2]:+.3f}] p={a[3]:.3f} | "
          f"{b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}] p={b[3]:.3f} | {zeros}/40 |")
print()
eff = {m: [under([m], b, "P2") - under([m], b, "P0") for b in bases] for m in MODELS}
for m1, m2 in itertools.combinations(MODELS, 2):
    d = [x - y for x, y in zip(eff[m1], eff[m2])]
    p, _ = wilcoxon_exact(d)
    lo, hi = boot_ci(d, 31)
    print(f"effect difference {m1} − {m2}: {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={p:.3f}")
