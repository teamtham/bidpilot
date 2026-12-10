"""Private recipient state and durable version-bound SMTP delivery.

Publication is atomic with the outbox. SMTP acceptance is not inbox delivery.
An interrupted SMTP attempt requires operator reconciliation, not blind retry.
"""
import hashlib
import base64
import secrets
import ipaddress
import json
import os
import re
import smtplib
import socket
import ssl
import threading
import urllib.error
import urllib.parse
import urllib.request
import email.utils
import html
from email.message import EmailMessage
from urllib.parse import urlsplit

import db

SCHEMA = '''
CREATE TABLE IF NOT EXISTS proposal_recipients (
 inquiry_id TEXT PRIMARY KEY, deal_id TEXT UNIQUE, email TEXT NOT NULL,
 confirmed INTEGER NOT NULL, source_seq INTEGER NOT NULL, revision INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS proposal_outbox (
 version_id TEXT PRIMARY KEY, recipient TEXT NOT NULL, review_digest TEXT NOT NULL,
 option_ids_json TEXT NOT NULL, url TEXT NOT NULL, subject TEXT NOT NULL,
 body TEXT NOT NULL, message_id TEXT UNIQUE NOT NULL, status TEXT NOT NULL,
 attempts INTEGER NOT NULL DEFAULT 0, error TEXT, created_at REAL NOT NULL,
 accepted_at REAL);
CREATE TABLE IF NOT EXISTS proposal_link_reserve (
 deal_id TEXT PRIMARY KEY, token TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS proposal_compositions (
 source_version_id TEXT PRIMARY KEY, version_id TEXT NOT NULL UNIQUE,
 page_hash TEXT NOT NULL);
'''


def validate_email(value):
    if (not isinstance(value, str) or len(value) > 254 or value != value.strip()
            or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+", value)):
        raise ValueError('invalid_proposal_email')
    local, domain = value.rsplit('@', 1)
    if len(local) > 64 or local.startswith('.') or local.endswith('.') or '..' in local:
        raise ValueError('invalid_proposal_email')
    return local + '@' + domain.lower()


def recipient(conn, deal_id):
    row = conn.execute('SELECT * FROM proposal_recipients WHERE deal_id=?', (deal_id,)).fetchone()
    return dict(row) if row else None


def bind_recipient(conn, inquiry_id, deal_id):
    conn.execute('UPDATE proposal_recipients SET deal_id=? WHERE inquiry_id=?', (deal_id, inquiry_id))


def save_recipient(conn, inquiry, email, confirmed, seq):
    email = validate_email(email)
    if type(confirmed) is not bool:
        raise ValueError('invalid_email_confirmation')
    old = conn.execute('SELECT revision FROM proposal_recipients WHERE inquiry_id=?', (inquiry['id'],)).fetchone()
    conn.execute('INSERT INTO proposal_recipients VALUES (?,?,?,?,?,?) ON CONFLICT(inquiry_id) DO UPDATE SET deal_id=excluded.deal_id,email=excluded.email,confirmed=excluded.confirmed,source_seq=excluded.source_seq,revision=excluded.revision',
                 (inquiry['id'], inquiry['deal_id'], email, int(confirmed), seq, (old['revision'] if old else 0) + 1))


def configuration():
    # The hosted server's own https address (Railway sets it) is the default.
    base = (os.environ.get('BIDPILOT_PUBLIC_URL') or os.environ.get('BIDPILOT_PUBLIC_ORIGIN', '')).rstrip('/')
    try:
        parts = urlsplit(base)
        host = parts.hostname or ''
        invalid = (parts.scheme != 'https' or not host or parts.username or parts.password
                   or parts.query or parts.fragment or parts.path not in ('', '/')
                   or host.lower() == 'localhost' or '.' not in host or host.endswith('.local'))
        try:
            invalid = invalid or not ipaddress.ip_address(host).is_global
        except ValueError:
            pass
    except ValueError:
        invalid = True
    if invalid:
        return {'ready': False, 'reason': 'Public HTTPS proposal URL is not configured'}
    transport = os.environ.get('BIDPILOT_MAIL_TRANSPORT', 'smtp')
    if transport not in ('smtp', 'gmail_api'):
        return {'ready': False, 'public_url': base, 'reason': 'Email transport is invalid'}
    gmail = transport == 'gmail_api'
    required = (('BIDPILOT_MAIL_FROM', 'BIDPILOT_GMAIL_CLIENT_ID', 'BIDPILOT_GMAIL_CLIENT_SECRET', 'BIDPILOT_GMAIL_REFRESH_TOKEN') if gmail else
                ('BIDPILOT_SMTP_HOST', 'BIDPILOT_MAIL_FROM', 'BIDPILOT_SMTP_USER', 'BIDPILOT_SMTP_PASSWORD'))
    if any(not os.environ.get(k) for k in required):
        return {'ready': False, 'public_url': base, 'reason': 'Email sender or credentials are missing'}
    try:
        validate_email(os.environ['BIDPILOT_MAIL_FROM'])
        if not gmail:
            port = int(os.environ.get('BIDPILOT_SMTP_PORT', '587'))
            if not 1 <= port <= 65535 or os.environ.get('BIDPILOT_SMTP_SECURITY', 'starttls') not in ('starttls', 'ssl'):
                raise ValueError()
    except ValueError:
        return {'ready': False, 'public_url': base, 'reason': 'SMTP configuration is invalid'}
    return {'ready': True, 'public_url': base}


def review(conn, version, option_ids=None):
    import core
    rows = core.options_of(conn, version)
    ids = [r['id'] for r in rows]
    chosen = ids if option_ids is None else option_ids
    if (not isinstance(chosen, list) or not chosen or not all(isinstance(i, str) for i in chosen)
            or len(set(chosen)) != len(chosen) or not set(chosen) <= set(ids)):
        raise ValueError('invalid_offered_options')
    chosen = [i for i in ids if i in chosen]
    payload = {'version': core.digest(version, rows), 'options': chosen,
               'recipient': recipient(conn, version['deal_id']),
               'capacity_revision': core.cap.ledger_revision(conn)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(), chosen


def state(conn, version):
    target = recipient(conn, version['deal_id'])
    composed = conn.execute('SELECT 1 FROM proposal_compositions WHERE version_id=?', (version['id'],)).fetchone()
    row = conn.execute('SELECT status,attempts,error,url,recipient FROM proposal_outbox WHERE version_id=?', (version['id'],)).fetchone()
    ready = bool(composed and version['page_json'] and version['outbound_status'] == 'passed')
    reason = ('Preparing your proposal' if not ready else
              "Waiting for buyer's email" if not target or not target['confirmed'] else 'Ready for review')
    try:
        digest, _ = review(conn, version)
    except ValueError:
        digest = None
    return {'composition_ready': ready, 'proposal_status': reason,
            'proposal_recipient': target, 'release_review_digest': digest,
            'email_delivery': dict(row) if row else None, 'mail_configuration': configuration()}


LINK_LINE = '\n\nYour private proposal:\n'
# The message shows where the client's link goes; BidPilot swaps in the real
# private link when the owner presses Send.
LINK_TOKEN = '[proposal link]'


def save_owner_recipient(conn, deal_id, email):
    """The owner types the client's address when the chat never confirmed one."""
    email = validate_email(email)
    with conn:
        row = conn.execute('SELECT inquiry_id FROM proposal_recipients WHERE deal_id=?', (deal_id,)).fetchone()
        if row:
            conn.execute('UPDATE proposal_recipients SET email=?, confirmed=1, revision=revision+1 WHERE inquiry_id=?',
                         (email, row['inquiry_id']))
        else:
            conn.execute('INSERT INTO proposal_recipients VALUES (?,?,?,?,?,?)',
                         ('owner:' + deal_id, deal_id, email, 1, 0, 1))
    return email


def reserve_links(conn):
    """Give each deal awaiting send the private link it will get, so the
    owner sees the real link in the email before pressing Send. The page
    behind it only opens once the proposal is released."""
    rows = conn.execute(
        "SELECT d.id FROM deals d WHERE d.status NOT IN ('closed','rejected','confirmed','booked')"
        " AND NOT EXISTS (SELECT 1 FROM proposal_link_reserve r WHERE r.deal_id=d.id)"
        " AND EXISTS (SELECT 1 FROM proposal_versions v WHERE v.deal_id=d.id AND v.status IN ('draft','checked','blocked'))").fetchall()
    if rows:
        with conn:
            for row in rows:
                conn.execute('INSERT OR IGNORE INTO proposal_link_reserve VALUES (?,?,?)',
                             (row['id'], secrets.token_urlsafe(24), db.now()))


def take_reserved(conn, deal_id):
    """The deal's reserved token, used once by the release (inside its transaction)."""
    row = conn.execute('SELECT token FROM proposal_link_reserve WHERE deal_id=?', (deal_id,)).fetchone()
    if not row:
        return None
    conn.execute('DELETE FROM proposal_link_reserve WHERE deal_id=?', (deal_id,))
    return row['token']


def reserved_url(conn, deal_id):
    row = conn.execute('SELECT token FROM proposal_link_reserve WHERE deal_id=?', (deal_id,)).fetchone()
    base = configuration().get('public_url', '')
    return (base + '/p/' + row['token']) if row and base else None


def with_link(body, url=None):
    """Put the link line inside the message, before the sign-off."""
    if LINK_TOKEN in body or (url and url in body):
        return body
    parts = body.rstrip().split('\n\n')
    line = 'Your proposal: ' + (url or LINK_TOKEN)
    if len(parts) > 1 and len(parts[-1]) <= 40:
        return '\n\n'.join(parts[:-1] + [line, parts[-1]])
    return '\n\n'.join(parts + [line])


def draft(conn, version, url=None):
    """The covering email for this version: the agent's draft when it wrote
    one, else a plain note from the page headline and introduction."""
    try:
        page = json.loads(version['page_json']) if version['page_json'] else {}
    except ValueError:
        page = {}
    mail = page.get('email') if isinstance(page.get('email'), dict) else None
    if mail and mail.get('subject') and mail.get('body'):
        body = mail['body'].replace(LINK_TOKEN, url) if url else mail['body']
        return {'subject': mail['subject'], 'body': with_link(body, url), 'by': 'qwenwork'}
    counter = conn.execute("SELECT 1 FROM proposal_versions WHERE deal_id=? AND id<>? AND status IN ('published','superseded','confirmed')", (version['deal_id'], version['id'])).fetchone()
    subject = 'Alex Tan Productions: ' + ('your revised proposal' if counter else 'your proposal')
    body = '\n\n'.join(x for x in (page.get('headline', ''), page.get('introduction', '')) if x)
    if not body.strip():
        draft_body = (version['draft_body'] or '').strip() if 'draft_body' in version.keys() else ''
        body = draft_body or 'Thanks for getting in touch. Your proposal from Alex Tan Productions is ready to review.'
        # Drafts can already be complete emails. Add only the missing boundary.
        if not re.match(r'^(?:hi|hello|hey|dear)\b', body, re.IGNORECASE):
            body = 'Hi,\n\n' + body
        if not re.search(r'(?:^|\n)\s*alex(?:\s+tan)?[\s,.!]*$', body, re.IGNORECASE):
            body += '\n\nAlex'
    return {'subject': subject, 'body': with_link(body, url), 'by': 'bidpilot'}


def owner_text(subject, body):
    """Validate the owner's edits to the email before it is queued."""
    if subject is not None and (not isinstance(subject, str) or not 1 <= len(subject.strip()) <= 150
                                or '\n' in subject or '\r' in subject):
        raise ValueError('invalid_email_text')
    if body is not None and (not isinstance(body, str) or not 1 <= len(body.strip()) <= 4000):
        raise ValueError('invalid_email_text')
    return (subject.strip() if subject else None), (body.strip() if body else None)


def queue(conn, version, token, review_digest, chosen, subject=None, body=None):
    config = configuration()
    target = recipient(conn, version['deal_id'])
    base = config.get('public_url', '')
    url = base + '/p/' + token if base else '/p/' + token
    drafted = draft(conn, version)
    subject = subject or drafted['subject']
    body = body or drafted['body']
    body = (body.replace(LINK_TOKEN, url) if LINK_TOKEN in body
            else body if url in body else body + LINK_LINE + url)
    conn.execute('INSERT INTO proposal_outbox(version_id,recipient,review_digest,option_ids_json,url,subject,body,message_id,status,error,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                 (version['id'], target['email'], review_digest, db.j(chosen), url, subject, body,
                  '<proposal-' + version['id'] + '@bidpilot>', 'queued' if config['ready'] else 'failed',
                  None if config['ready'] else config['reason'], db.now()))


def _tls_context():
    """Verified TLS. python.org's macOS Python ships without a trusted
    certificate list, so prefer certifi's when it is installed."""
    if os.environ.get('SSL_CERT_FILE') or os.environ.get('SSL_CERT_DIR'):
        return ssl.create_default_context()
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _ipv4_first(host, port, timeout):
    """Connect with a short connect timeout, IPv4 addresses first. Some hosts
    (Railway among them) have no IPv6 route, and trying gmail's IPv6 address
    first stalls the whole send until it times out."""
    infos = socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)
    infos.sort(key=lambda info: info[0] != socket.AF_INET)
    last = None
    for family, kind, proto, _, address in infos:
        sock = socket.socket(family, kind, proto)
        sock.settimeout(min(timeout, 8))
        try:
            sock.connect(address)
            sock.settimeout(timeout)
            return sock
        except OSError as exc:
            sock.close()
            last = exc
    raise last or OSError('no address for ' + host)


_REAL_SMTP, _REAL_SMTP_SSL = smtplib.SMTP, smtplib.SMTP_SSL


def _connect_ipv4_first(smtp, host, port):
    if isinstance(smtp, _REAL_SMTP):
        smtp._host = host  # TLS checks the certificate against the name, not the address
        wrap = isinstance(smtp, _REAL_SMTP_SSL)

        def get_socket(h, p, timeout):
            sock = _ipv4_first(h, p, timeout)
            return smtp.context.wrap_socket(sock, server_hostname=host) if wrap else sock
        smtp._get_socket = get_socket
    smtp.connect(host, port)


def deliver_in_background(db_path, version_id):
    """Send the queued email on its own thread so Approve and send answers at
    once. The outbox row carries the outcome; the dashboard polls it."""
    def run():
        conn = db.connect(db_path)
        try:
            deliver_once(conn, version_id)
        except Exception as exc:  # the outbox row stays queued; retry is offered
            print('BidPilot proposal email failed: ' + type(exc).__name__, flush=True)
        finally:
            conn.close()
    worker = threading.Thread(target=run, name='proposal-email', daemon=True)
    worker.start()
    return worker


def send_soon(db_path, version_id, wait=3.0):
    """Start the send and wait a moment for it: a quick send reports its real
    outcome, a slow one answers 'sending' and finishes in the background."""
    deliver_in_background(db_path, version_id).join(wait)
    conn = db.connect(db_path)
    try:
        row = conn.execute('SELECT status,error FROM proposal_outbox WHERE version_id=?', (version_id,)).fetchone()
    finally:
        conn.close()
    status = row['status'] if row else 'sending'
    return {'status': 'sending' if status == 'queued' else status, 'error': row['error'] if row else None}


class MailRejected(Exception):
    """A request was rejected before a message could have been accepted."""


def _gmail_send(message):
    # Token refresh happens before message submission; failures here cannot send mail.
    form = urllib.parse.urlencode({'client_id': os.environ['BIDPILOT_GMAIL_CLIENT_ID'],
        'client_secret': os.environ['BIDPILOT_GMAIL_CLIENT_SECRET'],
        'refresh_token': os.environ['BIDPILOT_GMAIL_REFRESH_TOKEN'],
        'grant_type': 'refresh_token'}).encode()
    try:
        req = urllib.request.Request('https://oauth2.googleapis.com/token', data=form, method='POST')
        with urllib.request.urlopen(req, timeout=15, context=_tls_context()) as response:
            token = json.load(response)['access_token']
    except Exception as exc:
        raise MailRejected('Gmail authorization failed; reconnect the account') from exc
    payload = json.dumps({'raw': base64.urlsafe_b64encode(message.as_bytes()).decode('ascii')}).encode()
    req = urllib.request.Request('https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
        data=payload, headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30, context=_tls_context()) as response:
            result = json.load(response)
            if not result.get('id'):
                raise ValueError('Gmail returned no message ID')
    except urllib.error.HTTPError as exc:
        if 400 <= exc.code < 500 and exc.code not in (408, 429):
            raise MailRejected('Gmail rejected this email; check account authorization') from exc
        raise


def _html_body(body, url):
    """The same message as simple HTML: paragraphs, links that click, and the
    proposal link as a button. Plain text alone with one bare link from a
    new host is what spam filters expect from spam."""
    parts = []
    for para in re.split(r'\n\s*\n', body.strip()):
        if url in para:
            label = para.replace(url, '').strip().rstrip(':').strip() or 'Your proposal'
            parts.append('<p style="margin:22px 0"><a href="' + html.escape(url) + '" style="background:#2f6b3a;color:#ffffff;'
                         'text-decoration:none;padding:12px 20px;border-radius:6px;display:inline-block;font-weight:600">'
                         + html.escape('View ' + label[0].lower() + label[1:] if label.lower().startswith('your') else label)
                         + '</a><br><span style="font-size:12px;color:#777">Or open: ' + html.escape(url) + '</span></p>')
        else:
            parts.append('<p style="margin:0 0 14px">' + html.escape(para).replace('\n', '<br>') + '</p>')
    return ('<!DOCTYPE html><html><body style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;'
            'color:#222;max-width:560px">' + ''.join(parts) + '</body></html>')


def send_message(recipient_address, subject, body, url=None, transport=None):
    """Send a message using the configured proposal transport."""
    message = EmailMessage()
    sender = os.environ['BIDPILOT_MAIL_FROM']
    message['From'] = email.utils.formataddr((os.environ.get('BIDPILOT_MAIL_NAME', 'Alex Tan Productions'), sender))
    message['To'] = recipient_address
    message['Subject'] = subject
    message['Message-ID'] = email.utils.make_msgid('proposal', domain=sender.rsplit('@', 1)[-1])
    message.set_content(body)
    if url is not None:
        message.add_alternative(_html_body(body, url), subtype='html')
    if transport:
        transport(message)
    elif os.environ.get('BIDPILOT_MAIL_TRANSPORT', 'smtp') == 'gmail_api':
        _gmail_send(message)
    else:
        security = os.environ.get('BIDPILOT_SMTP_SECURITY', 'starttls')
        host, port = os.environ['BIDPILOT_SMTP_HOST'], int(os.environ.get('BIDPILOT_SMTP_PORT', '587'))
        try:
            smtp = (smtplib.SMTP_SSL(timeout=30) if security == 'ssl'
                    else smtplib.SMTP(timeout=30))
            _connect_ipv4_first(smtp, host, port)
        except OSError as exc:
            # Nothing was handed to the mail server, so a retry is safe.
            raise MailRejected('Could not reach the mail server from this server; nothing was sent') from exc
        try:
            if security == 'starttls':
                smtp.starttls(context=_tls_context())
            smtp.login(os.environ['BIDPILOT_SMTP_USER'], os.environ['BIDPILOT_SMTP_PASSWORD'])
            if smtp.send_message(message):
                raise smtplib.SMTPRecipientsRefused({recipient_address: 'refused'})
        finally:
            # A QUIT failure after DATA acceptance must not turn an
            # accepted message into a retryable failure and duplicate it.
            try:
                smtp.quit()
            except Exception:
                try:
                    smtp.close()
                except Exception:
                    pass


def deliver_once(conn, version_id, retry=False, transport=None):
    conn.execute('BEGIN IMMEDIATE')
    try:
        row = conn.execute('SELECT * FROM proposal_outbox WHERE version_id=?', (version_id,)).fetchone()
        if not row:
            raise ValueError('outbox_not_found')
        if row['status'] in ('accepted', 'sending', 'unknown'):
            conn.commit()
            return {'status': row['status'], 'error': row['error']}
        if row['status'] == 'failed' and not retry:
            conn.commit()
            return {'status': 'failed', 'error': row['error']}
        import core
        version = conn.execute('SELECT * FROM proposal_versions WHERE id=?', (version_id,)).fetchone()
        if not version or version['status'] != 'published' or core.release_integrity_errors(conn, version):
            raise ValueError('release_not_current')
        config = configuration()
        if not config['ready']:
            conn.execute("UPDATE proposal_outbox SET status='failed',error=? WHERE version_id=?", (config['reason'], version_id))
            conn.commit()
            return {'status': 'failed', 'error': config['reason']}
        url = row['url'] if row['url'].startswith('https://') else config['public_url'] + row['url']
        body = row['body'].replace(row['url'], url)
        conn.execute("UPDATE proposal_outbox SET status='sending',attempts=attempts+1,url=?,body=?,error=NULL WHERE version_id=?", (url, body, version_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    status, error = 'accepted', None
    try:
        send_message(row['recipient'], row['subject'], body, url, transport)
    except MailRejected as exc:
        status, error = 'failed', str(exc)
    except (smtplib.SMTPResponseException, smtplib.SMTPRecipientsRefused):
        status, error = 'failed', 'SMTP rejected this delivery; retry is available'
    except Exception:
        status, error = 'unknown', 'Email outcome unknown; check Gmail Sent before retrying'
    with conn:
        conn.execute('UPDATE proposal_outbox SET status=?,error=?,accepted_at=? WHERE version_id=?',
                     (status, error, db.now() if status == 'accepted' else None, version_id))
    return {'status': status, 'error': error}


def dispatch_get(handler, path):
    return False


def dispatch_post(handler, path):
    return False


MCP = {}

