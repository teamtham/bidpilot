"""Owner's rate card: the prices and rules the engine actually prices from.

The CSVs in bidpilot-engine/data stay the untouched baseline. Values the owner
saves on the Production estimates page are stored here and laid over a copy of
that data whenever a brief is priced (see capacity.calendar_data), so a saved
change reaches new estimates while sent proposals keep their price.
"""
import copy
import math
import statistics

import db

RATE_ITEMS = (
    ("one_shoot_day", "Shoot day", "Planning plus one shoot day, once per job"),
    ("edit_only_setup", "Edit-only setup", "Once per job, when the client supplies footage"),
    ("promo_video", "Each finished video", "Per video. Your past jobs refine this, see below"),
    ("caption_version", "Captioned version", "Per captioned version"),
    ("extra_revision_round", "Extra revision round", "Per round beyond the included ones"),
    ("extra_location", "Extra location", "Per location beyond the first"),
    ("light_motion", "Light motion graphics", "Per video"),
    ("full_script", "Full script", "Once per job"),
)
RULE_ITEMS = (
    ("min_hourly_rate_sgd", "Minimum rate (S$ an hour)", "No price goes below hours x this rate", 1000),
    ("included_revision_rounds", "Revision rounds included", "In every package", 10),
    ("discount_limit_pct", "Most you will discount (%)", "Below your list price", 100),
    ("buffer_pct_3plus_comparables", "Time buffer, 3+ similar past jobs (%)", "Added to the hours", 100),
    ("buffer_pct_1to2_comparables", "Time buffer, 1 to 2 similar past jobs (%)", "Added to the hours", 100),
    ("buffer_pct_no_comparables", "Time buffer, no similar past jobs (%)", "Added to the hours", 100),
)
EFFORT_ITEMS = (
    ("baseline_hours_per_promo_video", "Editing per video", "Used until you have similar past jobs; then learned from them"),
    ("fixed_one_shoot_day", "Planning plus one shoot day", "Once per job with a shoot"),
    ("fixed_edit_only", "Planning, edit-only job", "Once per job, client supplies footage"),
    ("fixed_extra_shoot_day", "Each extra shoot day", "Per shoot day beyond the first"),
    ("caption_per_version", "Captioned version", "Per captioned version"),
    ("extra_revision_round", "Extra revision round", "Per round beyond the included ones"),
    ("extra_location", "Extra location", "Per location beyond the first"),
    ("light_motion_per_video", "Light motion graphics", "Per video"),
    ("full_script", "Full script", "Once per job"),
)
_LIMIT = dict((k, top) for k, _, _, top in RULE_ITEMS)
_SQL = ("CREATE TABLE IF NOT EXISTS rate_card_settings (kind TEXT NOT NULL, key TEXT NOT NULL,"
        " value REAL NOT NULL, updated_at REAL, PRIMARY KEY (kind, key))")


def _saved(conn):
    try:
        rows = conn.execute("SELECT kind, key, value FROM rate_card_settings").fetchall()
    except Exception:          # nothing saved yet
        return {}
    return {(r["kind"], r["key"]): r["value"] for r in rows}


def _fmt(value):
    value = float(value)
    return int(value) if value.is_integer() else value


def apply(conn, data):
    """Copy of engine data with the owner's saved rate card and rules laid over it."""
    saved = _saved(conn)
    if not saved:
        return data
    out = copy.deepcopy(data)
    for row in out.get("rate_card", []):
        if ("rate", row["item"]) in saved:
            row["price_sgd"] = str(_fmt(saved[("rate", row["item"])]))
    for row in out.get("effort_rules", []):
        if ("effort", row["rule"]) in saved and row["hours"] != "manual":
            row["hours"] = str(_fmt(saved[("effort", row["rule"])]))
    for row in out.get("business_rules", []):
        if ("rule", row["key"]) in saved:
            row["value"] = str(_fmt(saved[("rule", row["key"])]))
    return out


def learned_video_price(conn, data):
    """What past jobs currently put one standard promo video at (as the engine
    computes it for a one-shoot-day, one-location promo), or None."""
    import core
    import estimating
    offer = {"format": "product_promo", "production_mode": "one_shoot_day", "shoot_days": 1,
             "locations": 1, "scripting": "light", "editing_level": "standard",
             "graphics": "basic_titles", "revision_rounds": 2}
    try:
        bench = estimating.history_benchmark(offer, estimating.get_history(conn), db_today())
        if bench is None:
            return None
        prices = core.engine.numeric_table(data["rate_card"], "item", "price_sgd")
        effort = core.engine.numeric_table(data["effort_rules"], "rule", "hours")
        rules = core.engine.numeric_table(data["business_rules"], "key", "value")
        per = []
        for s in bench["samples"]:
            scope = {k: int(s["scope"][k]) for k in ("shoot_days", "deliverables", "caption_versions",
                                                     "revision_rounds", "locations")}
            scope.update(graphics=s["scope"]["graphics"], scripting=s["scope"]["scripting"])
            extra = sum(x["price_sgd"] for x in core.engine.addons(
                scope, effort, prices, rules["included_revision_rounds"]).values())
            per.append((s["price_sgd"] - prices["one_shoot_day"] - extra) / s["deliverables"])
        if any(x <= 0 for x in per):
            return None
        return {"price_sgd": round(statistics.median(per), 2), "jobs": len(per)}
    except Exception:
        return None


def db_today():
    from datetime import date
    return date.today().isoformat()


def view(conn):
    import core
    base = core.seed_data()
    data = apply(conn, base)
    saved = _saved(conn)
    base_rates = {r["item"]: float(r["price_sgd"]) for r in base["rate_card"]}
    now_rates = {r["item"]: float(r["price_sgd"]) for r in data["rate_card"]}
    base_rules = {r["key"]: float(r["value"]) for r in base["business_rules"]}
    now_rules = {r["key"]: float(r["value"]) for r in data["business_rules"]}
    base_effort = core.engine.numeric_table(base["effort_rules"], "rule", "hours")
    now_effort = core.engine.numeric_table(data["effort_rules"], "rule", "hours")
    return {
        "rates": [{"id": k, "name": n, "unit": u, "price_sgd": _fmt(now_rates[k]),
                   "default_sgd": _fmt(base_rates[k])} for k, n, u in RATE_ITEMS if k in now_rates],
        "rules": [{"id": k, "name": n, "unit": u, "value": _fmt(now_rules[k]), "default": _fmt(base_rules[k])}
                  for k, n, u, _ in RULE_ITEMS if k in now_rules],
        "hours": [{"id": k, "name": n, "unit": u, "value": _fmt(now_effort[k]), "default": _fmt(base_effort[k])}
                  for k, n, u in EFFORT_ITEMS if k in now_effort],
        "learned_video": learned_video_price(conn, data),
        "customised": bool(saved),
    }


def _number(value, label, upper):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
            or value < 0 or value > upper:
        raise ValueError(f"Enter {label} between 0 and {upper:g}.")
    return float(value)


def save(conn, data):
    """Owner-only. Store rate card prices, starting hours and rules; new estimates use them."""
    rates, rules, hours = data.get("rates"), data.get("rules"), data.get("hours", {})
    if not isinstance(rates, dict) or not isinstance(rules, dict) or not isinstance(hours, dict):
        raise ValueError("Nothing to save.")
    if set(hours) - {k for k, _, _ in EFFORT_ITEMS}:
        raise ValueError("Unknown rate card line.")
    known_rates = {k for k, _, _ in RATE_ITEMS}
    if set(rates) - known_rates or set(rules) - set(_LIMIT):
        raise ValueError("Unknown rate card line.")
    rows = []
    for key, value in rates.items():
        rows.append(("rate", key, _number(value, "a price", 100000)))
    for key, value in hours.items():
        number = _number(value, "hours", 200)
        if key == "baseline_hours_per_promo_video" and number <= 0:
            raise ValueError("Enter editing hours per video above 0.")
        rows.append(("effort", key, number))
    for key, value in rules.items():
        top = _LIMIT[key]
        number = _number(value, "a value", top)
        if key == "min_hourly_rate_sgd" and number <= 0:
            raise ValueError("Enter a minimum rate above 0.")
        if key == "included_revision_rounds" and not number.is_integer():
            raise ValueError("Enter a whole number of revision rounds.")
        rows.append(("rule", key, number))
    conn.execute(_SQL)
    now = db.now()
    for kind, key, value in rows:
        conn.execute("INSERT INTO rate_card_settings VALUES (?,?,?,?) ON CONFLICT(kind, key) DO UPDATE SET"
                     " value=excluded.value, updated_at=excluded.updated_at", (kind, key, value, now))
    conn.commit()
    return view(conn)
