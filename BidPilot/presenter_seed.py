"""Owner tool: add Mei Lim's Juniper Cafe deal, ready for review, from the saved run.

Replays the presenter brief through the same code a real client chat uses:
the quote chat (saved Gemini replies), the reference clip, Send my brief, and the
QwenWork brief and proposal answers saved by Demo mode. The BidPilot engine
prices it fresh against today's calendar. Nothing goes to Gemini or QwenWork.

The chat follows the last real Ctrl+. run: the same client messages (including
any follow-up answers typed by hand), and the clip answered either on its own or
together with the first message, whichever that run saved.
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


def _template(c):
    """The latest real run of the presenter brief that reached a deal."""
    first = instant_replies.normalize(_brief_text())
    for inquiry in c.execute('SELECT id FROM inquiries WHERE deal_id IS NOT NULL ORDER BY created_at DESC LIMIT 200'):
        turns = c.execute("SELECT body,refs_json FROM inquiry_turns WHERE inquiry_id=? AND sender='buyer' ORDER BY seq",
                          (inquiry['id'],)).fetchall()
        if turns and instant_replies.normalize(turns[0]['body']) == first:
            return inquiry['id'], [(t['body'], [r.get('start', 0) for r in json.loads(t['refs_json'] or '[]')
                                                if isinstance(r, dict)]) for t in turns]
    return None, [(_brief_text(), [round(chat.presenter_moment(), 1)])]


def _script(c):
    return _template(c)[1]


def _backfill(c):
    """QwenWork's answers from the real run are kept on its jobs even when Demo
    mode didn't save them (a proposal page that arrived after Approve and send,
    or a run from before Demo mode). Save those so the replay can use them."""
    inquiry, script = _template(c)
    if not inquiry:
        return
    bodies = [body for body, _ in script]
    split = qwenwork_runtime.split_enabled()
    for kind in ('brief', 'scoping', 'compose'):
        k = instant_replies.key(kind, bodies, split)
        if _saved(c, k):
            continue
        row = c.execute("SELECT response_json FROM qwenwork_work WHERE inquiry_id=? AND kind=? AND response_json IS NOT NULL "
                        "AND status IN ('done','stale') ORDER BY finished_at DESC LIMIT 1", (inquiry, kind)).fetchone()
        if row:
            try:
                answer = json.loads(row['response_json'])
            except ValueError:
                continue
            if isinstance(answer, dict) and not answer.get('blocked'):
                instant_replies.save(c, kind, k, answer)


def _turns(script, upto):
    return [{'sender': 'buyer', 'body': body, 'references': [{'start': s} for s in starts]}
            for body, starts in script[:upto]]


def _saved(c, k):
    return bool(c.execute('SELECT 1 FROM instant_replies WHERE key=?', (k,)).fetchone())


def missing_saved(c, script=None):
    """Which saved answers the replay needs and doesn't have."""
    instant_replies._ensure(c)
    script = script or _script(c)
    missing = []
    clip_answered = False
    for i in range(1, len(script) + 1):
        turns = _turns(script, i)
        if _saved(c, instant_replies.chat_key(turns, 'media', True)):
            clip_answered = True
        elif not _saved(c, instant_replies.chat_key(turns, None)):
            missing.append('the quote chat reply to message %d' % i)
        if _saved(c, instant_replies.chat_key(turns, 'media')):
            clip_answered = True
    if not clip_answered:
        missing.append('the reply about the clip')
    bodies = [body for body, _ in script]
    split = qwenwork_runtime.split_enabled()
    if not _saved(c, instant_replies.key('brief', bodies, split)):
        missing.append("QwenWork's brief")
    if split and not _saved(c, instant_replies.key('scoping', bodies, True)):
        missing.append("QwenWork's similar jobs")
    if not _saved(c, instant_replies.key('compose', bodies, split)):
        missing.append("QwenWork's proposal")
    return missing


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
        if answer is None:
            raise ValueError('missing')
        outcome = qwenwork_runtime.apply(c, row, answer)
    except Exception:
        c.rollback()
        with c:
            c.execute("UPDATE qwenwork_work SET status='blocked',error='saved_answer_rejected',finished_at=? WHERE key=?",
                      (time.time(), row['key']))
        raise ValueError("QwenWork's saved " + kind + ' answer no longer fits. Do one full Ctrl+. run again.')
    qwenwork_runtime._finish(c, row, payload, answer, outcome)
    return True


def _read_clip(c, db_path, run_id):
    deadline = time.time() + 150
    while time.time() < deadline:
        run = c.execute('SELECT status FROM reference_runs WHERE id=?', (run_id,)).fetchone()
        if run and run['status'] in ('done', 'failed'):
            return run['status'] == 'done'
        if not chat.process_media_once(db_path):
            time.sleep(0.5)
    return False


def _clip_pending(c, inquiry):
    return bool(c.execute("SELECT 1 FROM media_notifications WHERE inquiry_id=? AND status IN ('queued','gemini')",
                          (inquiry,)).fetchone())


def _reply(c, inquiry):
    studio_assistant.route(c, inquiry)
    result = studio_assistant.respond(c, inquiry)
    if result.get('assistant_status') != 'complete':
        raise ValueError('A saved quote chat reply no longer fits. Do one full Ctrl+. run again.')


def seed(c, db_path, clip_path):
    instant_replies._ensure(c)
    qwenwork_runtime._ensure_schema(c)
    _backfill(c)
    script = _script(c)
    missing = missing_saved(c, script)
    if missing:
        raise ValueError('Do one full Ctrl+. run first (brief, Send my brief, until the proposal is ready). '
                         'Not saved yet: ' + ', '.join(missing) + '.')
    if not clip_path:
        raise ValueError('The presenter clip is missing on this server.')
    token = instant_replies.FORCED.set(True)
    try:
        inquiry = chat.create_inquiry(c, {'text': '', 'request_id': chat.uid()}, provider='gemini')['inquiry_id']
        clip = chat.presenter_clip(c, inquiry, clip_path)
        for i, (body, starts) in enumerate(script, 1):
            refs = [{'asset_id': clip['asset_id'], 'start': s, 'end': s} for s in starts]
            turns = _turns(script, i)
            if _saved(c, instant_replies.chat_key(turns, 'media', True)) and _clip_pending(c, inquiry) is False \
                    and not c.execute("SELECT 1 FROM reference_runs WHERE id=? AND status='done'", (clip['analysis_id'],)).fetchone():
                # The saved run answered this message and the clip together.
                _read_clip(c, db_path, clip['analysis_id'])
            chat.add_message(c, inquiry, {'text': body, 'request_id': chat.uid(), 'references': refs})
            _reply(c, inquiry)
            if _clip_pending(c, inquiry) and _saved(c, instant_replies.chat_key(turns, 'media')):
                _reply(c, inquiry)
        if not c.execute("SELECT 1 FROM reference_runs WHERE id=? AND status='done'", (clip['analysis_id'],)).fetchone():
            _read_clip(c, db_path, clip['analysis_id'])
        for _ in range(3):
            if not _clip_pending(c, inquiry):
                break
            _reply(c, inquiry)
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
