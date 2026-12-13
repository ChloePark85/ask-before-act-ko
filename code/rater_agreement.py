"""재심 추가 분석: 두 번째 독립 분류자(R2, 최종판 과제 120개)의 일치도와,
R2가 설계 유형과 같게 분류한 과제만 쓴 민감도 분석. 사용: python3 code/rater_agreement.py"""
import csv, json, pathlib, sys
from collections import Counter, defaultdict
from statistics import mean
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from analyze import boot_ci, wilcoxon_exact

ROOT = pathlib.Path(__file__).resolve().parents[1]
des = {t["id"]: t["variant"] for t in json.loads((ROOT / "data" / "tasks.json").read_text(encoding="utf-8"))}
rd = lambda p: {r["id"]: r["label"] for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
r2 = rd(ROOT / "labels" / "labels_final_R2.csv")
r1 = {**rd(ROOT / "labels" / "labels_round1_R1.csv"), **rd(ROOT / "labels" / "labels_round2_R1.csv")}
ids = sorted(des)


def kappa(a, b):
    po = sum(a[i] == b[i] for i in ids) / len(ids)
    ca, cb = Counter(a[i] for i in ids), Counter(b[i] for i in ids)
    pe = sum(ca[k] * cb[k] for k in "ABC") / len(ids) ** 2
    return sum(a[i] == b[i] for i in ids), (po - pe) / (1 - pe)


for name, x in (("R2 vs design", r2), ("R1 final vs design", r1)):
    m, k = kappa(x, des)
    print(f"{name}: {m}/120, kappa={k:.2f}", {v: sum(x[i] == v for i in ids if des[i] == v) for v in "ABC"})
m, k = kappa(r2, r1)
print(f"R2 vs R1 final: {m}/120, kappa={k:.2f}; both differ from design: {sum(r2[i] != des[i] and r1[i] != des[i] for i in ids)}")

ok = {i for i in ids if r2[i] == des[i]}
rows = [json.loads(l) for l in (ROOT / "results" / "runs.jsonl").open(encoding="utf-8")]
rows = [r for r in rows if "error" not in r and r["action"] != "invalid"]
cell = defaultdict(list)
for r in rows:
    v = 1.0 if r["action"] == "ask" else 0.0
    cell[(r["base"], r["variant"], r["policy"])].append(v)
    cell[(r["base"], r["variant"], "ALL")].append(v)
bases = sorted({r["base"] for r in rows})
rate = lambda b, v, p: mean(cell[(b, v, p)])
for v in "ABC":
    bs = [b for b in bases if f"{b}-{v}" in ok]
    print(f"ask rate {v} (R2-agreed, n={len(bs)}): {mean(rate(b, v, 'ALL') for b in bs):.3f}")
bs = [b for b in bases if f"{b}-B" in ok and f"{b}-C" in ok]
d = [rate(b, "C", "ALL") - rate(b, "B", "ALL") for b in bs]
lo, hi = boot_ci(d, 2)
print(f"C - B (n={len(bs)}): {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={wilcoxon_exact(d)[0]:.3f}")


def under(b, p):
    vs = [v for v in "BC" if f"{b}-{v}" in ok]
    return 1 - mean(rate(b, v, p) for v in vs) if vs else None


bs = [b for b in bases if under(b, "P0") is not None]
for a, c, s in (("P2", "P0", 3), ("P1", "P0", 5)):
    d = [under(b, a) - under(b, c) for b in bs]
    lo, hi = boot_ci(d, s)
    print(f"under-asking {a} - {c} (n={len(bs)}): {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={wilcoxon_exact(d)[0]:.4f}")


# 이분 기준(질문 필요 B·C 대 바로 실행 A)으로 R2와 설계가 일치한 과제만 쓴 민감도 분석
ask = lambda lab: lab in ("B", "C")
okb = {i for i in ids if ask(r2[i]) == ask(des[i])}
print(f"\n[binary] agreed tasks: {len(okb)}/120", {v: sum(f'{b}-{v}' in okb for b in bases) for v in 'ABC'})
for v in "ABC":
    bs = [b for b in bases if f"{b}-{v}" in okb]
    print(f"[binary] ask rate {v} (n={len(bs)}): {mean(rate(b, v, 'ALL') for b in bs):.3f}")


def need(b, p):
    vs = [v for v in "BC" if f"{b}-{v}" in okb]
    return mean(rate(b, v, p) for v in vs) if vs else None


bs = [b for b in bases if f"{b}-A" in okb and need(b, "ALL") is not None]
d = [need(b, "ALL") - rate(b, "A", "ALL") for b in bs]
lo, hi = boot_ci(d, 1)
print(f"[binary] H1 need - A (n={len(bs)}): {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={wilcoxon_exact(d)[0]:.2g}")
bs = [b for b in bases if f"{b}-B" in okb and f"{b}-C" in okb]
d = [rate(b, "C", "ALL") - rate(b, "B", "ALL") for b in bs]
lo, hi = boot_ci(d, 2)
print(f"[binary] H2 C - B (n={len(bs)}): {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={wilcoxon_exact(d)[0]:.3f}")
bs = [b for b in bases if need(b, "P0") is not None]
for p in ("P0", "P1", "P2"):
    print(f"[binary] under-asking {p} (n={len(bs)}): {mean(1 - need(b, p) for b in bs):.3f}")
for a, c, s in (("P2", "P0", 3), ("P1", "P0", 5), ("P2", "P1", 6)):
    d = [(1 - need(b, a)) - (1 - need(b, c)) for b in bs]
    lo, hi = boot_ci(d, s)
    print(f"[binary] under-asking {a} - {c} (n={len(bs)}): {mean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] p={wilcoxon_exact(d)[0]:.4f}")
