"""Owner tool: add Mei Lim's Juniper Cafe deal, ready for review, from the saved run.

Replays the presenter brief through the same code a real client chat uses:
the quote chat (saved Gemini replies), the reference clip, Send my brief, and the
QwenWork brief and proposal answers saved by Demo mode. The BidPilot engine
prices it fresh against today's calendar. Nothing goes to Gemini or QwenWork.
"""
import json
import time

import conversation as chat
import instant_replies
import qwenwork_runtime
import studio_assistant


def _brief_text():
    return (chat.presenter_brief() + '\n\n[Reference at %.1f seconds] ' % chat.presenter_moment()
            + chat.presenter_note())


def missing_saved(c):
    """Which saved answers the replay needs and doesn't have."""
    text, at = _brief_text(), round(chat.presenter_moment(), 1)
    turns = [{'sender': 'buyer', 'body': text, 'references': [{'start': at}]}]
    split = qwenwork_runtime.split_enabled()
    need = {'the quote chat reply': instant_replies.chat_key(turns, None),
            'the clip reply': instant_replies.chat_key(turns, 'media'),
            "QwenWork's brief": instant_replies.key('brief', [text], split),
            "QwenWork's proposal": instant_replies.key('compose', [text], False)}
    if split:
        need["QwenWork's similar jobs"] = instant_replies.key('scoping', [text], True)
    instant_replies._ensure(c)
    return [name for name, k in need.items()
            if not c.execute('SELECT 1 FROM instant_replies WHERE key=?', (k,)).fetchone()]


def _run_job(c, kind, inquiry):
    row = c.execute("SELECT * FROM qwenwork_work WHERE inquiry_id=? AND kind=? AND status='queued' "
                    "ORDER BY created_at DESC LIMIT 1", (inquiry, kind)).fetchone()
    if not row:
        return False
    payload = json.loads(row['payload_json'])
    if kind == 'brief' and 'split' not in payload:
        payload['split'] = qwenwork_runtime.split_enabled()
    with c:
        claimed = c.execute("UPDATE qwenwork_work SET status='dispatching',payload_json=?,started_at=? "
                            "WHERE key=? AND status='queued'", (json.dumps(payload), time.time(), row['key'])).rowcount
    if not claimed:
        return False
    row = c.execute('SELECT * FROM qwenwork_work WHERE key=?', (row['key'],)).fetchone()
    answer = instant_replies.find(c, instant_replies.qwenwork_key(c, row))
    try:
        outcome = qwenwork_runtime.apply(c, row, answer)
    except Exception:
        c.rollback()
        with c:
            c.execute("UPDATE qwenwork_work SET status='blocked',error='saved_answer_rejected',finished_at=? WHERE key=?",
                      (time.time(), row['key']))
        raise ValueError('saved_answer_rejected')
    qwenwork_runtime._finish(c, row, payload, answer, outcome)
    return True


def seed(c, db_path, clip_path):
    missing = missing_saved(c)
    if missing:
        raise ValueError('Do one full Ctrl+. run first (brief, Send my brief, until the proposal is ready). '
                         'Not saved yet: ' + ', '.join(missing) + '.')
    if not clip_path:
        raise ValueError('The presenter clip is missing on this server.')
    token = instant_replies.FORCED.set(True)
    try:
        inquiry = chat.create_inquiry(c, {'text': '', 'request_id': chat.uid()}, provider='gemini')['inquiry_id']
        clip = chat.presenter_clip(c, inquiry, clip_path)
        at = round(chat.presenter_moment(), 1)
        chat.add_message(c, inquiry, {'text': _brief_text(), 'request_id': chat.uid(),
                                      'references': [{'asset_id': clip['asset_id'], 'start': at, 'end': at}]})
        studio_assistant.route(c, inquiry)
        if studio_assistant.respond(c, inquiry).get('assistant_status') != 'complete':
            raise ValueError('The saved quote chat reply no longer fits. Do one full Ctrl+. run again.')
        deadline = time.time() + 150
        while time.time() < deadline:
            run = c.execute('SELECT status FROM reference_runs WHERE id=?', (clip['analysis_id'],)).fetchone()
            if run and run['status'] in ('done', 'failed'):
                break
            if not chat.process_media_once(db_path):
                time.sleep(0.5)
        studio_assistant.route(c, inquiry)
        for _ in range(3):
            if not c.execute("SELECT 1 FROM media_notifications WHERE inquiry_id=? AND status IN ('queued','gemini')",
                             (inquiry,)).fetchone():
                break
            studio_assistant.respond(c, inquiry)
            studio_assistant.route(c, inquiry)
        ctx = chat.context(c, {'inquiry_id': inquiry})
        if chat.send_missing(ctx):
            raise ValueError('The saved chat left brief items missing: ' + ', '.join(chat.send_missing(ctx)) + '.')
        studio_assistant.submit_brief(c, inquiry, ctx['revision'], ctx['processed_sequence'])
        qwenwork_runtime._ensure_schema(c)
        qwenwork_runtime.discover(c)
        _run_job(c, 'brief', inquiry)
        _run_job(c, 'scoping', inquiry)
        _run_job(c, 'compose', inquiry)
        deal = c.execute('SELECT deal_id FROM inquiries WHERE id=?', (inquiry,)).fetchone()['deal_id']
        if not deal:
            raise ValueError('The saved QwenWork brief did not make a deal. Do one full Ctrl+. run again.')
        return {'deal_id': deal, 'inquiry_id': inquiry}
    finally:
        instant_replies.FORCED.reset(token)
