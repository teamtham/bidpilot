"""Portfolio observation validation and private work queue support."""
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

import db

SCHEMA = """
CREATE TABLE IF NOT EXISTS portfolio_watch_results (
 asset_id TEXT PRIMARY KEY, watch_notes TEXT NOT NULL DEFAULT '[]',
 title_author TEXT NOT NULL DEFAULT 'alex', description_author TEXT NOT NULL DEFAULT 'alex',
 tags_author TEXT NOT NULL DEFAULT 'alex');
"""


def safe_text(c, text):
    import core
    # Exclude all numbers: none are needed for visual descriptions.
    return (isinstance(text, str) and not re.search(r'\d|[$€£¥]|\b(?:prices?|fees?|costs?|rates?|budget|hours?|hrs?|minimums?|discounts?|sgd|usd|dollars?|cents?|thousand|million)\b', text, re.I)
            and bool(text.strip()) and core.engine.outbound_check(text, [], {}, core.other_client_names(c, ''))['passed'])


def validate(c, answer, duration):
    if not isinstance(answer, dict) or set(answer) != {'title', 'description', 'style_tags', 'watch_notes'}:
        raise ValueError('invalid_portfolio_watch')
    title, description, tags, notes = (answer[k] for k in ('title', 'description', 'style_tags', 'watch_notes'))
    if not isinstance(title, str) or len(title) > 120 or not safe_text(c, title):
        raise ValueError('invalid_portfolio_watch')
    if not isinstance(description, str) or len(description) > 500 or not safe_text(c, description):
        raise ValueError('invalid_portfolio_watch')
    if (not isinstance(tags, list) or not 6 <= len(tags) <= 12 or
        any(not isinstance(t, str) or not re.fullmatch(r'[^\W\d_]+(?:-[^\W\d_]+)?', t) or t != t.lower() or len(t) > 40 or not safe_text(c, t) for t in tags)):
        raise ValueError('invalid_portfolio_watch')
    if not isinstance(notes, list) or len(notes) > 20:
        raise ValueError('invalid_portfolio_watch')
    for note in notes:
        if not isinstance(note, dict) or set(note) != {'start', 'end', 'note'}:
            raise ValueError('invalid_portfolio_watch')
        start, end, text = note['start'], note['end'], note['note']
        if (any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (start, end))
                or not 0 <= start <= end <= duration or not isinstance(text, str) or len(text) > 300 or not safe_text(c, text)):
            raise ValueError('invalid_portfolio_watch')
    return answer


def duration_seconds(path):
    from conversation import ffmpeg_executable
    ffmpeg = ffmpeg_executable()
    if not ffmpeg:
        raise ValueError('reference_duration_unavailable')
    try:
        probe = subprocess.run([ffmpeg, '-hide_banner', '-i', str(path)], capture_output=True, text=True, timeout=20)
        match = re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', probe.stderr)
        if match:
            duration = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
            if math.isfinite(duration) and duration > 0:
                return duration
    except (OSError, subprocess.SubprocessError):
        pass
    raise ValueError('reference_duration_unavailable')


def prompt(c, row, client):
    payload = json.loads(row['payload_json'])
    asset = c.execute('SELECT * FROM portfolio_assets WHERE id=?', (payload['asset_id'],)).fetchone()
    if not asset or asset['mime'] != 'video/mp4' or client is None:
        raise ValueError('invalid_portfolio_asset')
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'clip.mp4'
        path.write_bytes(asset['content'])
        duration = duration_seconds(path)
        drive = '/bidpilot/portfolio/watch/' + asset['digest'] + '/clip.mp4'
        client.drive_upload(c, path, drive, 'video/mp4')
    return ('Download ' + drive + ' using qwenwork drive download and watch the entire clip from start to end using the media-read skill. '
            'Return only JSON with exactly title, description, style_tags, watch_notes. Title is short and client-safe; description is one or two sentences; '
            'style_tags is an array of 6 to 12 lowercase words; watch_notes is an array of up to 20 objects with exactly start, end, note. '
            'Times are seconds between zero and ' + str(duration) + '. Describe key shots, camera moves, lighting and on-screen text. '
            'Do not include any client names, prices, rates, fees, hours, or numbers in the text. Do not send or publish anything.')


def apply(c, row, answer):
    payload = json.loads(row['payload_json'])
    asset = c.execute('SELECT * FROM portfolio_assets WHERE id=?', (payload['asset_id'],)).fetchone()
    if not asset or asset['digest'] != payload['digest']:
        raise ValueError('invalid_portfolio_asset')
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'clip.mp4'
        path.write_bytes(asset['content'])
        duration = duration_seconds(path)
    validate(c, answer, duration)
    with c:
        c.execute('INSERT OR IGNORE INTO portfolio_watch_results(asset_id) VALUES (?)', (asset['id'],))
        for field, value in [('title', answer['title']), ('description', answer['description']), ('tags', ', '.join(answer['style_tags']))]:
            # The condition also protects owner edits made while watching.
            if not asset[field].strip():
                changed = c.execute('UPDATE portfolio_assets SET ' + field + '=? WHERE id=? AND trim(' + field + ")=''", (value, asset['id'])).rowcount
                if changed:
                    c.execute('UPDATE portfolio_watch_results SET ' + field + '_author=? WHERE asset_id=?', ('qwenwork', asset['id']))
        c.execute('UPDATE portfolio_watch_results SET watch_notes=? WHERE asset_id=?', (db.j(answer['watch_notes']), asset['id']))
    return None
