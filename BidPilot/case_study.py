"""Background creation of owner-requested website drafts."""
import json
import logging
import os
import re
import time
from datetime import datetime

import db
import finished_jobs

SCHEMA = '''CREATE TABLE IF NOT EXISTS case_study_drafts (
 deal_id TEXT PRIMARY KEY, status TEXT NOT NULL, use_name INTEGER NOT NULL,
 slug TEXT, title TEXT, task_id TEXT, task_url TEXT, page_url TEXT, error TEXT,
 attempts INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL, updated_at REAL NOT NULL,
 next_attempt REAL NOT NULL DEFAULT 0, progress TEXT);'''
PROJECT = '9984193d-e3be-4479-a9d3-26ddb7afef18'
UNSAFE = re.compile(r'S\$|SGD|\$\s?\d|\b\d+(\.\d+)?\s*(h|hrs?|hours?)\b|\brates?\b|\bmargins?\b|\bminimum\b|\bbudgets?\b|\bhours?\b', re.I)


def enabled():
    return os.environ.get('HASHMETA_CASE_STUDY') == '1'


def request(conn, deal_id, use_name=False):
    if not conn.execute('SELECT 1 FROM closeouts WHERE deal_id=?', (deal_id,)).fetchone():
        raise ValueError('Finish the job first')
    now = db.now()
    with conn:
        conn.execute("INSERT OR IGNORE INTO case_study_drafts (deal_id,status,use_name,created_at,updated_at,next_attempt) VALUES (?,?,?,?,?,?)",
                     (deal_id, 'queued', int(bool(use_name)), now, now, now + 30))


def retry(conn, deal_id):
    with conn:
        conn.execute("UPDATE case_study_drafts SET status='queued',attempts=0,error=NULL,next_attempt=0,updated_at=? WHERE deal_id=? AND status='failed'", (db.now(), deal_id))


def _prices(conn, deal_id):
    rows = conn.execute('SELECT o.public_terms_json FROM options o JOIN evaluations e ON e.id=o.evaluation_id JOIN offers f ON f.id=e.offer_id WHERE f.deal_id=?', (deal_id,))
    out = set()
    def collect(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if 'price' in key and isinstance(item, (int, float)) and not isinstance(item, bool):
                    out.update((str(item), format(item, ',.2f'), format(item, '.2f'), format(item, ',g')))
                else:
                    collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)
    for row in rows:
        collect(json.loads(row[0]))
    return {p for p in out if p and float(p.replace(',', '')) > 0}


def safe_fact(label, value, prices, name='', use_name=False):
    text = str(value or '').strip()
    if not use_name and name:
        text = re.sub(re.escape(name), 'the business', text, flags=re.I)
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        if slug:
            text = re.sub(re.escape(slug), 'the-business', text, flags=re.I)
    if UNSAFE.search(text) or any(re.search(r'(?<!\d)' + re.escape(p) + r'(?!\d)', text) for p in prices):
        logging.info('Case study omitted unsafe fact: %s', label)
        return ''
    return text[:600]


def _slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')[:65] or 'business'


def build(conn, deal_id, use_name):
    import server
    deal = conn.execute('SELECT client FROM deals WHERE id=?', (deal_id,)).fetchone()
    name = deal['client'] or ''
    prices = _prices(conn, deal_id)
    facts = server.chat_brief_facts(conn, deal_id)
    chosen = []
    kind = ''
    for fact in facts:
        subject = fact['subject'].lower()
        if fact.get('status') == 'excluded':
            continue
        value = fact.get('value')
        if not isinstance(value, str):
            continue
        clean = safe_fact(subject, value, prices, name, use_name)
        if not clean:
            continue
        if any(x in subject for x in ('business.type', 'business_type', 'industry', 'business.description')):
            kind = clean
        if any(x in subject for x in ('purpose', 'audience', 'style', 'business.type', 'business_type', 'industry', 'business.description')):
            chosen.append(clean)
    for ref in server.deal_references(conn, deal_id):
        clean = safe_fact('reference note', ref.get('note'), prices, name, use_name)
        if clean:
            chosen.append(clean)
    business = safe_fact('business name', name, prices, name, True) if use_name else kind
    business = business or 'a local business'
    version_id = finished_jobs._booked_version(conn, deal_id)
    row = conn.execute('SELECT o.public_terms_json FROM confirmations c JOIN options o ON o.id=c.option_id WHERE c.version_id=? ORDER BY c.decided_at DESC LIMIT 1', (version_id,)).fetchone()
    terms = json.loads(row[0]) if row else {}
    for key in ('deliverables', 'format', 'aspect_ratio', 'aspect_ratios', 'caption_versions', 'captions'):
        if key in terms:
            clean = safe_fact(key, terms[key], prices, name, use_name)
            if clean:
                chosen.append(key.replace('_', ' ') + ': ' + clean)
    closeout = conn.execute('SELECT actuals_json FROM closeouts WHERE deal_id=?', (deal_id,)).fetchone()
    try:
        month = datetime.fromisoformat(json.loads(closeout[0])['end']).strftime('%B %Y')
        chosen.append('Finished: ' + month)
    except (TypeError, KeyError, ValueError):
        pass
    title = 'A video project for ' + business
    if not safe_fact('title', title, prices, name, use_name):
        title = 'A video project for a local business'
    base = _slug(business) + '-videos'
    prompt = ('Write in Alex’s first-person voice like /case-studies/a-cafe-launch and the site guidelines. '
        'Sections: The challenge, The approach, The result. Leave a clearly marked empty testimonial box for Alex to fill in. '
        'Never invent a quote, numbers or results. Do not mention financial or time details. '
        'Use images already in the site media library; do not add videos. End with a Request a quote button linking to /request-a-quote.\n'
        'Business: ' + business + '\nFacts: ' + '; '.join(chosen))
    return base, title[:120], prompt[:8000], prices, name


def tick(conn, client, now=None):
    now = now or time.time()
    row = conn.execute("SELECT * FROM case_study_drafts WHERE status IN ('queued','writing') AND next_attempt<=? ORDER BY updated_at LIMIT 1", (now,)).fetchone()
    if not row:
        return False
    ident = row['deal_id']
    try:
        project = os.environ.get('HASHMETA_PROJECT_ID', PROJECT)
        if row['status'] == 'queued':
            base, title, prompt, prices, name = build(conn, ident, bool(row['use_name']))
            pages = client.call('list_pages', {'projectId': project, 'limit': 100})['pages']
            used = {p.get('slug', '').strip('/') for p in pages}
            slug, suffix = 'case-studies/' + base, 2
            while slug in used:
                slug = 'case-studies/' + base + '-' + str(suffix)
                suffix += 1
            step2 = "Add a card linking to /%s titled '%s' with a one-line summary, in the same style as the existing card for /case-studies/a-cafe-launch. Change nothing else." % (slug, title)
            payload = {'projectId': project, 'subject': title, 'request': 'Create a draft case study and update the list.',
                'steps': [{'type': 'page', 'title': title, 'prompt': prompt, 'slug': slug, 'devMode': 'multi_role'},
                          {'type': 'page', 'title': 'Update Case studies list', 'prompt': step2, 'pageId': 5, 'slug': 'case-studies', 'devMode': 'default'}]}
            # Validate the entire outbound payload, not just individual facts.
            content = json.dumps(payload, ensure_ascii=False)
            if UNSAFE.search(content) or any(re.search(r'(?<!\d)' + re.escape(p) + r'(?!\d)', content) for p in prices):
                raise ValueError('Unsafe content in draft request')
            if not row['use_name'] and name and (name.lower() in content.lower() or _slug(name) in content.lower()):
                raise ValueError('Business name in anonymous request')
            task = client.call('create_task', payload)
            task_id = task.get('taskId') or task.get('id')
            if not task_id:
                raise ValueError('Missing task ID')
            with conn:
                conn.execute("UPDATE case_study_drafts SET status='writing',slug=?,title=?,task_id=?,attempts=0,created_at=?,updated_at=?,progress='Waiting to start' WHERE deal_id=?", (slug, title, task_id, now, now, ident))
        else:
            if now - row['created_at'] > 1800:
                raise TimeoutError('Hashmeta is taking too long')
            task = client.call('get_task', {'taskId': row['task_id']})
            status = task.get('status', '')
            steps = task.get('steps') or []
            progress = ('Waiting to start' if status == 'QUEUED' else
                        'Step 2 of 2: adding it to your Case studies list' if len(steps) > 1 and steps[1].get('status') in ('RUNNING', 'COMPLETED') else
                        'Step 1 of 2: writing the page')
            if status == 'COMPLETED':
                pages = client.call('list_pages', {'projectId': project, 'contentKeywords': row['slug'], 'limit': 100}).get('pages', [])
                page = next((p for p in pages if p.get('slug', '').strip('/') == row['slug']), {})
                if not page.get('url'):
                    raise ValueError('Draft page not found')
                with conn:
                    conn.execute("UPDATE case_study_drafts SET status='ready',page_url=?,task_url=?,error=NULL,updated_at=? WHERE deal_id=?", (page['url'], task.get('url') or task.get('taskUrl'), now, ident))
            elif status in ('FAILED', 'PARTIAL_SUCCEEDED'):
                with conn:
                    conn.execute("UPDATE case_study_drafts SET status='failed',error=?,updated_at=? WHERE deal_id=?", (next((str(s.get('error')) for s in steps if s.get('error')), 'Task failed'), now, ident))
            else:
                with conn:
                    conn.execute('UPDATE case_study_drafts SET progress=?,task_url=?,attempts=0,updated_at=? WHERE deal_id=?', (progress, task.get('url') or task.get('taskUrl'), now, ident))
    except Exception as exc:
        reason = type(exc).__name__ + ': ' + str(exc)[:160]
        logging.warning('Case study draft for %s failed: %s', ident, reason)
        attempts = row['attempts'] + 1
        failed = attempts >= 4 or isinstance(exc, TimeoutError)
        with conn:
            conn.execute('UPDATE case_study_drafts SET status=?,error=?,attempts=?,next_attempt=?,updated_at=? WHERE deal_id=?',
                ('failed' if failed else row['status'], 'Hashmeta is taking too long' if isinstance(exc, TimeoutError) else 'Could not reach Hashmeta (' + reason + ')', attempts, now + (60, 300, 900, 900)[min(attempts - 1, 3)], now, ident))
    return True


def worker(path, client, stop):
    while not stop.is_set():
        try:
            conn = db.connect(path)
            try:
                tick(conn, client)
            finally:
                conn.close()
        except Exception:
            logging.exception('Case study worker failed')
        stop.wait(30)
