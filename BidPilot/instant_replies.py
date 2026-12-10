"""Instant replies: replay the last real answer for a conversation seen before.

Every real answer from the quote chat (Gemini), the QwenWork agents (brief,
scoping, proposal page) and the proposal change chat is saved here, keyed by
what the client actually wrote. When the owner turns Instant replies on, the
same words get that saved answer straight away instead of waiting on the
network. Anything new still goes to the live services. Pricing never comes
from here: the BidPilot engine still prices every brief and change.

Saved answers go through the same checks as live ones. IDs that differ from run
to run (fact IDs, reference-clip observation IDs) are saved as stable
placeholders and resolved against the current conversation on replay.
"""
import hashlib
import json
import re
import time

SCHEMA = '''
CREATE TABLE IF NOT EXISTS instant_replies (key TEXT PRIMARY KEY, kind TEXT NOT NULL,
  answer_json TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS instant_reply_settings (id INTEGER PRIMARY KEY CHECK(id=1),
  enabled INTEGER NOT NULL DEFAULT 0, updated_at REAL);
'''
KEEP = 300  # newest saved answers kept
KINDS = {'chat': 'Quote chat', 'brief': 'QwenWork brief', 'scoping': 'QwenWork comparables',
         'compose': 'QwenWork proposal', 'change': 'Change chat'}
_UUID = re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.I)


def _ensure(c):
    # Plain statements, not executescript: that would commit a caller's open transaction.
    for statement in SCHEMA.split(';'):
        if statement.strip():
            c.execute(statement)


import contextvars

# Set while the owner's "Add Juniper Cafe deal" tool replays the saved run,
# so saved answers are used even when the Demo mode switch is off.
FORCED = contextvars.ContextVar('instant_replies_forced', default=False)


def enabled(c):
    if FORCED.get():
        return True
    try:
        _ensure(c)
        row = c.execute('SELECT enabled FROM instant_reply_settings WHERE id=1').fetchone()
    except Exception:
        return False
    return bool(row and row[0])


def set_enabled(c, on):
    _ensure(c)
    with c:
        c.execute('INSERT INTO instant_reply_settings(id,enabled,updated_at) VALUES (1,?,?) '
                  'ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled, updated_at=excluded.updated_at',
                  (1 if on else 0, time.time()))
    return status(c)


def status(c):
    _ensure(c)
    counts = {k: 0 for k in KINDS}
    for row in c.execute('SELECT kind, count(*) FROM instant_replies GROUP BY kind'):
        if row[0] in counts:
            counts[row[0]] = row[1]
    last = c.execute('SELECT max(created_at) FROM instant_replies').fetchone()[0]
    return {'enabled': enabled(c), 'saved': counts, 'last_saved_at': last}


def normalize(text):
    text = _UUID.sub('', str(text or ''))
    return ' '.join(text.casefold().split())


def key(kind, *parts):
    material = json.dumps([normalize(p) if isinstance(p, str) else p for p in parts],
                          sort_keys=True, ensure_ascii=False, default=str)
    return kind + ':' + hashlib.sha256(material.encode()).hexdigest()


def save(c, kind, k, answer):
    """Keep the latest real answer for this key. Never raises."""
    try:
        _ensure(c)
        with c:
            c.execute('INSERT OR REPLACE INTO instant_replies(key,kind,answer_json,created_at) VALUES (?,?,?,?)',
                      (k, kind, json.dumps(answer, ensure_ascii=False), time.time()))
            c.execute('DELETE FROM instant_replies WHERE key NOT IN '
                      '(SELECT key FROM instant_replies ORDER BY created_at DESC LIMIT ?)', (KEEP,))
    except Exception:
        try:
            c.rollback()
        except Exception:
            pass


def find(c, k):
    """The saved answer for this key, only while Instant replies is on."""
    if not enabled(c):
        return None
    row = c.execute('SELECT answer_json FROM instant_replies WHERE key=?', (k,)).fetchone()
    return json.loads(row[0]) if row else None


# -- quote chat ---------------------------------------------------------------

def chat_key(turns, media, new_turn=False):
    """What the client wrote so far (text and marked moments), plus whether this
    turn answers a reference-clip update, on its own or together with a new
    message (a clip that finished reading before the message was answered)."""
    buyer = [[t.get('body', ''), [round(float(r.get('start', 0) or 0), 1) for r in (t.get('references') or [])
                                  if isinstance(r, dict)]]
             for t in turns if t.get('sender') == 'buyer']
    if media and new_turn:
        return key('chat', buyer, 'message+media')
    return key('chat', buyer, 'media' if media else 'text')


def chat_portable(c, answer, media):
    """Swap run-specific IDs for placeholders before saving."""
    out = json.loads(json.dumps(answer))
    for fact in out.get('fact_changes') or []:
        if isinstance(fact, dict) and fact.get('supersedes'):
            fact['supersedes'] = '@subject'
    cues = []
    for cue in out.get('production_cues') or []:
        obs = c.execute('SELECT kind,start FROM reference_observations WHERE id=?',
                        (cue.get('observation_id'),)).fetchone()
        if not obs:
            return None
        cues.append(dict(cue, observation_id='@obs:%s:%.2f' % (obs['kind'], obs['start'])))
    if cues:
        out['production_cues'] = cues
    return out


def chat_resolve(c, inquiry, answer, media):
    """Placeholders back to this conversation's IDs, or None when they don't fit."""
    out = json.loads(json.dumps(answer))
    rows = c.execute('SELECT id,subject,supersedes FROM inquiry_facts WHERE inquiry_id=? ORDER BY rowid',
                     (inquiry,)).fetchall()
    gone = {r['supersedes'] for r in rows if r['supersedes']}
    live = {}
    for r in rows:
        if r['id'] not in gone:
            live[r['subject']] = r['id']
    for fact in out.get('fact_changes') or []:
        if isinstance(fact, dict) and fact.get('supersedes') == '@subject':
            if fact.get('subject') in live:
                fact['supersedes'] = live[fact['subject']]
            else:
                fact.pop('supersedes')
    cues = out.get('production_cues') or []
    for cue in cues:
        m = re.fullmatch(r'@obs:([a-z_]+):([0-9.]+)', str(cue.get('observation_id', '')))
        if not m or not media:
            return None
        obs = c.execute('SELECT id FROM reference_observations WHERE run_id=? AND kind=? AND abs(start-?)<0.06 '
                        'ORDER BY abs(start-?) LIMIT 1', (media, m[1], float(m[2]), float(m[2]))).fetchone()
        if not obs:
            return None
        cue['observation_id'] = obs['id']
    return out


# -- QwenWork agents ----------------------------------------------------------

def qwenwork_key(c, row):
    """A QwenWork job's key: its kind and every buyer message in the inquiry."""
    turns = c.execute("SELECT body FROM inquiry_turns WHERE inquiry_id=? AND sender='buyer' ORDER BY seq",
                      (row['inquiry_id'],)).fetchall()
    payload = json.loads(row['payload_json'] or '{}')
    return key(row['kind'], [t['body'] for t in turns], bool(payload.get('split')))


# -- change chat --------------------------------------------------------------

def change_key(base_terms, turns):
    return key('change', base_terms, [[t.get('sender'), t.get('text', '')] for t in turns])
