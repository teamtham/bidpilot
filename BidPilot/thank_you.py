"""Owner-reviewed thank-you email drafts."""
import os
import smtplib
import threading

import db
import delivery

SCHEMA = '''CREATE TABLE IF NOT EXISTS thank_you_emails (
 deal_id TEXT PRIMARY KEY, status TEXT NOT NULL, recipient TEXT, subject TEXT NOT NULL,
 body TEXT NOT NULL, error TEXT, created_at REAL NOT NULL, sent_at REAL);'''
SUBJECT = 'Thank you, and a small favour'


def enabled():
    return os.environ.get('BIDPILOT_THANKYOU_EMAIL') == '1'


def draft(conn, deal_id):
    import server
    if not conn.execute('SELECT 1 FROM closeouts WHERE deal_id=?', (deal_id,)).fetchone():
        raise ValueError('Finish the job first')
    deal = conn.execute('SELECT client FROM deals WHERE id=?', (deal_id,)).fetchone()
    first = ''
    for fact in server.chat_brief_facts(conn, deal_id):
        if fact['subject'].lower() in ('contact.name', 'contact_name', 'client.contact_name', 'buyer.name') and isinstance(fact['value'], str):
            first = fact['value'].strip().split(' ')[0]
            break
    greeting = 'Hi ' + first if first else 'Hi there'
    body = (greeting + ',\n\nThank you for working with me on the ' + (deal['client'] or 'project') +
            ' project. It was a pleasure to bring it to life together.\n\n'
            'Would you be happy to share a line or two about what it was like working together? '
            'May I also feature the project with your business name on my website?\n\n'
            'If you know anyone who might need similar work, I would be grateful for an introduction.\n\n'
            'Thank you again,\nAlex')
    recipient = (delivery.recipient(conn, deal_id) or {}).get('email', '')
    with conn:
        conn.execute('INSERT OR IGNORE INTO thank_you_emails (deal_id,status,recipient,subject,body,created_at) VALUES (?,?,?,?,?,?)',
                     (deal_id, 'draft', recipient, SUBJECT, body, db.now()))
        conn.execute("UPDATE thank_you_emails SET status='draft' WHERE deal_id=? AND status='dismissed'", (deal_id,))


def dismiss(conn, deal_id):
    with conn:
        conn.execute("UPDATE thank_you_emails SET status='dismissed' WHERE deal_id=? AND status IN ('draft','failed')", (deal_id,))


def send(conn, deal_id, recipient, subject, body, path):
    recipient = delivery.validate_email(recipient)
    if not isinstance(subject, str) or not subject.strip() or '\n' in subject or '\r' in subject or len(subject) > 200:
        raise ValueError('Enter a valid subject')
    if not isinstance(body, str) or not body.strip() or len(body) > 20000:
        raise ValueError('Enter a message')
    config = delivery.configuration()
    if not config['ready']:
        raise ValueError(config['reason'])
    with conn:
        result = conn.execute("UPDATE thank_you_emails SET status='sending',recipient=?,subject=?,body=?,error=NULL WHERE deal_id=? AND status IN ('draft','failed')", (recipient, subject, body, deal_id))
        if result.rowcount != 1:
            raise ValueError('Email is already being sent or has been sent')
    threading.Thread(target=_send, args=(path, deal_id), daemon=True, name='thank-you-email').start()


def _send(path, deal_id):
    conn = db.connect(path)
    try:
        row = conn.execute('SELECT * FROM thank_you_emails WHERE deal_id=?', (deal_id,)).fetchone()
        try:
            delivery.send_message(row['recipient'], row['subject'], row['body'])
        except (delivery.MailRejected, smtplib.SMTPResponseException, smtplib.SMTPRecipientsRefused):
            with conn:
                conn.execute("UPDATE thank_you_emails SET status='failed',error='Email was rejected; try again' WHERE deal_id=?", (deal_id,))
            return
        except Exception:
            # A disconnected transport may have accepted the message. Avoid duplicate sends.
            with conn:
                conn.execute("UPDATE thank_you_emails SET error='Email outcome unknown; check Gmail Sent' WHERE deal_id=?", (deal_id,))
            return
        with conn:
            conn.execute("UPDATE thank_you_emails SET status='sent',sent_at=?,error=NULL WHERE deal_id=?", (db.now(), deal_id))
    finally:
        conn.close()
