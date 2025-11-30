import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .serializers import normalize_task_input
from .scoring import calculate_scores
from datetime import date
from django.shortcuts import render

def home(request):
    return render(request, "index.html")


@csrf_exempt
def analyze_tasks(request):
    """
    POST: Accepts JSON list or {"tasks": [...]}.
    Returns JSON with scored tasks.
    """
    if request.method != "POST":
        return HttpResponseBadRequest(json.dumps({"error": "POST required"}), content_type="application/json")

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return HttpResponseBadRequest(json.dumps({"error": "Invalid JSON"}), content_type="application/json")

    raw_tasks = payload if isinstance(payload, list) else payload.get("tasks", [])
    normalized = []
    warnings = {}
    next_id = 1
    # Assign local ids if not provided
    for item in raw_tasks:
        norm, warns = normalize_task_input(item, default_id=next_id)
        if norm.get("id") is None:
            norm["id"] = next_id
        next_id += 1
        normalized.append(norm)
        if warns:
            warnings[norm["id"]] = warns

    scoring_result = calculate_scores(normalized)
    # convert date objects to ISO strings
    for r in scoring_result["results"]:
        if hasattr(r["due_date"], "isoformat"):
            r["due_date"] = r["due_date"].isoformat()

    return JsonResponse({
        "tasks": scoring_result["results"],
        "cycle_detected": scoring_result["cycle_detected"],
        "cycle_nodes": scoring_result["cycle_nodes"],
        "warnings": warnings
    }, safe=False)

@csrf_exempt
def suggest_tasks(request):
    """
    POST only: Accepts same payload as analyze. Optional JSON param 'limit' for top-N suggestions.
    Returns top N tasks with short explanation.
    """
    if request.method != "POST":
        return HttpResponseBadRequest(json.dumps({"error": "POST required"}), content_type="application/json")
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return HttpResponseBadRequest(json.dumps({"error": "Invalid JSON"}), content_type="application/json")

    raw_tasks = payload if isinstance(payload, list) else payload.get("tasks", [])
    limit = int(payload.get("limit", 3)) if isinstance(payload, dict) and payload.get("limit") else 3

    normalized = []
    next_id = 1
    for item in raw_tasks:
        norm, _ = normalize_task_input(item, default_id=next_id)
        if norm.get("id") is None:
            norm["id"] = next_id
        next_id += 1
        normalized.append(norm)

    scoring_result = calculate_scores(normalized)
    top = scoring_result["results"][:limit]
    # convert date to iso
    for r in top:
        if hasattr(r["due_date"], "isoformat"):
            r["due_date"] = r["due_date"].isoformat()

    suggestions = [{"id": t["id"], "title": t["title"], "score": t["score"], "explanation": t["explanation"]} for t in top]
    return JsonResponse({"suggestions": suggestions, "cycle_detected": scoring_result["cycle_detected"]})

def task_list(request):
    """
    Simple GET endpoint to return example tasks.
    """
    example_tasks = [
        {"id": 1, "title": "Example Task 1", "due_date": str(date.today()), "score": 0},
        {"id": 2, "title": "Example Task 2", "due_date": str(date.today()), "score": 0},
    ]
    return JsonResponse(example_tasks, safe=False)
