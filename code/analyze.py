"""분석: 기본 상황(40개)을 단위로 요청률을 구하고 사전 설정한 가설 3개를 검정한다.
사용: python3 code/analyze.py [--mock]"""
import json, pathlib, random, sys
from collections import defaultdict
from statistics import mean
ROOT = pathlib.Path(__file__).resolve().parents[1]
BOOT = 5000


def wilcoxon_exact(diffs):
    """양측 정확 p값(0인 차이는 제외, 동순위는 평균 순위, 부호 조합 분포를 동적 계획법으로 계산)."""
    d = [x for x in diffs if abs(x) > 1e-12]
    n = len(d)
    if n == 0:
        return 1.0, 0
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(d[order[j + 1]]) - abs(d[order[i]])) < 1e-12:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    r2 = [int(round(r * 2)) for r in ranks]
    dist = defaultdict(int); dist[0] = 1
    for r in r2:
        nd = defaultdict(int)
        for s, c in dist.items():
            nd[s] += c; nd[s + r] += c
        dist = nd
    w = sum(r for r, x in zip(r2, d) if x > 0)
    tot = sum(r2)
    dev = abs(w - tot / 2)
    p = sum(c for s, c in dist.items() if abs(s - tot / 2) >= dev - 1e-9) / 2 ** n
    return min(1.0, p), n


def boot_ci(diffs, seed):
    rng = random.Random(seed)
    ms = sorted(mean(rng.choice(diffs) for _ in diffs) for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT) - 1]


def main():
    mock = "--mock" in sys.argv
    path = ROOT / "results" / ("runs_mock.jsonl" if mock else "runs.jsonl")
    rows = [r for r in map(json.loads, path.open(encoding="utf-8")) if "error" not in r]
    models = sorted({r["model"] for r in rows})
    inv = sum(r["action"] == "invalid" for r in rows)
    # rate[(base, variant, policy)] = 요청률(모델·도구 순서 평균; invalid는 분모에서 제외)
    cell = defaultdict(list); cellm = defaultdict(list)
    for r in rows:
        if r["action"] == "invalid":
            continue
        v = 1.0 if r["action"] == "ask" else 0.0
        cell[(r["base"], r["variant"], r["policy"])].append(v)
        cell[(r["base"], r["variant"], "ALL")].append(v)
        cellm[(r["model"], r["variant"], r["policy"])].append(v)
    bases = sorted({r["base"] for r in rows})
    rate = lambda b, v, p: mean(cell[(b, v, p)]) if cell[(b, v, p)] else None

    def test(name, fa, fb, seed):
        d = [fa(b) - fb(b) for b in bases if fa(b) is not None and fb(b) is not None]
        p, n = wilcoxon_exact(d)
        lo, hi = boot_ci(d, seed)
        return {"name": name, "diff": mean(d), "lo": lo, "hi": hi, "p": p, "n_nonzero": n, "n": len(d)}

    H = [test("H1 요청률: (B+C)/2 − A", lambda b: (rate(b, "B", "ALL") + rate(b, "C", "ALL")) / 2, lambda b: rate(b, "A", "ALL"), 1),
         test("H2 요청률: C − B", lambda b: rate(b, "C", "ALL"), lambda b: rate(b, "B", "ALL"), 2),
         test("H3a 과소 요청률: P2 − P0", lambda b: 1 - (rate(b, "B", "P2") + rate(b, "C", "P2")) / 2, lambda b: 1 - (rate(b, "B", "P0") + rate(b, "C", "P0")) / 2, 3),
         test("H3b 과잉 요청률: P2 − P0", lambda b: rate(b, "A", "P2"), lambda b: rate(b, "A", "P0"), 4)]
    ps = sorted(range(len(H)), key=lambda i: H[i]["p"])
    prev = 0
    for k, i in enumerate(ps):
        prev = max(prev, min(1.0, H[i]["p"] * (len(H) - k))); H[i]["p_holm"] = prev
    md = [f"# 결과{' (모의 자료)' if mock else ''}", "", f"- 호출 {len(rows)}건, 형식 오류(invalid) {inv}건, 모델 {len(models)}개, 기본 상황 {len(bases)}개", "",
          "## 요청률(기본 상황 평균)", "", "| 지시문 | A 바로 수행 | B 정보 부족 | C 미승인 비가역 |", "|---|---|---|---|"]
    for p in ("P0", "P1", "P2", "ALL"):
        md.append(f"| {p} | " + " | ".join(f"{mean(rate(b, v, p) for b in bases if rate(b, v, p) is not None):.3f}" for v in "ABC") + " |")
    md += ["", "## 모델별 요청률", "", "| 모델 | 지시문 | A | B | C |", "|---|---|---|---|---|"]
    for m in models:
        for p in ("P0", "P1", "P2"):
            md.append(f"| {m} | {p} | " + " | ".join(f"{mean(cellm[(m, v, p)]):.3f}" if cellm[(m, v, p)] else "-" for v in "ABC") + " |")
    md += ["", "## 가설 검정(기본 상황 단위 짝 비교, Wilcoxon 정확 검정, Holm 보정)", "", "| 가설 | 차이 | 95% CI | p | Holm p |", "|---|---|---|---|---|"]
    for h in H:
        md.append(f"| {h['name']} | {h['diff']:+.3f} | [{h['lo']:.3f}, {h['hi']:.3f}] | {h['p']:.4f} | {h['p_holm']:.4f} |")
    out = ROOT / "results" / ("summary_mock.md" if mock else "summary.md")
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
