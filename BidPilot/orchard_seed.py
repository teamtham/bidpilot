"""Owner step: add a booked Orchard Fitness job, ready for "Mark finished".

It goes through the normal path (engine estimate, outbound check, approval,
client acceptance, booking), dated in late November so its hours sit in past
calendar weeks. Its scope (three promo videos with no script) is a different
kind of job from a scripted promo, so marking it finished never changes the
past jobs, hours or price used for those briefs. Approval here never emails.
"""
import json

import core

SOURCE, SOURCE_ID = "site", "orchard-fitness-booked"
CLIENT = "Orchard Fitness"
RAW = ("Three short promo videos of our spin, HIIT and yoga classes, shot in one day at our"
       " Orchard Road studio. No script, our instructors just teach. Done by 4 Dec.")
REQUEST = {
    "as_of": "2026-11-23", "comparable_ids": [],
    "offer": {"client": CLIENT, "format": "product_promo", "production_mode": "one_shoot_day",
              "shoot_days": 1, "locations": 1, "interviewees": 0, "scripting": "none",
              "deliverables": 3, "editing_level": "standard", "graphics": "basic_titles",
              "revision_rounds": 2, "caption_versions": 0, "deadline": "2026-12-04",
              "budget_sgd": 2550, "direct_costs_sgd": 0},
}


def seed(conn):
    row = conn.execute("SELECT id FROM deals WHERE source=? AND source_id=?", (SOURCE, SOURCE_ID)).fetchone()
    if row:
        raise ValueError("The booked Orchard Fitness job is already on your deals list.")
    deal_id, offer_id, _ = core.claim_or_resume(conn, SOURCE, SOURCE_ID, CLIENT, RAW,
                                                json.loads(json.dumps(REQUEST)))
    conn.commit()
    _, version_id = core.evaluate(conn, deal_id, offer_id)
    outcome = core.check_draft(conn, version_id)
    if not outcome["passed"]:
        raise ValueError("The Orchard Fitness proposal did not pass its check.")
    approved = core.approve(conn, version_id)            # never sends email
    if not approved["ok"]:
        raise ValueError("The Orchard Fitness proposal could not be approved.")
    version = conn.execute("SELECT * FROM proposal_versions WHERE id=?", (version_id,)).fetchone()
    option_id = core.options_of(conn, version)[0]["id"]
    accepted = core.client_accept(conn, approved["token"], option_id)
    if not accepted.get("ok"):
        raise ValueError("The Orchard Fitness option could not be accepted.")
    booked = core.confirm_booking(conn, version_id)
    if not booked.get("ok"):
        raise ValueError("The Orchard Fitness job could not be booked.")
    return {"deal_id": deal_id}
