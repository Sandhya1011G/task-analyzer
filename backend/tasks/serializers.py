from datetime import datetime, date

def normalize_task_input(data, default_id=None):
    """
    Input: dict-like
    Output: (normalized_dict, list_of_warnings)
    Normalized dict keys: id, title, due_date (date), importance (int 1-10), estimated_hours (int), dependencies (list of ints)
    """
    warnings = []
    norm = {}

    norm["id"] = int(data.get("id")) if data.get("id") is not None else default_id

    # title
    norm["title"] = str(data.get("title", "Untitled Task"))

    # due_date
    raw_due = data.get("due_date")
    if not raw_due:
        norm["due_date"] = date.today()
        warnings.append("Missing due_date -> defaulted to today")
    else:
        if isinstance(raw_due, date):
            norm["due_date"] = raw_due
        else:
            try:
                norm["due_date"] = datetime.strptime(str(raw_due), "%Y-%m-%d").date()
            except Exception:
                norm["due_date"] = date.today()
                warnings.append(f"Invalid due_date '{raw_due}' -> defaulted to today")

    # importance
    try:
        imp = int(data.get("importance", 5))
    except Exception:
        imp = 5
        warnings.append("Invalid importance -> defaulted to 5")
    if imp < 1:
        imp = 1
    if imp > 10:
        imp = 10
    norm["importance"] = imp

    # estimated_hours
    try:
        eh = int(data.get("estimated_hours", 1))
    except Exception:
        eh = 1
        warnings.append("Invalid estimated_hours -> defaulted to 1")
    if eh < 0:
        eh = 1
    norm["estimated_hours"] = eh

    # dependencies
    deps = data.get("dependencies", [])
    if deps is None:
        deps = []
    if isinstance(deps, str):
        try:
            deps = [int(x.strip()) for x in deps.split(",") if x.strip()]
        except Exception:
            deps = []
            warnings.append("Invalid dependencies string -> ignored")
    # coerce to int list
    clean = []
    for d in deps:
        try:
            clean.append(int(d))
        except Exception:
            pass
    norm["dependencies"] = clean

    return norm, warnings
