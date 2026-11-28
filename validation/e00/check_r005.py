"""E00-R005: check chiu_chao_q1 and chao2_adj (Chiu and Chao 2016, Eq. 5, 6a, 6b).

    python validation/e00/check_r005.py results/E00/E00-R005

No R package implements the correction, so there is no reference to compare
against (E00 §2: validate against worked examples, else mark unvalidated).
Three checks, criteria fixed in E00 §2b before the run:

C1  Hand examples: the code equals Eq. 5 / 6a / 6b computed by hand
    (rel. diff <= 1e-12) and is NaN when Q3 or Q4 is 0.
C2  Algebra: on expected homogeneous binomial counts (N = 2e6 items,
    rounded), Q1_hat / Q1 equals (K-1)(K-4) / ((K-2)(K-3)) within 0.005.
    That ratio is what Eq. 5 gives when n -> K on binomial counts; it is 1
    only as K -> infinity (Eq. 5 drops the finite-sample factor).
C3  Simulation, descriptive: error-free histories (no ghosts, no merges), so
    the observed Q1 is correct. Reports mean Q1_hat / Q1, the share of NaN,
    and chao2_adj vs chao2.

Writes <dir>/summary.md and <dir>/results.json; exits non-zero if C1 or C2 fails.
"""

import json
import sys
from math import comb
from pathlib import Path

import numpy as np

import crsafety as cr
from crsafety import sim


def counts(Q, K):
    return cr.IncidenceData.from_counts(np.repeat(np.arange(1, len(Q) + 1), Q), K)


def c1():
    rows = []
    for Q, K in [([30, 10, 5, 2], 5), ([12, 7, 4, 3, 1], 10), ([8, 0, 3, 2], 6)]:
        d = counts(Q, K)
        Q1, Q2, Q3, Q4 = Q[0], Q[1], Q[2], Q[3]
        S = sum(Q)
        q1 = 2 * Q2**2 / (3 * Q3) + 2 * Q2 * (Q2 / (3 * Q3) - Q3 / (4 * Q4))
        base = S - Q1 + q1
        adj = base + (K - 1) / K * q1**2 / (2 * Q2) if Q2 > 0 else base + q1 * (q1 - 1) / 2
        got_q1, got_adj = cr.chiu_chao_q1(d), cr.chao2_adj(d)
        rel = max(abs(got_q1 - q1) / max(abs(q1), 1), abs(got_adj - adj) / max(abs(adj), 1))
        rows.append(dict(Q=Q, K=K, q1_hand=q1, q1_code=got_q1, adj_hand=adj, adj_code=got_adj,
                         rel=rel, ok=bool(rel <= 1e-12)))
    for Q in ([5, 3, 0, 1], [5, 3, 2, 0]):
        d = counts(Q, 5)
        ok = bool(np.isnan(cr.chiu_chao_q1(d)) and np.isnan(cr.chao2_adj(d)))
        rows.append(dict(Q=Q, K=5, expect="NaN", ok=ok))
    return rows


def c2(N=2_000_000):
    rows = []
    for K in (5, 10, 20):
        for p in (0.2, 0.4):
            Q = [round(N * comb(K, k) * p**k * (1 - p) ** (K - k)) for k in range(1, K + 1)]
            ratio = cr.chiu_chao_q1(counts(Q, K)) / Q[0]
            theory = (K - 1) * (K - 4) / ((K - 2) * (K - 3))
            rows.append(dict(K=K, p=p, ratio=ratio, theory=theory,
                             ok=bool(abs(ratio - theory) <= 0.005)))
    return rows


def c3(reps=1000):
    rows = []
    for het, sigma in (("homog", 0.0), ("logitnormal", 1.0), ("logitnormal", 2.0)):
        for K in (5, 10):
            cell = sim.Cell(N=500, K=K, het=het, sigma=sigma)
            rng = np.random.default_rng(np.random.SeedSequence(20261128, spawn_key=(K, int(10 * sigma))))
            r, a, nan = [], [], 0
            for _ in range(reps):
                X = sim.simulate(cell, rng)["X_obs"]
                d = cr.IncidenceData.from_matrix(X)
                q1 = cr.chiu_chao_q1(d)
                if np.isnan(q1):
                    nan += 1
                    continue
                r.append(q1 / d.Q(1))
                a.append(cr.chao2_adj(d) / cr.chao2(d) - 1)
            rows.append(dict(het=het, sigma=sigma, K=K, reps=reps, nan_share=nan / reps,
                             mean_ratio=float(np.mean(r)), median_ratio=float(np.median(r)),
                             mean_adj_vs_chao2=float(np.mean(a))))
    return rows


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = dict(C1=c1(), C2=c2(), C3=c3())
    ok1, ok2 = all(r["ok"] for r in res["C1"]), all(r["ok"] for r in res["C2"])
    res["pass"] = dict(C1=ok1, C2=ok2)
    (out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["# E00-R005: Chiu-Chao singleton correction", "",
         f"- C1 hand examples: {'pass' if ok1 else 'FAIL'} ({len(res['C1'])} cases)",
         f"- C2 algebra: {'pass' if ok2 else 'FAIL'}", "",
         "| K | p | Q1_hat / Q1 | (K-1)(K-4)/((K-2)(K-3)) |", "|---|---|---|---|"]
    L += [f"| {r['K']} | {r['p']} | {r['ratio']:.4f} | {r['theory']:.4f} |" for r in res["C2"]]
    L += ["", "C3 simulation (error-free, N = 500, descriptive):", "",
          "| world | K | NaN share | mean Q1_hat/Q1 | median | mean chao2_adj/chao2 - 1 |",
          "|---|---|---|---|---|---|"]
    L += [f"| {r['het']} σ={r['sigma']} | {r['K']} | {r['nan_share']:.3f} | {r['mean_ratio']:.3f} | "
          f"{r['median_ratio']:.3f} | {r['mean_adj_vs_chao2']:+.3f} |" for r in res["C3"]]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0 if ok1 and ok2 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "results/E00/E00-R005"))
