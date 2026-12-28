"""CP-SAT model for Meridian Logistics night-shift brief, instance FG-F581D42F5F.

Encoded from the prose brief (the governing spec), not the stale data block:
  A  capacity: each line runs at most 4 jobs
  B  clearances: a job runs only on lines it is cleared for
  C  separations: listed job pairs never share a line
  D  tier precedence: tier(first) < tier(second), tier(Mk) = k
  E  "use at least four lines" is guidance only -> NOT encoded
  E2 line M1 runs exactly 3 jobs (equality)
  F  J18 barred from M6 -> WAIVED by Section G, so J18 keeps M2 and M6
Objective: minimise total running cost; target <= 35.
Solver: Google OR-Tools CP-SAT (ortools.sat.python.cp_model).
"""
from ortools.sat.python import cp_model

INSTANCE = "FG-F581D42F5F"
JOBS = [f"J{i}" for i in range(1, 19)]
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {m: int(m[1:]) for m in LINES}
COST = {
    "J1": [7, 10, 10, 12, 3, 9], "J2": [3, 7, 8, 11, 13, 10], "J3": [12, 12, 11, 8, 2, 1],
    "J4": [10, 13, 13, 10, 12, 1], "J5": [3, 7, 11, 7, 7, 12], "J6": [11, 13, 2, 13, 8, 8],
    "J7": [11, 1, 8, 12, 10, 9], "J8": [7, 8, 9, 12, 12, 1], "J9": [11, 1, 10, 7, 13, 12],
    "J10": [8, 3, 8, 8, 9, 12], "J11": [7, 8, 10, 12, 2, 12], "J12": [8, 11, 12, 3, 11, 9],
    "J13": [3, 11, 8, 13, 13, 10], "J14": [10, 8, 1, 11, 13, 9], "J15": [10, 12, 13, 10, 11, 1],
    "J16": [7, 10, 2, 10, 8, 11], "J17": [12, 12, 10, 2, 8, 9], "J18": [11, 8, 8, 11, 12, 1],
}
CLEARED = {
    "J1": ["M2", "M4", "M5", "M6"], "J2": ["M1", "M3", "M5", "M6"], "J3": ["M2", "M5", "M6"],
    "J4": ["M1", "M2", "M3", "M6"], "J5": ["M1", "M3", "M5"], "J6": ["M1", "M3", "M6"],
    "J7": ["M1", "M2"], "J8": ["M1", "M3", "M6"], "J9": ["M1", "M2", "M4"], "J10": ["M1", "M2"],
    "J11": ["M2", "M3", "M4", "M5"], "J12": ["M1", "M2", "M4"], "J13": ["M1", "M3", "M4"],
    "J14": ["M3", "M4"], "J15": ["M2", "M3", "M4", "M6"], "J16": ["M1", "M3", "M4", "M6"],
    "J17": ["M2", "M4"], "J18": ["M2", "M6"],  # Section F bar on M6 waived by Section G
}
SEPARATE = [("J15", "J17"), ("J15", "J9"), ("J16", "J2"), ("J10", "J4"), ("J5", "J7")]
HIGHER = [("J16", "J8"), ("J12", "J3"), ("J2", "J9"), ("J7", "J17")]  # first strictly higher priority
CAPACITY, EXACT = 4, {"M1": 3}


def solve():
    m = cp_model.CpModel()
    x = {(j, l): m.NewBoolVar(f"x_{j}_{l}") for j in JOBS for l in LINES}
    for j in JOBS:
        m.AddExactlyOne(x[j, l] for l in LINES)
        for l in LINES:
            if l not in CLEARED[j]:
                m.Add(x[j, l] == 0)
    for l in LINES:
        m.Add(sum(x[j, l] for j in JOBS) <= CAPACITY)
    for l, n in EXACT.items():
        m.Add(sum(x[j, l] for j in JOBS) == n)
    for a, b in SEPARATE:
        for l in LINES:
            m.AddBoolOr([x[a, l].Not(), x[b, l].Not()])
    tier = {j: sum(TIER[l] * x[j, l] for l in LINES) for j in JOBS}
    for a, b in HIGHER:
        m.Add(tier[a] < tier[b])
    cost = sum(COST[j][LINES.index(l)] * x[j, l] for j in JOBS for l in LINES)
    m.Minimize(cost)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = 60
    st = s.Solve(m)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), s.StatusName(st)
    assign = {j: next(l for l in LINES if s.Value(x[j, l])) for j in JOBS}
    return assign, int(s.ObjectiveValue()), s.StatusName(st)


def verify(assign):
    load = {l: sum(1 for j in JOBS if assign[j] == l) for l in LINES}
    assert all(assign[j] in CLEARED[j] for j in JOBS)
    assert all(v <= CAPACITY for v in load.values()) and load["M1"] == 3
    assert all(assign[a] != assign[b] for a, b in SEPARATE)
    assert all(TIER[assign[a]] < TIER[assign[b]] for a, b in HIGHER)
    return sum(COST[j][LINES.index(assign[j])] for j in JOBS)


if __name__ == "__main__":
    import json
    assign, obj, status = solve()
    assert verify(assign) == obj
    print(INSTANCE, status, obj)
    print(json.dumps({"assignment": assign, "objective": obj}))
