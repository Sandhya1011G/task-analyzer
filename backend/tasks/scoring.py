from datetime import date
from collections import defaultdict

# Configurable weights
DEFAULT_WEIGHTS = {
    "urgency_overdue": 100,
    "urgency_very_soon": 50,   # <=3 days
    "urgency_soon": 20,        # <=7 days
    "importance_factor": 5,
    "quick_win_bonus": 10,     # estimated_hours < 2
    "dependency_blocker_bonus": 25,
    "cycle_penalty": 20
}

def detect_cycle(tasks):
    """
    tasks: list of dicts with 'id' and 'dependencies'
    Return: (has_cycle:bool, cycle_nodes:list)
    Simple DFS cycle detection on directed graph.
    """
    graph = defaultdict(list)
    ids = set()
    for t in tasks:
        tid = t.get("id")
        ids.add(tid)
        for d in t.get("dependencies", []):
            graph[tid].append(d)  # edge tid -> d (task depends on d)

    visited = {}
    cycle_nodes = set()

    def dfs(u):
        if visited.get(u) == -1:
            return True
        if visited.get(u) == 1:
            return False
        visited[u] = -1
        for v in graph.get(u, []):
            if v not in ids:
                # missing dependency (external) — skip
                continue
            if dfs(v):
                cycle_nodes.add(u)
                return True
        visited[u] = 1
        return False

    for n in list(ids):
        if visited.get(n) is None:
            if dfs(n):
                return True, list(cycle_nodes)
    return False, []

def calculate_scores(tasks_input, weights=None):
    """
    tasks_input: list of normalized task dicts (must include id, due_date (date), importance, estimated_hours, dependencies)
    returns: {'results': [task_with_score...], 'cycle_detected':bool, 'cycle_nodes': [...]}
    Each returned task includes keys: id, title, due_date (date), importance, estimated_hours, dependencies, score, breakdown, explanation
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS

    # dependents count: how many tasks depend on a given task (useful for blocker bonus)
    dependents_count = defaultdict(int)
    id_set = set(t["id"] for t in tasks_input)
    for t in tasks_input:
        for d in t.get("dependencies", []):
            if d in id_set:
                dependents_count[d] += 1

    has_cycle, cycle_nodes = detect_cycle(tasks_input)

    results = []
    today = date.today()
    for t in tasks_input:
        score = 0
        breakdown = []
        explanations = []

        due = t.get("due_date", today)
        try:
            days_until = (due - today).days
        except Exception:
            days_until = 0

        # Urgency
        if days_until < 0:
            score += weights["urgency_overdue"]
            breakdown.append(("overdue", weights["urgency_overdue"]))
            explanations.append(f"Overdue by {-days_until} day(s).")
        elif days_until <= 3:
            score += weights["urgency_very_soon"]
            breakdown.append(("very_soon", weights["urgency_very_soon"]))
            explanations.append(f"Due in {days_until} day(s) — very soon.")
        elif days_until <= 7:
            score += weights["urgency_soon"]
            breakdown.append(("soon", weights["urgency_soon"]))
            explanations.append(f"Due in {days_until} day(s) — soon.")
        else:
            # small baseline urgency: inversely proportional to days until due (max 7)
            baseline = max(0, 7 - min(days_until, 30))
            if baseline > 0:
                score += baseline
                breakdown.append(("baseline", baseline))
                explanations.append(f"Baseline urgency {baseline}.")

        # Importance
        imp = int(t.get("importance", 5))
        imp_score = imp * weights["importance_factor"]
        score += imp_score
        breakdown.append(("importance", imp_score))
        explanations.append(f"Importance {imp}/10 adds {imp_score} points.")

        # Effort / Quick-win
        est = int(t.get("estimated_hours", 1))
        if est < 2:
            score += weights["quick_win_bonus"]
            breakdown.append(("quick_win", weights["quick_win_bonus"]))
            explanations.append(f"Estimated {est}h — quick win bonus.")
        else:
            effort_penalty = max(0, est - 2)  # small penalty per hour above 2
            score -= effort_penalty
            if effort_penalty > 0:
                breakdown.append(("effort_penalty", -effort_penalty))
                explanations.append(f"Estimated {est}h — effort penalty {effort_penalty}.")

        # Dependency blocker bonus
        blocked = dependents_count.get(t["id"], 0)
        if blocked > 0:
            bonus = blocked * weights["dependency_blocker_bonus"]
            score += bonus
            breakdown.append(("blocker_bonus", bonus))
            explanations.append(f"Blocks {blocked} task(s) -> blocker bonus {bonus}.")

        # Cycle penalty
        if has_cycle and t["id"] in cycle_nodes:
            score -= weights["cycle_penalty"]
            breakdown.append(("cycle_penalty", -weights["cycle_penalty"]))
            explanations.append("Part of a dependency cycle — penalty applied.")

        results.append({
            "id": t["id"],
            "title": t.get("title"),
            "due_date": t.get("due_date"),
            "importance": imp,
            "estimated_hours": est,
            "dependencies": t.get("dependencies", []),
            "score": score,
            "breakdown": breakdown,
            "explanation": " ".join(explanations)
        })

    # sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return {"results": results, "cycle_detected": has_cycle, "cycle_nodes": cycle_nodes}
