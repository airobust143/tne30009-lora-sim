"""Two-round Delphi risk ranking for the LoRa linear mine network case study.

Procedure follows the unit's Delphi method (P. Branch, TNE30009 Lecture 8, 2025):
each threat is an anonymous one-page scenario with candidate countermeasures;
the team rates severity (impact) and likelihood on 1-5 scales, risk = L x I
(1-25), and rates each countermeasure's effectiveness (E) and relative cost
(C, 5 = cheapest), ranking countermeasures by E x C.

Six role-based panellists rate Likelihood (L) and Impact (I) on 1-5 scales.
Risk score = L x I per panellist; the group score is the median of these
products, so it can change between rounds while the L and I medians do not.
Consensus rule (as stated in Sec. III-C of the report):
  - the IQR of every L and every I rating is at most 1; dispersion measures
    such as the IQR are used in a fifth of reviewed Delphi studies (Schifano and
    Niederberger, Syst. Rev., 2025), and the threshold of 1 is the author's choice;
  - Kendall's W on the panellists' rankings is at least 0.7, defined as very
    strong agreement in a ranking Delphi (Gallagher et al., Sci. Rep., 2026).
Score IQRs are reported for information only; they are not a consensus test.
The ratings are illustrative (assumption AS7), not data from real experts.
"""
import json
import numpy as np

PANEL = ["E1 Emergency manager", "E2 OT/SCADA engineer", "E3 Security analyst",
         "E4 RF engineer", "E5 Mine-rescue leader", "E6 Compliance officer"]
RISKS = ["R1", "R2", "R3", "R4", "R5"]

# (L, I) per panellist, rows = risks, columns = panellists E1..E6
ROUND1 = {
    "R1": [(3, 5), (2, 5), (4, 5), (3, 4), (2, 5), (3, 4)],
    "R2": [(4, 5), (3, 5), (4, 5), (5, 5), (3, 5), (4, 4)],
    "R3": [(2, 4), (4, 5), (3, 4), (2, 3), (1, 4), (4, 4)],
    "R4": [(2, 4), (2, 3), (3, 4), (2, 4), (1, 4), (2, 3)],
    "R5": [(4, 2), (5, 2), (5, 3), (5, 2), (3, 1), (4, 3)],
}
# Round 2: panellists revise after anonymous feedback of medians and rationales
ROUND2 = {
    "R1": [(3, 5), (2, 5), (4, 5), (3, 5), (3, 5), (3, 4)],
    "R2": [(4, 5), (4, 5), (4, 5), (5, 5), (3, 5), (4, 4)],
    "R3": [(3, 4), (3, 5), (3, 4), (2, 4), (2, 4), (3, 4)],
    "R4": [(2, 4), (2, 4), (3, 4), (2, 4), (2, 4), (2, 3)],
    "R5": [(5, 2), (5, 2), (5, 2), (5, 2), (4, 2), (4, 2)],
}


# Countermeasure ratings (E, C) per panellist E1..E6, round 2 (Tables IV and V).
COUNTERMEASURES = {
    # Table IV: frame protection (P1, P2)
    "AES-128-CCM":        [(4, 4), (4, 4), (5, 4), (4, 3), (4, 4), (3, 5)],
    "Ascon-AEAD128":      [(4, 3), (4, 3), (5, 3), (4, 2), (4, 3), (3, 4)],
    "ECDSA P-256":        [(5, 2), (5, 2), (5, 1), (4, 2), (5, 2), (5, 3)],
    "AES-128-GCM":        [(2, 4), (2, 4), (1, 4), (2, 5), (3, 4), (2, 4)],
    "muTESLA":            [(2, 3), (2, 3), (2, 2), (1, 3), (2, 3), (3, 3)],
    "RF fingerprint":     [(2, 3), (2, 3), (2, 2), (3, 3), (2, 4), (1, 3)],
    # Table V: radio resilience (P5)
    "Fallback channels":  [(4, 4), (4, 4), (4, 3), (5, 4), (4, 4), (3, 5)],
    "VHF voice":          [(3, 5), (3, 5), (3, 5), (2, 5), (4, 5), (3, 4)],
    "Overlapping relays": [(4, 3), (4, 3), (4, 2), (4, 3), (5, 3), (3, 4)],
    "Higher SF":          [(2, 3), (2, 3), (2, 3), (1, 3), (2, 2), (3, 4)],
    "LR-FHSS":            [(3, 2), (3, 2), (3, 1), (4, 2), (3, 2), (2, 3)],
}


def iqr(x):
    q1, q3 = np.percentile(x, [25, 75])
    return float(q3 - q1)


def ranks_desc(values):
    """Rank 1 = highest value; ties get the average rank."""
    values = np.asarray(values, float)
    order = (-values).argsort(kind="stable")
    r = np.empty(len(values))
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def kendall_w(rank_matrix):
    """rank_matrix: m raters x n items. Includes the tie correction."""
    R = np.asarray(rank_matrix, float)
    m, n = R.shape
    Rj = R.sum(axis=0)
    S = ((Rj - Rj.mean()) ** 2).sum()
    T = 0.0
    for row in R:
        _, counts = np.unique(row, return_counts=True)
        T += ((counts ** 3) - counts).sum()
    return float(12 * S / (m ** 2 * (n ** 3 - n) - m * T))


def summarise(rnd):
    out = {}
    for r in RISKS:
        L = np.array([p[0] for p in rnd[r]])
        I = np.array([p[1] for p in rnd[r]])
        S = L * I
        out[r] = dict(L_med=float(np.median(L)), I_med=float(np.median(I)),
                      S_med=float(np.median(S)), S_iqr=iqr(S),
                      L_iqr=iqr(L), I_iqr=iqr(I), S_mean=float(S.mean()))
    # each panellist's own ranking of the five risks, by their own L x I
    scores = np.array([[rnd[r][e][0] * rnd[r][e][1] for r in RISKS]
                       for e in range(len(PANEL))])
    W = kendall_w([ranks_desc(row) for row in scores])
    return out, W


if __name__ == "__main__":
    res = {}
    for name, rnd in (("round1", ROUND1), ("round2", ROUND2)):
        s, W = summarise(rnd)
        ok_iqr = all(s[r]["L_iqr"] <= 1 and s[r]["I_iqr"] <= 1 for r in RISKS)
        consensus = bool(ok_iqr and W >= 0.7)
        res[name] = dict(stats=s, kendall_w=W, all_rating_iqr_le_1=bool(ok_iqr),
                         consensus=consensus)
        print(f"== {name}  Kendall's W = {W:.3f}  all L/I IQR <= 1: {ok_iqr}  "
              f"consensus: {consensus}")
        for r in RISKS:
            d = s[r]
            print(f"{r}: L={d['L_med']:.1f} (IQR {d['L_iqr']:.2f})  "
                  f"I={d['I_med']:.1f} (IQR {d['I_iqr']:.2f})  "
                  f"score med={d['S_med']:.1f} IQR={d['S_iqr']:.2f} mean={d['S_mean']:.2f}")
    final = res["round2"]["stats"]
    order = sorted(RISKS, key=lambda r: (-final[r]["S_med"], -final[r]["S_mean"]))
    res["final_rank"] = order
    print("Final ranking:", order)
    cm = {}
    print("== Countermeasures (median E x median C)")
    for name, ratings in COUNTERMEASURES.items():
        E = np.median([r[0] for r in ratings]); C = np.median([r[1] for r in ratings])
        cm[name] = dict(E_med=float(E), C_med=float(C), score=float(E * C))
        print(f"{name:20s} E={E:.0f} C={C:.0f} ExC={E*C:.0f}")
    res["countermeasures"] = cm
    with open("delphi_results.json", "w") as f:
        json.dump(res, f, indent=2)
