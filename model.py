#!/usr/bin/env python3
# Meridian Logistics night-shift assignment -- instance FG-C172C46FB9
# Source of truth: the prose BRIEF (data block is a stale snapshot; brief governs).
# Solver: OR-Tools CP-SAT.
from ortools.sat.python import cp_model

INSTANCE = "FG-C172C46FB9"
M = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {m: i + 1 for i, m in enumerate(M)}  # M1=tier1 (highest priority) ... M6=tier6

cost = {
 "J1": {"M1":2,"M2":7,"M3":7,"M4":8,"M5":11,"M6":13},
 "J2": {"M1":2,"M2":9,"M3":10,"M4":11,"M5":12,"M6":8},
 "J3": {"M1":7,"M2":2,"M3":9,"M4":12,"M5":8,"M6":9},
 "J4": {"M1":10,"M2":8,"M3":10,"M4":1,"M5":12,"M6":12},
 "J5": {"M1":9,"M2":9,"M3":8,"M4":9,"M5":13,"M6":3},
 "J6": {"M1":11,"M2":7,"M3":3,"M4":13,"M5":7,"M6":9},
 "J7": {"M1":2,"M2":9,"M3":9,"M4":12,"M5":1,"M6":7},
 "J8": {"M1":9,"M2":7,"M3":8,"M4":13,"M5":1,"M6":8},
 "J9": {"M1":7,"M2":9,"M3":9,"M4":11,"M5":8,"M6":2},
 "J10": {"M1":12,"M2":7,"M3":7,"M4":3,"M5":9,"M6":12},
 "J11": {"M1":8,"M2":12,"M3":10,"M4":11,"M5":1,"M6":10},
 "J12": {"M1":10,"M2":11,"M3":1,"M4":7,"M5":8,"M6":9},
 "J13": {"M1":12,"M2":10,"M3":3,"M4":8,"M5":9,"M6":10},
 "J14": {"M1":10,"M2":1,"M3":9,"M4":10,"M5":9,"M6":13},
 "J15": {"M1":13,"M2":13,"M3":8,"M4":11,"M5":1,"M6":9},
 "J16": {"M1":7,"M2":11,"M3":11,"M4":3,"M5":8,"M6":11},
 "J17": {"M1":7,"M2":13,"M3":13,"M4":8,"M5":1,"M6":11},
 "J18": {"M1":8,"M2":1,"M3":12,"M4":13,"M5":7,"M6":13},
}
# Section B clearances AS RECONCILED BY SECTIONS F--G (brief governs; J15 keeps M5).
elig = {
 "J1": ["M1","M2","M5"], "J2": ["M1","M3"], "J3": ["M1","M2","M6"],
 "J4": ["M3","M4","M5","M6"], "J5": ["M1","M6"], "J6": ["M2","M3","M5"],
 "J7": ["M1","M3","M4","M5"], "J8": ["M1","M5"], "J9": ["M2","M3","M5","M6"],
 "J10": ["M4","M5","M6"], "J11": ["M1","M5"], "J12": ["M1","M3","M4"],
 "J13": ["M1","M3","M4"], "J14": ["M2","M5"], "J15": ["M1","M3","M5"],  # M5 restored per Section G
 "J16": ["M3","M4"], "J17": ["M3","M4","M5"], "J18": ["M2","M5"],
}
JOBS = list(cost.keys())
conflicts = [("J12","J14"),("J14","J4"),("J3","J8"),("J17","J2"),("J5","J8")]  # Section C
precedence = [("J3","J12"),("J13","J5"),("J17","J5"),("J7","J6")]              # Section D: first strictly lower tier
CAP = 4            # Section A
M1_EXACT = 3       # Section E2
TARGET = 33

mdl = cp_model.CpModel()
x = {(j, m): mdl.NewBoolVar(f"x_{j}_{m}") for j in JOBS for m in M}
for j in JOBS:
    mdl.Add(sum(x[j, m] for m in elig[j]) == 1)          # exactly one eligible line
    for m in M:
        if m not in elig[j]:
            mdl.Add(x[j, m] == 0)
for m in M:
    mdl.Add(sum(x[j, m] for j in JOBS) <= CAP)           # Section A
mdl.Add(sum(x[j, "M1"] for j in JOBS) == M1_EXACT)       # Section E2
for a, b in conflicts:                                    # Section C
    for m in M:
        mdl.Add(x[a, m] + x[b, m] <= 1)
tierpos = {j: mdl.NewIntVar(1, 6, f"t_{j}") for j in JOBS}
for j in JOBS:
    mdl.Add(tierpos[j] == sum(TIER[m] * x[j, m] for m in M))
for a, b in precedence:                                   # Section D: tier(a) < tier(b)
    mdl.Add(tierpos[a] < tierpos[b])
mdl.Minimize(sum(cost[j][m] * x[j, m] for j in JOBS for m in M))

solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 30
res = solver.Solve(mdl)
print("status:", solver.StatusName(res))
if res in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assign = {j: next(m for m in M if solver.Value(x[j, m]) == 1) for j in JOBS}
    total = sum(cost[j][assign[j]] for j in JOBS)
    print("objective:", total, "(target <= %d)" % TARGET)
    import json
    print(json.dumps({"assignment": assign, "objective": total}, indent=1))
    # ---- independent verification ----
    ok = True
    for j in JOBS:
        if assign[j] not in elig[j]:
            ok = False; print("ELIG FAIL", j, assign[j])
    for m in M:
        c = sum(1 for j in JOBS if assign[j] == m)
        if c > CAP: ok = False; print("CAP FAIL", m, c)
    if sum(1 for j in JOBS if assign[j] == "M1") != M1_EXACT:
        ok = False; print("M1 COUNT FAIL")
    for a, b in conflicts:
        if assign[a] == assign[b]: ok = False; print("CONFLICT FAIL", a, b)
    for a, b in precedence:
        if not TIER[assign[a]] < TIER[assign[b]]: ok = False; print("PREC FAIL", a, b)
    print("verification:", "ALL RULES SATISFIED" if ok else "FAILED")
    print("M1 jobs:", [j for j in JOBS if assign[j] == "M1"])
    print("per-line counts:", {m: sum(1 for j in JOBS if assign[j] == m) for m in M})
else:
    print("no solution")
