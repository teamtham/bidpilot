"""Owner step: mark a booked job finished with the hours it really took.

The finished job is saved as a closeout (commerce.closeout), which makes it one
of Alex's past jobs. From the day after it finished, every similar brief uses
it for hours per video, the safety margin and the per-video price check
(estimating.evaluate adds matching closeouts automatically).
"""
import statistics
from datetime import date

import commerce
import core
import estimating


def _booked_version(conn, deal_id):
    row = conn.execute("SELECT id FROM proposal_versions WHERE deal_id=? AND status='confirmed'"
                       " ORDER BY version_no DESC LIMIT 1", (deal_id,)).fetchone()
    if not row:
        raise ValueError('Only a booked job can be marked finished.')
    return row['id']


def mark_finished(conn, data):
    deal_id = data.get('deal_id')
    hours = data.get('actual_hours')
    end = data.get('end') or date.today().isoformat()
    if not isinstance(deal_id, str) or not deal_id:
        raise ValueError('Choose a job.')
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or not 0 < hours <= 1000:
        raise ValueError('Enter the hours it took, between 0 and 1,000.')
    try:
        date.fromisoformat(end)
    except (TypeError, ValueError):
        raise ValueError('Enter the date it finished.')
    if date.fromisoformat(end) > date.today():
        raise ValueError('The finish date can’t be in the future.')
    version_id = _booked_version(conn, deal_id)
    try:
        commerce.closeout(conn, version_id, {'actual_hours': float(hours), 'actual_cost_sgd': 0, 'end': end,
                                             'notes': 'Marked finished on the dashboard', 'reliable': True})
    except ValueError as exc:
        raise ValueError({'already_closed_out': 'This job is already marked finished.',
                          'pending_change_order': 'Finish the open change order first.'}.get(str(exc), str(exc)))
    return summary(conn, deal_id)


def summary(conn, deal_id):
    """What the finished job teaches the engine, or None if it isn't finished."""
    try:
        row = conn.execute('SELECT id, actuals_json FROM closeouts WHERE deal_id=?', (deal_id,)).fetchone()
    except Exception:
        return None
    if not row:
        return None
    actuals = core.uj(row['actuals_json'])
    out = {'actual_hours': actuals['actual_hours'], 'end': actuals['end'], 'learns': False}
    history = estimating.get_history(conn)
    me = next((r for r in history if r.get('project_id') == 'closeout:' + row['id']), None)
    if not me:
        return out
    data = core.seed_data()
    effort = core.engine.numeric_table(data['effort_rules'], 'rule', 'hours')
    rules = core.engine.numeric_table(data['business_rules'], 'key', 'value')
    scope = {k: me[k] for k in ('format', 'production_mode', 'editing_level', 'scripting', 'graphics')}
    scope.update(shoot_days=int(me['shoot_days']), locations=int(me['locations']))
    if scope['format'] in estimating.PROMO_FAMILY:
        scope['format'] = 'product_promo'
        history = [dict(r, format='product_promo') if r.get('format') in estimating.PROMO_FAMILY else r
                   for r in history]
    try:
        used = core.engine.comparable_evidence(scope, [r['project_id'] for r in history], history, effort,
                                               rules['included_revision_rounds'])['used']
    except (KeyError, TypeError, ValueError):
        return out
    mine = next((u for u in used if u['project_id'] == me['project_id']), None)
    if not mine:
        return out
    others = [u['unit_hours'] for u in used if u is not mine]
    out.update(learns=True, videos=int(me['deliverables']), hours_per_video=round(mine['unit_hours'], 2),
               similar_jobs=len(used),
               typical_before=round(statistics.median(others), 2) if others else None,
               typical_now=round(statistics.median(u['unit_hours'] for u in used), 2))
    return out
