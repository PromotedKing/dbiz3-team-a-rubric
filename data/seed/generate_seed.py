#!/usr/bin/env python3
"""Seed generator for Mother & Baby 360 — writes data/seed/NN_{TABLE}.csv and data/seed/seed-report.md.

Deterministic: no random numbers, fixed clock (NOW = 2026-09-27 10:00); a re-run writes the same bytes, so
`git status` stays clean (Session 6 test T2).

Run from the repository root (Windows: python instead of python3; `uv run` works the same way):
    python3 data/seed/generate_seed.py            # run every check, then (re)write the seed files
    python3 data/seed/generate_seed.py --check    # run every check, write nothing, confirm the files equal a fresh run
    python3 data/seed/generate_seed.py --db FILE  # also write a loaded SQLite database to FILE (keep it outside the repo)

Reads data/schema/schema-MB360.sql (column order, keys, CHECK constraints). Before writing it
  1. checks the business rules used as data constraints (ALR BR-004, BR-008, BR-016, BR-017; ACC BR-004;
     BOT BR-002 / D-34; D-37 and the CLI permission table; D-46; D-68; DM-08, DM-21, DM-28, DM-39, DM-41), and
  2. creates the schema in an in-memory SQLite database and loads every file in filename order with
     foreign keys on — the same test as gate G3. Any failure stops the script and nothing is written.
Clinical thresholds come only from ALR §5.2 BR-004 (D-14; D-15 = Pending SME). Standard library only.
"""
import csv, io, os, re, sys, uuid, sqlite3, json
from datetime import datetime, date, timedelta
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))               # data/seed/
ROOT = os.path.dirname(os.path.dirname(HERE))                    # repository root
SCHEMA = os.path.join(ROOT, 'data', 'schema', 'schema-MB360.sql')
OUT = HERE
REPORT = os.path.join(HERE, 'seed-report.md')
ARGS = sys.argv[1:]
CHECK_ONLY = '--check' in ARGS
DB_OUT = ARGS[ARGS.index('--db') + 1] if '--db' in ARGS else None
with open(SCHEMA, encoding='utf-8') as _f:
    SCHEMA_SQL = _f.read()
NOW = datetime(2026, 9, 27, 10, 0)
NS = uuid.UUID('6f1c2d3e-0000-4000-8000-000000000364')
LABEL = {}                     # uuid -> readable label (seed report only)


def uid(label):
    """Deterministic UUID derived from a readable label (every id column is UUID in §6)."""
    v = str(uuid.uuid5(NS, label))
    LABEL[v] = label
    return v


def dt(s):
    return datetime.strptime(s, '%Y-%m-%d %H:%M')


def iso(x):
    if x is None:
        return ''
    if isinstance(x, bool):
        return '1' if x else '0'
    if isinstance(x, datetime):
        return x.strftime('%Y-%m-%d %H:%M')
    if isinstance(x, date):
        return x.isoformat()
    return str(x)


def week_at(edd, when):
    """Completed gestational weeks at `when` (week 40 = due date). Seed assumption: 280-day pregnancy."""
    d = when.date() if isinstance(when, datetime) else when
    return (280 - (edd - d).days) // 7


def text_of_len(prefix, n):
    s = prefix
    while len(s) < n:
        s += ' sample text'
    return s[:n]


T = defaultdict(list)
KIND = defaultdict(list)


def add(table, _kind, _note='', **row):
    T[table].append(row)
    KIND[table].append((row, _kind, _note))


# ---- STAFF (S01 / S02 keep the placeholder names drawn in the wireframes)
S = {k: uid('staff-' + k) for k in ['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07']}
# D-125 (proposed): S05 is the head nurse (BR-015). D-131 (proposed): a nurse's on_duty is always 0 — whether she is on shift
# comes from her STAFF_SHIFT rows below (CLI BR-019); doctors keep on_duty (D-97)
for k, kind, note, name, role, login, availability, on_duty, head in [
    ('S01', 'ordinary', 'nurse drawn on S-061 / S-026 (wireframe placeholder name); day shift', 'Trần Thị B', 'Nurse', 'nurse.tranthib', None, 0, 0),
    ('S02', 'ordinary', 'doctor drawn on S-064 / S-009 (wireframe placeholder name); Available, not on duty', 'Nguyễn Văn A', 'Doctor', 'dr.nguyenvana', 'Available', 0, 0),
    ('S03', 'ordinary', 'night shift (D-131)', 'Lê Thị Hạnh', 'Nurse', 'nurse.lethihanh', None, 0, 0),
    ('S04', 'exceptional', 'responsible doctor marked Away: his mothers route to the on-duty doctor (CLI BR-011 step 2)', 'Phạm Quốc Dũng', 'Doctor', 'dr.phamquocdung', 'Away', 0, 0),
    ('S05', 'ordinary', 'head nurse on the day shift: assigns cases and follows the ones nobody took (CLI BR-015, D-125)', 'Hoàng Thị Yến', 'Nurse', 'nurse.hoangthiyen', None, 0, 1),
    ('S06', 'boundary', 'full_name and login_account exactly 100 characters (VARCHAR(100))', text_of_len('Nguyễn Thị Minh Châu', 100), 'Nurse', text_of_len('nurse.long', 100), None, 0, 0),
    ('S07', 'ordinary', 'the doctor on duty: he has no mother of his own, and covers the mothers of an Away doctor (CLI BR-010, BR-011)', 'Vũ Minh Hải', 'Doctor', 'dr.vuminhhai', 'Available', 1, 0),
]:
    add('STAFF', kind, note, staff_id=S[k], full_name=name, role=role, login_account=login,
        availability=availability, on_duty=on_duty, is_head_nurse=head,
        max_load=16 if role == 'Nurse' else None,   # CLI BR-026 (D-167; points: D-169, proposed): team draft 16 points, nurses only
        backup_on_duty=1 if k == 'S02' else 0)      # CLI BR-028 (D-170, proposed): S02 is the backup doctor on duty
STAFF_ROLE = {r['staff_id']: r['role'] for r in T['STAFF']}

# ---- STAFF_SHIFT (D-131, proposed — CLI BR-019): seed data standing in for Thu Cuc's roster (CLI §10 Q22, Q30).
# Day 07:00 – 19:00 (S01, the head nurse S05, S06), night 19:00 – 07:00 (S03, no head nurse: BR-018 falls back to the
# doctor on duty). NOW = Sunday 10:00, so the day nurses are on shift and S03 is not.
# D-168 (proposed — CLI BR-027): checkin_grace_min, the minutes after the start of a shift before a nurse who has not
# started it is absent — team draft 10 in every row since D-169 (was 15), Pending SME (CLI §10 Q36).
CHECKIN_GRACE_MIN = 10
for k, staff, kind, note, days, start, end in [
    ('SH01', 'S01', 'ordinary', 'day shift, every day', '1234567', '07:00', '19:00'),
    ('SH02', 'S05', 'ordinary', 'the head nurse, day shift', '1234567', '07:00', '19:00'),
    ('SH03', 'S06', 'boundary', 'the 100-character boundary nurse, day shift', '1234567', '07:00', '19:00'),
    ('SH04', 'S03', 'exceptional', 'night shift: the end is before the start, so it runs past midnight', '1234567', '19:00', '07:00'),
]:
    add('STAFF_SHIFT', kind, note, shift_id=uid('shift-' + k), staff_id=S[staff], weekdays=days, start_time=start, end_time=end,
        checkin_grace_min=CHECKIN_GRACE_MIN)


def on_shift_at(staff_id, when):
    """CLI BR-019: one of her shifts covers this weekday and time (a shift whose end is before its start runs past midnight)."""
    t, day = when.strftime('%H:%M'), str(when.isoweekday())
    before = str((when - timedelta(days=1)).isoweekday())
    for r in T['STAFF_SHIFT']:
        if r['staff_id'] != staff_id:
            continue
        if r['start_time'] < r['end_time']:
            if day in r['weekdays'] and r['start_time'] <= t < r['end_time']:
                return True
        elif (day in r['weekdays'] and t >= r['start_time']) or (before in r['weekdays'] and t < r['end_time']):
            return True
    return False


for r in T['STAFF_SHIFT']:
    assert STAFF_ROLE[r['staff_id']] == 'Nurse', 'CLI §6 Staff Shift: nurses only (doctors keep on_duty, D-97)'
    assert len(set(r['weekdays'])) == len(r['weekdays']) and r['weekdays'] == ''.join(sorted(r['weekdays'])), 'weekdays: each digit once, in order'
for r in T['STAFF']:
    assert r['role'] == 'Doctor' or r['on_duty'] == 0, 'D-131: a nurse is on shift by STAFF_SHIFT, never by on_duty'
    assert r['backup_on_duty'] == 0 or (r['role'] == 'Doctor' and r['on_duty'] == 0), 'CLI BR-028 (D-170): backup doctor, never on duty'
assert any(on_shift_at(r['staff_id'], NOW) and r['is_head_nurse'] for r in T['STAFF']), 'BR-018: the seed has a head nurse on shift at NOW'
assert any(on_shift_at(r['staff_id'], NOW.replace(hour=23)) for r in T['STAFF']), 'BR-019: some nurse is on shift at night'

# ---- STAFF_PRESENCE (D-167, proposed — CLI BR-025): Away (back with "I'm back") and Off (she ended her shift).
# D-168 (proposed — CLI BR-025 as amended, FR-044): On, she started her shift ("Start shift") — from then until the end of
# her time on shift, or until she ended it. Away and Off happen only after she started. At NOW the three day nurses
# started at 07:00, so the demo and the tests at NOW keep B and the head nurse present.
# S06, the 100-character boundary nurse, is Away from the start of the day shift with no end, so the automatic
# assignment never gives her a case (D-167: the demo keeps her out; she still shows in the staff lists).
for k, staff, kind, note, status, since, until in [
    ('PR01', 'S01', 'ordinary', 'a 20-minute break, back with "I\'m back"', 'Away', '2026-09-26 15:00', '2026-09-26 15:20'),
    ('PR02', 'S03', 'exceptional', 'ends her night shift 10 minutes early with "End shift"; she holds no open case, so no handover note is asked', 'Off', '2026-09-27 06:50', '2026-09-27 07:00'),
    ('PR03', 'S06', 'empty', '`until` empty: Away and not back yet — the boundary nurse is never given a case automatically (D-167)', 'Away', '2026-09-27 07:00', None),
    ('PR04', 'S01', 'ordinary', 'D-168: she started her day shift on time, the day of her break (PR01)', 'On', '2026-09-26 07:00', '2026-09-26 19:00'),
    ('PR05', 'S03', 'exceptional', 'D-168: she started her night shift 5 minutes late (within the grace); "End shift" at 06:50 (PR02) ended it', 'On', '2026-09-26 19:05', '2026-09-27 06:50'),
    ('PR06', 'S01', 'ordinary', 'D-168: started the day shift at NOW\'s date, so she is present at NOW', 'On', '2026-09-27 07:00', '2026-09-27 19:00'),
    ('PR07', 'S05', 'ordinary', 'D-168: the head nurse started the day shift', 'On', '2026-09-27 07:00', '2026-09-27 19:00'),
    ('PR08', 'S06', 'boundary', 'D-168: started the day shift and stepped Away at the same minute (PR03): Away needs a started shift', 'On', '2026-09-27 07:00', '2026-09-27 19:00'),
]:
    add('STAFF_PRESENCE', kind, note, presence_id=uid('presence-' + k), staff_id=S[staff], status=status,
        since=dt(since), until=dt(until) if until else None)


def covering(staff_id, when, statuses):
    """Her STAFF_PRESENCE rows of these statuses that cover this time."""
    return [r for r in T['STAFF_PRESENCE'] if r['staff_id'] == staff_id and r['status'] in statuses
            and r['since'] <= when and (r['until'] is None or when < r['until'])]


def present_at(staff_id, when):
    """CLI BR-025 (D-167; amended by D-168, proposed): on shift (BR-019), started (an On row), not Away and not Off."""
    return on_shift_at(staff_id, when) and bool(covering(staff_id, when, ('On',))) and not covering(staff_id, when, ('Away', 'Off'))


for r in T['STAFF_PRESENCE']:
    assert STAFF_ROLE[r['staff_id']] == 'Nurse', 'CLI §6 Staff Presence: nurses only'
    if r['status'] == 'On':   # D-168: started once her shift has begun; ends with her time on shift, or earlier with End shift
        assert on_shift_at(r['staff_id'], r['since']), 'FR-044: Start shift only once her shift has begun'
        assert r['until'] is not None and on_shift_at(r['staff_id'], r['until'] - timedelta(minutes=1)), 'BR-025: On lasts within her time on shift'
        assert not any(o is not r and o['staff_id'] == r['staff_id'] and o['status'] == 'On' and o['since'] < r['until']
                       and r['since'] < o['until'] for o in T['STAFF_PRESENCE']), 'FR-044: started once per time on shift'
    else:                     # D-168: Away and End shift only after she started her shift
        assert any(o['staff_id'] == r['staff_id'] and o['status'] == 'On' and o['since'] <= r['since'] <= o['until']
                   for o in T['STAFF_PRESENCE']), 'BR-025: Away / Off only after Start shift'
        if r['status'] == 'Off':
            assert any(o['staff_id'] == r['staff_id'] and o['status'] == 'On' and o['until'] == r['since']
                       for o in T['STAFF_PRESENCE']), 'BR-025: End shift also ends the start of shift'
for r in T['STAFF']:
    assert (r['role'] == 'Nurse') == (r['max_load'] is not None), 'CLI BR-026: the cap is for nurses only'
assert not present_at(S['S06'], NOW), 'D-167: the boundary nurse is never assigned a case in the demo'

# ---- RESPONSE_RULE (D-130, proposed — CLI BR-017, BR-020, BR-021): team draft, every row Pending SME (CLI §10 Q29)
# D-169 (proposed, the team's flow review of 20/12/2026): Urgent 5 / 15 (doctor 15), High and Routine 10 / 30;
# load_weight = the points one open case of the level adds to a nurse's load (CLI BR-026): Urgent 3, High 2, Routine 1
RULE_SOURCE = 'Team draft D-130, D-169 (flow review 20/12/2026); ALR SC-001 30 min'
for level, kind, note, take, act, doctor, interrupts, weight in [
    ('Urgent', 'ordinary', 'the only level that interrupts; the doctor on duty may take over after 15 min (BR-020)', 5, 15, 15, 1, 3),
    ('High', 'empty', 'no doctor take-over (doctor_after_min empty)', 10, 30, None, 0, 2),
    ('Routine', 'empty', 'no doctor take-over; head nurse at 30 min = ALR SC-001', 10, 30, None, 0, 1),
]:
    add('RESPONSE_RULE', kind, note, level=level, take_within_min=take, act_within_min=act, doctor_after_min=doctor,
        interrupts=interrupts, load_weight=weight, source=RULE_SOURCE, confirmation_status='Pending SME', effective_from=date(2026, 12, 20))
for r in T['RESPONSE_RULE']:
    assert r['confirmation_status'] == 'Pending SME', 'D-130: no time limit counts as a clinical decision'
    assert r['take_within_min'] <= r['act_within_min'] and (r['doctor_after_min'] is None or r['take_within_min'] <= r['doctor_after_min'])
WEIGHT = {r['level']: r['load_weight'] for r in T['RESPONSE_RULE']}
assert WEIGHT['Urgent'] >= WEIGHT['High'] >= WEIGHT['Routine'], 'D-169: a heavier level never weighs less'
TAKE = {r['level']: r['take_within_min'] for r in T['RESPONSE_RULE']}
ACT = {r['level']: r['act_within_min'] for r in T['RESPONSE_RULE']}

# ---- USER_ACCOUNT (mothers only — DM-02 default)
U = {k: uid('user-' + k) for k in ['U01', 'U02', 'U03', 'U04', 'U05', 'U06', 'U07', 'U08', 'U09', 'U10']}
# date of birth and sex are copies of the TCI account (D-71); only female accounts open the sub-app (ACC BR-007)
DOB = {'U01': date(1996, 4, 12), 'U02': date(1993, 8, 3), 'U03': date(1998, 11, 20), 'U04': date(1990, 2, 14), 'U05': date(1995, 6, 30), 'U06': date(1986, 1, 9), 'U07': date(2001, 10, 5), 'U08': date(1999, 3, 22), 'U09': date(1992, 12, 1), 'U10': date(1997, 7, 18)}
for k, kind, note, ref, name, phone, code in [
    ('U01', 'ordinary', 'Ms. Lan — wireframe data on S-103 / S-064 / S-029', 'tci-000123', 'Nguyễn Thị Lan', '0900000101', 'TC-00123'),
    ('U02', 'ordinary', '', 'tci-000124', 'Trần Thu Hà', '0900000102', 'TC-00124'),
    ('U03', 'ordinary', '', 'tci-000125', 'Lê Minh Anh', '0900000103', 'TC-00125'),
    ('U04', 'ordinary', '', 'tci-000126', 'Phạm Ngọc Mai', '0900000104', 'TC-00126'),
    ('U05', 'ordinary', '', 'tci-000127', 'Vũ Thị Hoa', '0900000105', 'TC-00127'),
    ('U06', 'boundary', 'phone exactly 20 characters (VARCHAR(20)); gestational week 42', 'tci-000128', 'Đỗ Thị Hương', '+84 (0)900 000 1060', 'TC-00128'),
    ('U07', 'empty', 'new mother: consented, no pregnancy set up, no record code', 'tci-000129', 'Hoàng Thu Trang', '0900000107', None),
    ('U08', 'exceptional', 'tapped "Later" first (nothing saved — ACC BR-004), agreed on 25/09/2026; session expired (S-043)', 'tci-000130', 'Bùi Thị Ngọc', '0900000108', 'TC-00130'),
    ('U09', 'ordinary', 'blood pressure report of exactly 140/90', 'tci-000131', 'Ngô Thị Thảo', '0900000109', 'TC-00131'),
    ('U10', 'ordinary', '', 'tci-000132', 'Đặng Thu Phương', '0900000110', 'TC-00132'),
]:
    add('USER_ACCOUNT', kind, note, user_id=U[k], tci_account_ref=ref, full_name=name, phone=phone,
        date_of_birth=DOB[k], sex='Female', record_code=code, role='Mother')
NAME = {r['user_id']: r['full_name'] for r in T['USER_ACCOUNT']}

# ---- SESSION (role is always Mother — ACC §6)
CONSENT = {}
for k, kind, note, when, acc, perm, ver in [
    ('U01', 'ordinary', '', dt('2026-06-10 19:00'), True, True, 'v1.0'),
    ('U02', 'ordinary', '', dt('2026-05-02 08:10'), True, True, 'v1.0'),
    ('U03', 'ordinary', '', dt('2026-07-01 21:05'), True, True, 'v1.0'),
    ('U04', 'ordinary', '', dt('2026-05-20 10:00'), True, True, 'v1.0'),
    ('U05', 'ordinary', '', dt('2026-06-01 07:45'), True, True, 'v1.0'),
    ('U06', 'boundary', 'consent in the same minute as the first session; terms_version exactly 20 characters', dt('2026-02-01 09:00'), True, True, text_of_len('v1.0-2026-02', 20)),
    ('U07', 'ordinary', 'new mother — S-001 state 2', dt('2026-09-27 09:30'), True, True, 'v1.0'),
    ('U08', 'ordinary', 'first consent; the earlier "Later" on 20/09/2026 saved nothing (ACC BR-004)', dt('2026-09-25 08:00'), True, True, 'v1.0'),
    ('U02', 'exceptional', 'second consent row for the same mother, after a new terms version — only if terms versions are managed (ACC §10 Q17)', dt('2026-09-01 07:00'), True, True, 'v1.1'),
    ('U09', 'ordinary', '', dt('2026-08-01 20:00'), True, True, 'v1.0'),
    ('U10', 'empty', 'terms_version empty (ACC §10 Q17)', dt('2026-03-01 06:30'), True, True, None),
]:
    # D-153 (proposed): U01 (Nguyễn Thị Lan, the nurse's demo case) shares her mood with the care team; every other mother has not turned it on
    add('CONSENT_RECORD', kind, note, user_id=U[k], accepted_at=when, accepted=acc, terms_version=ver, tci_data_permission=perm,
        mood_sharing=(k == 'U01'))
    if acc:
        CONSENT.setdefault(k, when)

for k, kind, note, created, exp in [
    ('U01', 'ordinary', '', dt('2026-09-27 08:00'), dt('2026-09-27 20:00')),
    ('U02', 'ordinary', '', dt('2026-09-27 09:00'), dt('2026-09-27 21:00')),
    ('U03', 'ordinary', '', dt('2026-09-27 08:30'), dt('2026-09-27 20:30')),
    ('U04', 'ordinary', '', dt('2026-09-26 18:00'), dt('2026-09-27 06:00')),
    ('U05', 'ordinary', '', dt('2026-09-26 07:20'), dt('2026-09-26 19:20')),
    ('U06', 'boundary', 'expires_at = NOW', dt('2026-02-01 09:00'), NOW),
    ('U07', 'empty', 'no optional column in SESSION; shortest possible lifetime not decided (ACC §10 Q9) — 1 minute used', dt('2026-09-27 09:31'), dt('2026-09-27 09:32')),
    ('U08', 'exceptional', 'session expired → S-043; closing the sub-app sets expires_at (DM-19)', dt('2026-09-25 08:01'), dt('2026-09-25 08:40')),
    ('U09', 'ordinary', '', dt('2026-09-26 21:00'), dt('2026-09-27 09:00')),
    ('U10', 'ordinary', '', dt('2026-09-26 12:00'), dt('2026-09-27 00:00')),
]:
    add('SESSION', kind, note, session_token='sess-' + k.lower() + '-' + created.strftime('%m%d%H%M'), user_id=U[k], role='Mother',
        created_at=created, expires_at=exp)

# ---- EDD / PREGNANCY_PROFILE
EDD = {'U01': date(2026, 12, 20), 'U02': date(2026, 11, 15), 'U03': date(2027, 1, 10), 'U04': date(2026, 11, 29),
       'U05': date(2026, 12, 5), 'U06': date(2026, 9, 13), 'U08': date(2027, 3, 1), 'U09': date(2027, 2, 14),
       'U10': date(2026, 10, 25)}
# first antenatal check-up entered at setup (D-72); later visits stay hospital seed data (D-59)
FIRST_VISIT = {'U01': date(2026, 5, 10), 'U02': date(2026, 3, 28), 'U03': date(2026, 5, 30), 'U04': None, 'U05': date(2026, 4, 5), 'U06': date(2026, 1, 20), 'U08': None, 'U09': date(2026, 7, 15), 'U10': date(2026, 3, 10)}
for k, kind, note, lmp, src, h in [
    ('U01', 'exceptional', 'edd_source = Hospital record, set only in seed (ACC BR-003, DM-23)', date(2026, 3, 15), 'Hospital record', 158.0),
    ('U02', 'ordinary', '', None, 'Self-entered', 162.0),
    ('U03', 'ordinary', '', date(2026, 4, 5), 'Self-entered', 155.0),
    ('U04', 'ordinary', '', None, 'Self-entered', 160.0),
    ('U05', 'ordinary', '', None, 'Self-entered', 165.5),
    ('U06', 'boundary', 'gestational week 42 at NOW — upper bound of 0–42', date(2025, 12, 7), 'Self-entered', 150.0),
    ('U08', 'empty', 'no LMP, no height, no first visit date', None, 'Self-entered', None),
    ('U09', 'ordinary', '', None, 'Self-entered', 157.0),
    ('U10', 'ordinary', '', None, 'Self-entered', 163.0),
]:
    add('PREGNANCY_PROFILE', kind, note, user_id=U[k], edd=EDD[k], lmp=lmp, edd_source=src,
        height_cm=None if h is None else f'{h:.1f}', first_visit_date=FIRST_VISIT[k])

# ---- EMR_LINKAGE_REQUEST (every row is seed data — DM-23)
for k, kind, note, req, status, linked in [
    ('U01', 'ordinary', 'S-103: Linked', dt('2026-09-19 10:00'), 'Linked', dt('2026-09-20 09:00')),
    ('U02', 'ordinary', '', dt('2026-05-02 08:20'), 'Linked', dt('2026-05-03 09:00')),
    ('U03', 'ordinary', '', dt('2026-07-01 21:10'), 'Linked', dt('2026-07-02 08:00')),
    ('U04', 'ordinary', '', dt('2026-05-20 10:05'), 'Linked', dt('2026-05-21 14:00')),
    ('U05', 'ordinary', '', dt('2026-06-01 07:50'), 'Linked', dt('2026-06-02 10:30')),
    ('U06', 'boundary', 'linked_at = requested_at', dt('2026-02-01 09:05'), 'Linked', dt('2026-02-01 09:05')),
    ('U08', 'exceptional', 'two requests for one mother; the older one stays Pending (no error state — ACC §6)', dt('2026-09-10 11:00'), 'Pending', None),
    ('U08', 'ordinary', 'second request', dt('2026-09-25 08:05'), 'Linked', dt('2026-09-25 09:00')),
    ('U09', 'empty', 'Pending link: linked_at empty', dt('2026-09-24 20:00'), 'Pending', None),
    ('U10', 'ordinary', '', dt('2026-03-01 06:40'), 'Linked', dt('2026-03-02 08:00')),
]:
    code = next(r['record_code'] for r in T['USER_ACCOUNT'] if r['user_id'] == U[k])
    add('EMR_LINKAGE_REQUEST', kind, note, user_id=U[k], record_code=code, facility='Thu Cuc Hospital', status=status,
        requested_at=req, linked_at=linked)

# ---- PATIENT_ASSIGNMENT
for k, doc, kind, note, f, t in [
    ('U01', 'S02', 'ordinary', '', date(2026, 6, 10), None),
    ('U02', 'S02', 'ordinary', '', date(2026, 5, 3), None),
    ('U03', 'S04', 'ordinary', '', date(2026, 7, 2), None),
    ('U04', 'S02', 'ordinary', '', date(2026, 5, 21), None),
    ('U05', 'S02', 'exceptional', 'change of responsible doctor: old row ended', date(2026, 6, 2), date(2026, 8, 31)),
    ('U05', 'S04', 'ordinary', 'change of responsible doctor: new row', date(2026, 9, 1), None),
    ('U06', 'S04', 'boundary', 'valid_to = today', date(2026, 2, 1), date(2026, 9, 27)),
    ('U09', 'S04', 'ordinary', '', date(2026, 8, 1), None),
    ('U10', 'S02', 'empty', 'valid_to empty = still active', date(2026, 3, 2), None),
]:
    add('PATIENT_ASSIGNMENT', kind, note, user_id=U[k], doctor_id=S[doc], valid_from=f, valid_to=t)

# ---- GUIDANCE_TEMPLATE (D-197, proposed: each template carries its own text; before it, the title stood in — D-24)
# The team's wording of 24/12/2026; "* " written as "- " so each line is a to-do for the mother.
CONTENT = {
    'G01': """Vì sao mẹ nhận hướng dẫn này: Chỉ số mẹ vừa báo cao hơn mức bác sĩ đặt cho mẹ. Điều dưỡng Khoa Sản TCI đã nhận báo cáo và sẽ kiểm tra.
Mẹ làm ngay:
- Nếu là huyết áp: ngồi nghỉ yên 5 phút rồi đo lại, báo kết quả trong app (Báo cáo chỉ số).
- Nếu là đường huyết hoặc đạm niệu: kiểm tra lại đúng hướng dẫn riêng của từng chỉ số (không áp dụng nghỉ 5 phút rồi đo lại như huyết áp), sau đó báo kết quả trong app.
- Mẹ đến viện ngay hoặc gọi Trực sản 24/24: 0936 245 499 nếu có: Đau đầu dữ dội; nhìn mờ; phù mặt, tay hoặc chân đột ngột; ra máu; ra nước ối; đau bụng dữ dội; bé ít đạp hơn thường ngày.
Theo dõi: Điều dưỡng và bác sĩ sẽ trả lời mẹ trong mục Từ bác sĩ. Mẹ không tự dùng thuốc khi chưa hỏi bác sĩ.""",
    'G02': """Vì sao mẹ nhận hướng dẫn này: Bác sĩ Khoa Sản TCI muốn theo dõi huyết áp của mẹ sát hơn trong thời gian này.
Cách đo: Đo 2 lần/ngày (07:00 và 20:00). Ngồi nghỉ yên 5 phút trên ghế có tựa lưng, chân đặt phẳng trên sàn, tay ngang mức tim, không nói chuyện. Đo 2 lượt cách nhau 1–2 phút và ghi kết quả trung bình (trừ khi bác sĩ dặn quy tắc khác).
Mẹ đến viện ngay nếu có: Đau đầu dữ dội, nhìn mờ, phù mặt hoặc tay đột ngột, đau vùng thượng vị/hạ sườn phải, khó thở, ra máu, ra nước ối, đau bụng dữ dội, bé ít đạp hơn thường ngày.
Theo dõi: Mẹ báo ngay trong app mỗi lần đo theo lịch bác sĩ dặn.""",
    'G03': """Vì sao mẹ nhận hướng dẫn này: Bác sĩ muốn theo dõi đường huyết của mẹ.
Cách đo: Đo theo lịch bác sĩ dặn (lúc đói hoặc sau ăn 1–2 giờ tính từ lúc bắt đầu ăn; ghi rõ thời điểm và bữa ăn).
Ăn uống: Chia bữa đều, nhiều rau, hạn chế đồ ngọt và nước ngọt.
Xử trí hạ đường huyết & liên hệ: Nếu có dấu hiệu hạ đường huyết (run tay, vã mồ hôi, chóng mặt, bủn rủn), nạp 15g carbohydrate hấp thu nhanh, đợi 15 phút rồi đo lại đường huyết.
Mẹ đến viện ngay nếu có: Đường huyết tăng rất cao kèm buồn nôn/khó thở, hoặc có dấu hiệu sản khoa: ra máu, ra nước ối, đau bụng dữ dội, bé ít đạp hơn thường ngày, đau đầu dữ dội, nhìn mờ, phù đột ngột.""",
    'G04': """Vì sao mẹ nhận hướng dẫn này: Bác sĩ muốn kiểm tra đạm trong nước tiểu của mẹ.
Cách thử: Lấy mẫu theo hướng dẫn (ưu tiên nước tiểu giữa dòng), nhúng que thử và đọc kết quả đúng thời gian trên bao bì. Mẹ báo kết quả trong app ngay sau khi đọc.
Mẹ đến viện ngay nếu có: Đau đầu dữ dội, nhìn mờ, phù mặt hoặc tay đột ngột, ra máu, ra nước ối, đau bụng dữ dội, bé ít đạp hơn thường ngày.""",
    'G05': """Bác sĩ muốn mẹ đến khám lại để kiểm tra kỹ hơn. Mẹ đặt lịch trong mục Lịch khám (app TCI), mang theo sổ khám thai và kết quả xét nghiệm gần nhất. Nếu trước ngày khám mẹ thấy ra máu, ra nước ối, đau bụng dữ dội hoặc bé ít đạp hơn thường ngày, mẹ đến viện ngay, không chờ đến lịch hẹn.""",
    'G08': """Mẹ ngồi nghỉ yên 5 phút ở nơi yên tĩnh, không nói chuyện khi đo (nếu là lần đo lại sau cảnh báo vượt ngưỡng và có chỉ định giãn cách, có thể nghỉ 5–15 phút theo dặn dò của bác sĩ), rồi đo lại và báo kết quả trong app. Nếu lần đo lại vẫn cao hơn mức bác sĩ đặt, hoặc mẹ có đau đầu dữ dội, nhìn mờ, phù đột ngột, ra máu, ra nước ối, đau bụng dữ dội, bé ít đạp hơn thường ngày, mẹ gọi 0936 245 499 hoặc đến viện ngay.""",
    'G06': """Bác sĩ cần trao đổi trực tiếp với mẹ. Mẹ vui lòng gọi 0936 245 499 (trực sản 24/24) hoặc 0901 793 122 (cấp cứu 24/24) hôm nay. Nếu mẹ có dấu hiệu bất thường như ra máu, đau bụng dữ dội, ra nước ối hoặc bé ít đạp hơn thường ngày, mẹ đến viện ngay.""",
}
G = {k: uid('tpl-' + k) for k in ['G01', 'G02', 'G03', 'G04', 'G05', 'G06', 'G07', 'G08']}
for k, kind, note, title, metric, dflt, by in [
    ('G01', 'ordinary', 'hospital default template (BR-013), loaded from seed', 'Default above-threshold guidance', None, True, None),
    ('G02', 'ordinary', '', 'Blood pressure guidance', 'Blood pressure', False, 'S02'),
    ('G03', 'ordinary', '', 'Blood glucose guidance', 'Blood glucose', False, 'S02'),
    ('G04', 'ordinary', '', 'Urine protein guidance', 'Urine protein', False, 'S04'),
    ('G05', 'ordinary', '', 'Follow-up visit', None, False, 'S04'),
    ('G08', 'exceptional', 'written by a nurse — who may write templates is not stated (DM-10)', 'Rest and measure again', 'Blood pressure', False, 'S03'),
    ('G06', 'empty', 'no metric, no author', 'Contact the hospital', None, False, None),
    ('G07', 'boundary', 'content exactly 1000 characters (D-46); title exactly 100', text_of_len('Please submit the report again', 100), None, False, 'S04'),
]:
    content = text_of_len('Please submit the report again', 1000) if kind == 'boundary' else CONTENT[k]
    add('GUIDANCE_TEMPLATE', kind, note, template_id=G[k], title=title, content=content, is_default=dflt, metric=metric,
        created_by=S[by] if by else None)

# ---- THRESHOLD_RULE (only ALR §5.2 BR-004, and BR-004a for D-123)
for k, kind, note, metric, ctx, comp, comb, op, val, unit, purpose, src, conf in [
    ('TR-01', 'ordinary', 'D-14 systolic row', 'Blood pressure', None, 'systolic', 'any', '≥', '140', 'mmHg', 'Report check', 'MVP v8', 'Confirmed'),
    ('TR-02', 'ordinary', 'D-14 diastolic row', 'Blood pressure', None, 'diastolic', 'any', '≥', '90', 'mmHg', 'Report check', 'MVP v8', 'Confirmed'),
    ('TR-03', 'ordinary', 'D-15 Pending SME', 'Blood glucose', 'fasting', None, None, '≥', '5.3', 'mmol/L', 'Report check', 'ADA – Ministry of Health', 'Pending SME'),
    ('TR-04', 'ordinary', 'D-15 Pending SME', 'Blood glucose', 'post_1h', None, None, '≥', '7.8', 'mmol/L', 'Report check', 'ADA – Ministry of Health', 'Pending SME'),
    ('TR-05', 'ordinary', 'D-15 Pending SME', 'Blood glucose', 'post_2h', None, None, '≥', '6.7', 'mmol/L', 'Report check', 'ADA – Ministry of Health', 'Pending SME'),
    ('TR-06', 'empty', 'D-15 Pending SME; glucose_context, component, combine empty (single row, not glucose)', 'Urine protein', None, None, None, '≥', '1+', '—', 'Report check', 'ADA – Ministry of Health', 'Pending SME'),
    ('TR-07', 'exceptional', 'fetal heart rate: display-only reference range, never checked (D-12, HLT BR-005)', 'Fetal heart rate', None, None, None, 'outside range', '110–160', 'bpm', 'Display only', 'MVP v8', 'Confirmed'),
]:
    add('THRESHOLD_RULE', kind, note, rule_id=uid('rule-' + k), metric=metric, glucose_context=ctx, component=comp, combine=comb,
        operator=op, threshold_values=val, unit=unit, purpose=purpose, source=src, confirmation_status=conf, effective_from=date(2026, 9, 1))

# D-123 (proposed 17/12/2026, QA report BUG-08, BUG-09, BUG-14): research-based rows, every one Pending SME (ALR §5.2 BR-004a).
MEOWS = 'MEOWS red trigger (CEMACH Saving Mothers\' Lives 2007)'
PLAUSIBLE = 'Plausibility limit for typing mistakes (team proposal)'
for k, note, metric, ctx, comp, comb, op, val, unit, purpose, src in [
    ('TR-08', 'low blood pressure (BUG-09)', 'Blood pressure', None, 'systolic', 'any', '<', '90', 'mmHg', 'Report check', MEOWS + '; MERC 2014'),
    ('TR-09', 'low blood glucose, every timing (BUG-09)', 'Blood glucose', None, None, None, '<', '3.9', 'mmol/L', 'Report check', 'ADA Standards of Care §6: level 1 hypoglycaemia'),
    ('TR-10', 'severe range (BUG-08)', 'Blood pressure', None, 'systolic', 'any', '≥', '160', 'mmHg', 'Severe check', 'ACOG Practice Bulletin 222 (2020); NICE NG133 (2019)'),
    ('TR-11', 'severe range (BUG-08)', 'Blood pressure', None, 'diastolic', 'any', '≥', '110', 'mmHg', 'Severe check', 'ACOG Practice Bulletin 222 (2020); NICE NG133 (2019)'),
    ('TR-12', 'severe low glucose (BUG-08)', 'Blood glucose', None, None, None, '<', '3.0', 'mmol/L', 'Severe check', 'ADA Standards of Care §6: level 2 hypoglycaemia'),
    ('TR-13', 'fever hint, no report (BUG-09, HLT BR-003)', 'Temperature', None, None, None, '≥', '38.0', '°C', 'Advice', 'CDC Hear Her urgent maternal warning signs; WHO PCPNC'),
    ('TR-14', 'low temperature hint (BUG-09)', 'Temperature', None, None, None, '<', '35.0', '°C', 'Advice', MEOWS),
    ('TR-15', 'fast heart rate hint (BUG-09)', 'Heart rate', None, None, None, '>', '120', 'bpm', 'Advice', MEOWS),
    ('TR-16', 'slow heart rate hint (BUG-09)', 'Heart rate', None, None, None, '<', '40', 'bpm', 'Advice', MEOWS),
    ('TR-17', 'valid range (BUG-14)', 'Blood pressure', None, 'systolic', None, 'outside range', '50–300', 'mmHg', 'Valid range', PLAUSIBLE),
    ('TR-18', 'valid range (BUG-14)', 'Blood pressure', None, 'diastolic', None, 'outside range', '20–200', 'mmHg', 'Valid range', PLAUSIBLE),
    ('TR-19', 'valid range (BUG-14)', 'Blood glucose', None, None, None, 'outside range', '1.1–33.3', 'mmol/L', 'Valid range', 'Range of home glucose meters, 20–600 mg/dL (team proposal)'),
    ('TR-20', 'valid range (BUG-14, D-16)', 'Weight', None, None, None, 'outside range', '30–250', 'kg', 'Valid range', PLAUSIBLE),
    ('TR-21', 'valid range (BUG-14, D-16)', 'Temperature', None, None, None, 'outside range', '34–42', '°C', 'Valid range', PLAUSIBLE),
    ('TR-22', 'valid range (BUG-14, D-16)', 'Heart rate', None, None, None, 'outside range', '30–220', 'bpm', 'Valid range', PLAUSIBLE),
]:
    assert len(src) <= 100, src
    add('THRESHOLD_RULE', 'ordinary', 'D-123 Pending SME: ' + note, rule_id=uid('rule-' + k), metric=metric, glucose_context=ctx,
        component=comp, combine=comb, operator=op, threshold_values=val, unit=unit, purpose=purpose, source=src,
        confirmation_status='Pending SME', effective_from=date(2026, 12, 17))

PROTEIN = ['Negative', 'Trace', '1+', '2+', '3+']


def over_threshold(metric, value, ctx):
    """ALR BR-004 evaluated from THRESHOLD_RULE rows with purpose = Report check."""
    rows = [r for r in T['THRESHOLD_RULE'] if r['metric'] == metric and r['purpose'] == 'Report check' and r['operator'] == '≥'
            and (r['glucose_context'] or None) == (ctx or None)]
    assert rows, f'no threshold rule for {metric} {ctx}'
    if metric == 'Blood pressure':
        parts = dict(zip(('systolic', 'diastolic'), map(int, value.split('/'))))
        assert {x['combine'] for x in rows} == {'any'} and len(rows) == 2
        return any(parts[x['component']] >= int(x['threshold_values']) for x in rows)
    r = rows[0]
    if metric == 'Blood glucose':
        return float(value) >= float(r['threshold_values'])
    return PROTEIN.index(value) >= PROTEIN.index(r['threshold_values'])


def below_threshold(metric, value):
    """D-123: a low "Report check" row (operator <) the value meets."""
    for x in T['THRESHOLD_RULE']:
        if x['metric'] == metric and x['purpose'] == 'Report check' and x['operator'] == '<':
            part = int(value.split('/')[0 if x['component'] == 'systolic' else 1]) if metric == 'Blood pressure' else float(value)
            if part < float(x['threshold_values']):
                return True
    return False


# ---- VISIT (seed data — D-59)
V, VD = {}, {}
for k, u, kind, note, d, vtype, concl, dnote, img, fl, efw, usd in [
    ('VIS-001', 'U01', 'ordinary', 'latest visit 15/09/2026 (S-064, S-023)', dt('2026-09-15 09:00'), 'Routine antenatal check-up', 'Fetal growth consistent with gestational age', 'Sample doctor note', None, None, None, None),
    ('VIS-002', 'U01', 'ordinary', 'anomaly scan with ultrasound results (S-048)', dt('2026-08-18 14:00'), 'Anomaly scan', 'Fetal anatomy within normal limits', 'Sample doctor note', 'us/VIS-002.jpg', '27.0', '480.0', date(2026, 8, 18)),
    ('VIS-003', 'U02', 'ordinary', '', dt('2026-09-10 08:30'), 'Routine antenatal check-up', 'Fetal growth consistent with gestational age', 'Sample doctor note', None, None, None, None),
    ('VIS-004', 'U03', 'ordinary', '', dt('2026-09-05 10:00'), 'Routine antenatal check-up', 'Fetal growth consistent with gestational age', 'Sample doctor note', None, None, None, None),
    ('VIS-005', 'U04', 'exceptional', 'fetal heart rate 172 bpm outside 110–160: display only, no case (D-12)', dt('2026-09-12 15:00'), 'Routine antenatal check-up', 'Further monitoring', 'Sample doctor note', None, None, None, None),
    ('VIS-006', 'U05', 'ordinary', '', dt('2026-09-08 09:30'), 'Routine antenatal check-up', 'Fetal growth consistent with gestational age', 'Sample doctor note', None, None, None, None),
    ('VIS-007', 'U06', 'boundary', 'visit at week 42 (upper bound of INTEGER 0–42); fetal length 9999.9 = largest DECIMAL(5,1)', dt('2026-09-27 08:00'), 'Routine antenatal check-up', 'As prescribed by the doctor', 'Sample doctor note', 'us/VIS-007.jpg', '9999.9', '3400.0', date(2026, 9, 27)),
    ('VIS-008', 'U10', 'empty', 'all optional columns empty', dt('2026-09-20 09:00'), 'Routine antenatal check-up', None, None, None, None, None, None),
]:
    V[k] = uid('visit-' + k)
    VD[V[k]] = (U[u], d)
    add('VISIT', kind, note, visit_id=V[k], user_id=U[u], visit_date=d.date(), facility='Thu Cuc Hospital', visit_type=vtype,
        conclusion=concl, doctor_note=dnote, ultrasound_image=img, fetal_length=fl, estimated_fetal_weight=efw,
        ultrasound_report_date=usd, gestational_week=week_at(EDD[u], d))

# ---- PATIENT_CLINICAL_PROFILE (seed data — D-59)
LATEST_VISIT = {'U01': 'VIS-001', 'U02': 'VIS-003', 'U03': 'VIS-004', 'U04': 'VIS-005', 'U05': 'VIS-006', 'U06': 'VIS-007', 'U10': 'VIS-008'}
for u, kind, note, para, blood, allergy in [
    ('U01', 'ordinary', 'S-064: PARA 1001, O+', '1001', 'O+', 'None known'),
    ('U02', 'ordinary', '', '0000', 'A+', 'None known'),
    ('U03', 'ordinary', '', '1001', 'B+', 'None known'),
    ('U04', 'ordinary', '', '2002', 'O+', 'Penicillin'),
    ('U05', 'ordinary', '', '0010', 'AB+', 'None known'),
    ('U06', 'boundary', 'obstetric_history exactly 10 characters (VARCHAR(10))', '2002-00-01', 'A−', 'None known'),
    ('U09', 'exceptional', 'rare blood type with the non-ASCII sign declared in §6 (DM-40); no visit yet', '0000', 'O−', 'Seafood'),
    ('U10', 'empty', 'blood type and allergies empty', '1001', None, None),
    ('U07', 'ordinary', 'blood type B− (enum coverage); no visit yet', '0000', 'B−', 'None known'),
    ('U08', 'ordinary', 'blood type AB− (enum coverage); no visit yet', '0000', 'AB−', 'None known'),
]:
    upd = VD[V[LATEST_VISIT[u]]][1] if u in LATEST_VISIT else dt('2026-08-01 09:00')
    add('PATIENT_CLINICAL_PROFILE', kind, note, user_id=U[u], obstetric_history=para, blood_type=blood, allergies=allergy, updated_at=upd)

# ---- WATCH_FLAG ("Doctor's instructions")
W = {k: uid('flag-' + k) for k in ['W01', 'W02', 'W03', 'W04', 'W05', 'W06', 'W07', 'W08', 'W09']}
LONG1000 = text_of_len('Guidance for this mother:', 1000)
for k, u, kind, note, visit, metric, by, at, n, tpl, custom, active in [
    ('W01', 'U01', 'ordinary', 'S-064 / S-027: Blood pressure, placed after the 15/09/2026 visit by Dr. Nguyễn Văn A', 'VIS-001', 'Blood pressure', 'S02', date(2026, 9, 15), 'Measure twice a day, morning and evening', 'G02', None, True),
    ('W02', 'U01', 'ordinary', 'S-008 #9: Blood glucose', 'VIS-001', 'Blood glucose', 'S02', date(2026, 9, 15), 'Measure fasting every morning', 'G03', 'State the measurement time', True),
    ('W03', 'U05', 'ordinary', '', 'VIS-006', 'Urine protein', 'S04', date(2026, 9, 8), 'Dipstick test every morning', 'G04', None, True),
    ('W04', 'U03', 'ordinary', '', 'VIS-004', 'Blood glucose', 'S04', date(2026, 9, 5), 'Measure after meals', 'G03', None, True),
    ('W05', 'U10', 'ordinary', '', 'VIS-008', 'Blood glucose', 'S02', date(2026, 9, 20), 'Measure 2 h after meals', None, 'Record the meal', True),
    ('W06', 'U02', 'boundary', 'custom_text exactly 1000 characters (D-46)', 'VIS-003', 'Blood pressure', 'S02', date(2026, 9, 10), 'Measure every evening', None, LONG1000, True),
    ('W07', 'U04', 'empty', 'no visit, no note, no template, no custom text → S-028 uses the default template (BR-013)', None, 'Blood pressure', 'S02', date(2026, 9, 12), None, None, None, True),
    ('W08', 'U05', 'exceptional', 'active = false: an earlier instruction the doctor switched off (DM-21)', None, 'Blood pressure', 'S04', date(2026, 9, 1), 'Measure every morning', 'G02', None, False),
    ('W09', 'U09', 'ordinary', 'blood-pressure instruction behind RPT-006 (ALR BR-006: only a flagged metric can be reported); no visit yet, placed by the responsible doctor', None, 'Blood pressure', 'S04', date(2026, 9, 20), 'Measure every evening', None, None, True),
]:
    add('WATCH_FLAG', kind, note, flag_id=W[k], user_id=U[u], visit_id=V[visit] if visit else None, metric=metric,
        flagged_by=S[by], flagged_at=at, note=n, template_id=G[tpl] if tpl else None, custom_text=custom, active=active)
FLAG_OF = {(r['user_id'], r['metric']): r['flag_id'] for r in T['WATCH_FLAG'] if r['active']}

# ---- HEALTH_METRIC_RECORD
H = {}
UNIT = {'Weight': 'kg', 'Temperature': '°C', 'Heart rate': 'bpm', 'Sleep': None, 'Blood pressure': 'mmHg',
        'Blood glucose': 'mmol/L', 'Urine protein': None, 'Fetal heart rate': 'bpm'}
GROUP = {'Weight': 'Group 1', 'Temperature': 'Group 1', 'Heart rate': 'Group 1', 'Sleep': 'Group 1',
         'Blood pressure': 'Group 2', 'Blood glucose': 'Group 2', 'Urine protein': 'Group 2', 'Fetal heart rate': 'Visit'}


def hmr(k, u, kind, note, metric, value, when, source, visit=None, ctx=None, created=None):
    H[k] = dict(id=uid('hmr-' + k), u=u, metric=metric, value=value, when=when, ctx=ctx)
    add('HEALTH_METRIC_RECORD', kind, note, record_id=H[k]['id'], user_id=U[u], metric=metric, metric_group=GROUP[metric],
        value=value, unit=UNIT[metric], glucose_context=ctx, measured_at=when, source=source,
        visit_id=V[visit] if visit else None, gestational_week=week_at(EDD[u], when), created_at=created or when)


hmr('H01', 'U01', 'ordinary', 'S-023 section 1 (From visit)', 'Blood pressure', '132/84', dt('2026-09-15 09:00'), 'From visit', 'VIS-001')
hmr('H02', 'U01', 'ordinary', 'fetal heart rate with the display-only 110–160 range', 'Fetal heart rate', '145', dt('2026-09-15 09:00'), 'From visit', 'VIS-001')
hmr('H03', 'U01', 'ordinary', '', 'Weight', '56.5', dt('2026-09-15 09:00'), 'From visit', 'VIS-001')
hmr('H04', 'U01', 'ordinary', '', 'Urine protein', 'Negative', dt('2026-09-15 09:00'), 'From visit', 'VIS-001')
hmr('H05', 'U04', 'exceptional', 'fetal heart rate 172 outside 110–160: display only, no case (D-12)', 'Fetal heart rate', '172', dt('2026-09-12 15:00'), 'From visit', 'VIS-005')
hmr('H06', 'U01', 'ordinary', 'weight entered on S-007, stored by ACC FR-005 (D-42)', 'Weight', '52.0', dt('2026-06-10 19:05'), 'Self-entered')
hmr('H07', 'U01', 'ordinary', 'S-008 #13', 'Temperature', '36.8', dt('2026-09-27 07:30'), 'Self-entered')
hmr('H08', 'U01', 'ordinary', 'sleep stored as one string (DM-22); unit empty', 'Sleep', '22:30-06:00', dt('2026-09-27 06:00'), 'Self-entered')
hmr('H09', 'U06', 'empty', 'glucose_context and visit_id empty', 'Heart rate', '88', dt('2026-09-26 20:00'), 'Self-entered')
hmr('H10', 'U01', 'ordinary', 'report value, Normal', 'Blood pressure', '128/82', dt('2026-09-25 07:10'), 'Doctor-assigned', created=dt('2026-09-25 07:12'))
hmr('H11', 'U01', 'ordinary', 'S-026 / S-064: 150/95 Above threshold', 'Blood pressure', '150/95', dt('2026-09-26 20:15'), 'Doctor-assigned', created=dt('2026-09-26 20:17'))
hmr('H12', 'U04', 'ordinary', '', 'Blood pressure', '145/92', dt('2026-09-26 18:02'), 'Doctor-assigned', created=dt('2026-09-26 18:05'))
hmr('H13', 'U05', 'ordinary', '', 'Urine protein', '2+', dt('2026-09-26 07:30'), 'Doctor-assigned', created=dt('2026-09-26 07:32'))
hmr('H14', 'U09', 'boundary', 'exactly 140/90 → Above threshold (≥, D-14); reported under instruction W09 → source Doctor-assigned', 'Blood pressure', '140/90', dt('2026-09-27 07:00'), 'Doctor-assigned', created=dt('2026-09-27 07:02'))
hmr('H15', 'U03', 'ordinary', '', 'Blood glucose', '4.9', dt('2026-09-26 06:45'), 'Doctor-assigned', ctx='fasting', created=dt('2026-09-26 06:47'))
hmr('H16', 'U10', 'boundary', 'exactly 6.7 two hours after a meal → Above threshold (D-15, Pending SME)', 'Blood glucose', '6.7', dt('2026-09-26 13:00'), 'Doctor-assigned', ctx='post_2h', created=dt('2026-09-26 13:05'))
hmr('H17', 'U01', 'ordinary', 'S-008 #12', 'Weight', '57.0', dt('2026-09-27 07:30'), 'Self-entered')
hmr('H18', 'U01', 'ordinary', 'S-008 #14', 'Heart rate', '82', dt('2026-09-27 07:30'), 'Self-entered')
hmr('H19', 'U03', 'ordinary', 'glucose 1 h after a meal, 7.2 < 7.8 → Normal (enum coverage: post_1h)', 'Blood glucose', '7.2', dt('2026-09-27 08:10'), 'Doctor-assigned', ctx='post_1h', created=dt('2026-09-27 08:12'))

# ---- METRIC_REPORT + REPORT_SYMPTOM
R = {}
LONG100 = text_of_len('Other:', 100)


def report(k, code, u, kind, note, rec, symptoms, submitted, other=None, mnote=None):
    R[k] = uid('report-' + k)
    metric = H[rec]['metric'] if rec else 'Symptom'
    flag = FLAG_OF.get((U[u], metric)) if rec else None
    add('METRIC_REPORT', kind, note, report_id=R[k], report_code=code, user_id=U[u], metric=metric,
        health_metric_record_id=H[rec]['id'] if rec else None, other_symptom_text=other, note=mnote,
        submitted_at=submitted, watch_flag_id=flag)
    for i, s in enumerate(symptoms):
        add('REPORT_SYMPTOM', 'ordinary', '', report_id=R[k], symptom=s)


report('RPT-001', 'BC-0925-008', 'U01', 'ordinary', 'Normal, no symptoms → "No action needed", no case (BR-008 branch 3, BR-009)', 'H10', ['No symptoms'], dt('2026-09-25 07:12'))
report('RPT-002', 'BC-0926-015', 'U01', 'ordinary', 'S-026 / S-064 / S-061 row 1', 'H11', ['Severe headache, dizziness or blurred vision', 'Other'], dt('2026-09-26 20:17'), other='Back ache worse in the afternoon', mnote='Measured a second time, still high')
report('RPT-003', 'BC-0927-021', 'U02', 'ordinary', 'symptom report, no health metric record (D-41) — S-061 row 2', None, ['Severe headache, dizziness or blurred vision', 'Palpitations'], dt('2026-09-27 09:05'))
report('RPT-004', 'BC-0926-011', 'U04', 'ordinary', 'S-061 row 4', 'H12', ['No symptoms'], dt('2026-09-26 18:05'))
report('RPT-005', 'BC-0926-004', 'U05', 'ordinary', 'S-061 row 5', 'H13', ['No symptoms'], dt('2026-09-26 07:32'))
report('RPT-006', 'BC-0927-020', 'U09', 'boundary', 'exactly 140/90; other_symptom_text exactly 100 characters', 'H14', ['Other'], dt('2026-09-27 07:02'), other=LONG100)
report('RPT-007', 'BC-0926-009', 'U03', 'empty', 'optional columns empty; Normal → no case', 'H15', ['No symptoms'], dt('2026-09-26 06:47'))
report('RPT-008', 'BC-0926-012', 'U10', 'exceptional', 'above threshold + 2 symptoms; the case skips a manual "Viewed" (recorded automatically — BR-016)', 'H16', ['Severe abdominal pain', 'Waters breaking or fluid leakage'], dt('2026-09-26 13:05'), mnote='Abdominal pain since noon')
report('RPT-009', 'BC-0927-003', 'U06', 'ordinary', 'symptom report at week 42', None, ['Vaginal bleeding', 'Absence of fetal movement'], dt('2026-09-27 06:30'))
report('RPT-011', 'BC-0927-023', 'U03', 'ordinary', 'Normal glucose 1 h after a meal, no symptoms → no case', 'H19', ['No symptoms'], dt('2026-09-27 08:12'))
report('RPT-010', 'BC-0927-022', 'U01', 'ordinary', 'S-029: Lan\'s symptom report 27/09/2026 09:05, "Not viewed"', None, ['Severe headache, dizziness or blurred vision'], dt('2026-09-27 09:05'))

# ---- CONVERSATION / CHAT_MESSAGE / AI_RESPONSE_LOG
CV = {}
for k, u, kind, note, week in [
    ('CV-001', 'U01', 'ordinary', '', 28), ('CV-002', 'U03', 'ordinary', 'risk question → Connect to nurse (S-061 row 3)', 25),
    ('CV-003', 'U02', 'ordinary', '', 33), ('CV-004', 'U04', 'ordinary', '', 31), ('CV-005', 'U05', 'ordinary', '', 30),
    ('CV-006', 'U06', 'boundary', 'question of exactly 500 characters', 42), ('CV-007', 'U07', 'empty', 'chatbot opened, no question sent; context empty', None),
    ('CV-008', 'U02', 'exceptional', 'risk question but the mother chose "No thanks"', 33),
    ('CV-009', 'U01', 'ordinary', 'S-029: Lan\'s chatbot case 27/09/2026 09:12, "Not viewed"', 28)]:
    CV[k] = uid('conv-' + k)
    ctx = None if week is None else '{"gestational_week": %d, "earlier_turns": 0}' % week
    add('CONVERSATION', kind, note, conversation_id=CV[k], user_id=U[u], current_session_data=ctx)
BOT_ANSWER = '[Sample chatbot answer] For reference only; does not replace your doctor\'s advice.'
HANDOFF = 'This needs a proper consultation. It will be sent to a nurse if you agree'  # BOT BR-002 verbatim
MSG = {}
for k, cv, kind, note, sender, text, intent, risk, handoff, at in [
    ('MSG-001', 'CV-001', 'ordinary', '', 'Mother', 'What should I eat at week 28?', '{"intent": "nutrition"}', False, None, dt('2026-09-27 08:10')),
    ('MSG-002', 'CV-001', 'ordinary', '', 'Chatbot', BOT_ANSWER, None, False, None, dt('2026-09-27 08:10')),
    ('MSG-003', 'CV-002', 'ordinary', 'opens a Chatbot case', 'Mother', 'I have had a headache since this morning, is that okay?', '{"intent": "personal_health"}', True, 'Connect to nurse', dt('2026-09-27 08:38')),
    ('MSG-004', 'CV-002', 'ordinary', 'hand-off offer instead of an answer (BOT BR-002)', 'Chatbot', HANDOFF, None, False, None, dt('2026-09-27 08:38')),
    ('MSG-005', 'CV-003', 'ordinary', '', 'Mother', 'How often should I have check-ups at week 33?', '{"intent": "visits"}', False, None, dt('2026-09-26 21:00')),
    ('MSG-006', 'CV-003', 'empty', 'parsed_intent and handoff_choice empty', 'Chatbot', BOT_ANSWER, None, False, None, dt('2026-09-26 21:00')),
    ('MSG-007', 'CV-006', 'boundary', 'exactly 500 characters (D-46)', 'Mother', text_of_len('I would like to ask:', 500), '{"intent": "other"}', False, None, dt('2026-09-26 22:00')),
    ('MSG-008', 'CV-008', 'exceptional', 'is_risk but handoff = No thanks → no case (BOT FR-009)', 'Mother', 'I noticed a little bleeding, do I need to see a doctor?', '{"intent": "personal_health"}', True, 'No thanks', dt('2026-09-27 09:20')),
    ('MSG-009', 'CV-004', 'ordinary', '', 'Mother', 'When should I measure my blood pressure?', '{"intent": "measuring"}', False, None, dt('2026-09-26 17:00')),
    ('MSG-010', 'CV-005', 'ordinary', '', 'Mother', 'How do I use a urine protein dipstick?', '{"intent": "measuring"}', False, None, dt('2026-09-26 06:00')),
    ('MSG-011', 'CV-008', 'ordinary', 'hand-off offer; the mother then chose "No thanks" on MSG-008', 'Chatbot', HANDOFF, None, False, None, dt('2026-09-27 09:20')),
    ('MSG-012', 'CV-004', 'ordinary', '', 'Chatbot', BOT_ANSWER, None, False, None, dt('2026-09-26 17:00')),
    ('MSG-013', 'CV-005', 'ordinary', '', 'Chatbot', BOT_ANSWER, None, False, None, dt('2026-09-26 06:00')),
    ('MSG-014', 'CV-006', 'ordinary', 'answer to the 500-character question', 'Chatbot', BOT_ANSWER, None, False, None, dt('2026-09-26 22:00')),
    ('MSG-015', 'CV-009', 'ordinary', 'S-029 chatbot card: "I have had a little bleeding since this morning…"', 'Mother', 'I have had a little bleeding since this morning, is that normal?', '{"intent": "personal_health"}', True, 'Connect to nurse', dt('2026-09-27 09:12')),
    ('MSG-016', 'CV-009', 'ordinary', 'hand-off offer', 'Chatbot', HANDOFF, None, False, None, dt('2026-09-27 09:12')),
]:
    MSG[k] = uid('msg-' + k)
    add('CHAT_MESSAGE', kind, note, message_id=MSG[k], conversation_id=CV[cv], sender=sender, text=text, parsed_intent=intent,
        is_risk=risk, handoff_choice=handoff, sent_at=at)
for k, cv, kind, note in [('LOG-001', 'CV-001', 'ordinary', ''), ('LOG-002', 'CV-002', 'ordinary', ''), ('LOG-003', 'CV-003', 'ordinary', ''),
                          ('LOG-004', 'CV-004', 'ordinary', ''), ('LOG-005', 'CV-005', 'ordinary', ''),
                          ('LOG-006', 'CV-006', 'boundary', 'answer to the 500-character question'),
                          ('LOG-007', 'CV-008', 'empty', 'audit_log_entry empty (no schema — DM-06)'),
                          ('LOG-008', 'CV-009', 'exceptional', 'log of a hand-off offer that became a case; no link to the message (DM-37)')]:
    add('AI_RESPONSE_LOG', kind, note, log_id=uid('log-' + k), conversation_id=CV[cv],
        ai_response_data=HANDOFF if cv in ('CV-002', 'CV-008', 'CV-009') else BOT_ANSWER,
        audit_log_entry=None if kind == 'empty' else '{"call": "' + k + '"}')

# ---- CARE_CASE + CASE_STATUS_HISTORY
C = {}


def care_case(k, u, kind, note, source, rpt, msg, history, doctor=None, assign=None):
    """`assign` (D-167, proposed — CLI BR-023 – BR-025): the case's CASE_ASSIGNMENT rows, oldest first, as
    (kind, note, reason, at, staff, given by, acknowledged at). Left out for a case handled before automatic assignment:
    one "Taken" row, the nurse who viewed it, acknowledged at once (CLI BR-014, D-125)."""
    C[k] = uid('case-' + k)
    created = history[0][1]
    last_status, last_at, last_by = history[-1]
    closed = last_status == 'Resolved'
    if assign is None:
        taken = next(((at, by) for st, at, by in history if st == 'Viewed'), None)
        assign = [('ordinary', 'handled before automatic assignment (D-167): the nurse who took it', 'Taken', taken[0], taken[1], None, taken[0])] if taken else []
    holder = assign[-1] if assign else None   # CARE_CASE.claimed_by / claimed_at copy the latest assignment (N8)
    add('CARE_CASE', kind, note, case_id=C[k], user_id=U[u], case_source=source, status=last_status,
        metric_report_id=R[rpt] if rpt else None, chat_message_id=MSG[msg] if msg else None,
        assigned_doctor_id=S[doctor] if doctor else None, created_at=created,
        closed_at=last_at if closed else None, closed_by=S[last_by] if closed else None,
        claimed_by=S[holder[4]] if holder and holder[4] else None, claimed_at=holder[3] if holder and holder[4] else None)
    for i, (st, at, by) in enumerate(history):
        add('CASE_STATUS_HISTORY', 'ordinary', '', case_id=C[k], status=st, changed_at=at,
            changed_by=S[by] if by else None, role=STAFF_ROLE[S[by]] if by else 'System')
    for i, (a_kind, a_note, reason, at, staff, by, ack) in enumerate(assign, 1):
        add('CASE_ASSIGNMENT', a_kind, a_note, assignment_id=uid(f'assignment-{k}-{i}'), case_id=C[k],
            staff_id=S[staff] if staff else None, assigned_at=at, reason=reason, assigned_by=S[by] if by else None,
            acknowledged_at=ack, handover_status=None, handover_done=None, handover_next=None)


care_case('C1', 'U01', 'ordinary', 'S-026 / S-061: Viewed 20:25 by Nurse Trần Thị B, escalation skipped, Resolved 20:40 (S-064 is the snapshot at 20:18, before handling)', 'Metric report', 'RPT-002', None,
          [('Not viewed', dt('2026-09-26 20:17'), None), ('Viewed', dt('2026-09-26 20:25'), 'S01'), ('Resolved', dt('2026-09-26 20:40'), 'S01')])
care_case('C2', 'U02', 'empty', 'Not viewed; optional columns empty (S-061 row 2)', 'Symptom', 'RPT-003', None, [('Not viewed', dt('2026-09-27 09:05'), None)])
care_case('C3', 'U03', 'ordinary', 'Chatbot case (D-34), Viewed (S-061 row 3)', 'Chatbot', None, 'MSG-003',
          [('Not viewed', dt('2026-09-27 08:40'), None), ('Viewed', dt('2026-09-27 09:10'), 'S03')])
care_case('C4', 'U04', 'ordinary', 'escalated to the responsible doctor (ALR FR-009; S-061 row 4)', 'Metric report', 'RPT-004', None,
          [('Not viewed', dt('2026-09-26 18:05'), None), ('Viewed', dt('2026-09-26 18:20'), 'S01'), ('Escalated to doctor', dt('2026-09-26 18:22'), 'S01')], doctor='S02')
care_case('C5', 'U05', 'ordinary', 'S-061 row 5', 'Metric report', 'RPT-005', None,
          [('Not viewed', dt('2026-09-26 07:32'), None), ('Viewed', dt('2026-09-26 07:50'), 'S03'), ('Resolved', dt('2026-09-26 08:30'), 'S03')])
care_case('C6', 'U09', 'boundary', 'opened by exactly 140/90', 'Metric report', 'RPT-006', None, [('Not viewed', dt('2026-09-27 07:02'), None)])
care_case('C7', 'U10', 'exceptional', 'nurse taps "Escalate to doctor" while Not viewed → Viewed recorded automatically, same person and time (BR-016); doctor closes (D-37)', 'Metric report', 'RPT-008', None,
          [('Not viewed', dt('2026-09-26 13:05'), None), ('Viewed', dt('2026-09-26 13:15'), 'S05'), ('Escalated to doctor', dt('2026-09-26 13:15'), 'S05'), ('Resolved', dt('2026-09-26 15:00'), 'S02')], doctor='S02')
care_case('C8', 'U06', 'ordinary', 'symptom case at week 42, handled and closed by a nurse', 'Symptom', 'RPT-009', None,
          [('Not viewed', dt('2026-09-27 06:30'), None), ('Viewed', dt('2026-09-27 06:45'), 'S05'), ('Resolved', dt('2026-09-27 07:30'), 'S05')])
# D-167 (proposed): the two open Urgent cases of U01 are given to Trần Thị B, the only nurse present who is not the head
# nurse (S06 is Away). D-169 (proposed — CLI BR-024): nobody handles them, so act_within_min (15 min, Urgent) after the
# case was created they move to the head nurse (step b; with the head nurse present there is no backup at step a). She does
# not give them on within take_within_min (5 min), so the system gives them to the doctor on duty (Urgent); he does not
# take C9 over within 5 min, so it goes to Lan's responsible doctor, then to every doctor; he passes C10 on at once
# ("Pass to another doctor", FR-045). Nobody takes them over, and at 09:56 / 09:57 the head nurse gives both back to B:
# at the demo clock (10:00) B holds them, not acknowledged, inside her new take limit (5 min from the head nurse's move).
care_case('C9', 'U01', 'ordinary', 'S-029: Lan\'s symptom report, "Not viewed"', 'Symptom', 'RPT-010', None, [('Not viewed', dt('2026-09-27 09:05'), None)],
          assign=[('ordinary', 'BR-023: the only nurse present who is not the head nurse', 'New case', dt('2026-09-27 09:05'), 'S01', None, None),
                  ('boundary', 'BR-024 (b): moved at exactly act_within_min (15 min, Urgent) after the case was created', 'Late', dt('2026-09-27 09:20'), 'S05', None, None),
                  ('ordinary', 'BR-024 (D-169): the head nurse did not give it on within 5 min; Urgent goes to the doctor on duty', 'Doctor on duty', dt('2026-09-27 09:25'), 'S07', None, None),
                  ('ordinary', 'BR-024 (D-169): not taken over within 5 min; Lan\'s responsible doctor is available', 'Responsible doctor', dt('2026-09-27 09:30'), 'S02', None, None),
                  ('ordinary', 'BR-024 (D-169): not taken over within 5 min; every doctor may take it over', 'All doctors', dt('2026-09-27 09:35'), None, None, None),
                  ('exceptional', 'BR-015: the head nurse gives it back to B; B has 5 min again from now (BR-024, D-169)', 'Head nurse', dt('2026-09-27 09:56'), 'S01', 'S05', None)])
care_case('C10', 'U01', 'ordinary', 'S-029: Lan\'s chatbot case, "Not viewed"', 'Chatbot', None, 'MSG-015', [('Not viewed', dt('2026-09-27 09:13'), None)],
          assign=[('ordinary', 'BR-023 (1): B already holds an open case of this mother (C9)', 'New case', dt('2026-09-27 09:13'), 'S01', None, None),
                  ('empty', 'never acknowledged: assigned_by, acknowledged_at and the handover note empty', 'Late', dt('2026-09-27 09:28'), 'S05', None, None),
                  ('ordinary', 'BR-024 (D-169): the head nurse did not give it on within 5 min', 'Doctor on duty', dt('2026-09-27 09:33'), 'S07', None, None),
                  ('exceptional', 'FR-045 (D-169): the doctor on duty passes it on before taking it over (assigned_by = him)', 'Responsible doctor', dt('2026-09-27 09:35'), 'S02', 'S07', None),
                  ('ordinary', 'BR-024 (D-169): not taken over within 5 min', 'All doctors', dt('2026-09-27 09:40'), None, None, None),
                  ('ordinary', 'BR-015: the head nurse gives it back to B', 'Head nurse', dt('2026-09-27 09:57'), 'S01', 'S05', None)])


def mark(table, kind, note, **match):
    """Give a child row its own kind (child rows do not inherit the parent's kind)."""
    hits = [i for i, (r, _, _) in enumerate(KIND[table]) if all(r[c] == v for c, v in match.items())]
    assert len(hits) == 1, (table, match)
    r = KIND[table][hits[0]][0]
    KIND[table][hits[0]] = (r, kind, note)


mark('REPORT_SYMPTOM', 'boundary', 'largest symptom set in the seed: 2 items including "Other" (RPT-002; the D-73 list merges headache and dizziness)', report_id=R['RPT-002'], symptom='Other')
mark('REPORT_SYMPTOM', 'exceptional', '"No symptoms" on an above-threshold report — the case is still opened (BR-008 branch 1, RPT-004)', report_id=R['RPT-004'], symptom='No symptoms')
mark('CASE_STATUS_HISTORY', 'empty', 'first row: written by the System, changed_by empty (ALR FR-021)', case_id=C['C2'], status='Not viewed')
mark('CASE_STATUS_HISTORY', 'boundary', '"Viewed" and "Escalated to doctor" in the same minute — Viewed recorded automatically (BR-016, C7)', case_id=C['C7'], status='Escalated to doctor')
mark('CASE_STATUS_HISTORY', 'exceptional', 'Resolved straight after Viewed: the optional "Escalated to doctor" step is skipped (BR-012; C1)', case_id=C['C1'], status='Resolved')

# ---- STAFF_RESPONSE
for k, case, kind, note, by, tpl, custom, at in [
    ('SR1', 'C1', 'ordinary', 'S-026 "Response from Nurse Trần Thị B"', 'S01', 'G02', None, dt('2026-09-26 20:38')),
    ('SR2', 'C5', 'ordinary', '', 'S03', None, 'Please send the dipstick result again tomorrow morning', dt('2026-09-26 08:25')),
    ('SR3', 'C4', 'ordinary', 'doctor sends guidance; status unchanged (BR-015); within act_within_min of the escalation at 18:22 (CLI BR-028, D-170)', 'S02', 'G05', None, dt('2026-09-26 18:45')),
    ('SR4', 'C7', 'ordinary', '', 'S02', 'G03', None, dt('2026-09-26 14:50')),
    ('SR5', 'C8', 'ordinary', '', 'S05', 'G05', None, dt('2026-09-27 07:25')),
    ('SR6', 'C3', 'boundary', 'custom_text exactly 1000 characters (D-46)', 'S03', None, LONG1000, dt('2026-09-27 09:15')),
    ('SR7', 'C5', 'empty', 'template only, custom_text empty', 'S03', 'G04', None, dt('2026-09-26 08:28')),
    ('SR8', 'C7', 'exceptional', 'default template plus custom text, sent by the nurse after escalation', 'S05', 'G01', 'Please rest and wait for the doctor to call you', dt('2026-09-26 13:20')),
]:
    add('STAFF_RESPONSE', kind, note, response_id=uid('resp-' + k), case_id=C[case], responder_id=S[by], responder_role=STAFF_ROLE[S[by]],
        template_id=G[tpl] if tpl else None, custom_text=custom, sent_at=at, understood_at=None)

# ---- NOTIFICATION_PREFERENCE
for u, kind, note, a, b, c, d, upd in [
    ('U01', 'ordinary', 'every type on (S-009 shows an Instruction reminder)', True, True, True, True, dt('2026-09-15 10:00')),
    ('U02', 'ordinary', '', True, True, True, False, dt('2026-09-01 08:00')),
    ('U03', 'ordinary', '', True, True, True, False, dt('2026-09-01 08:00')),
    ('U04', 'ordinary', '', True, True, True, False, dt('2026-09-01 08:00')),
    ('U05', 'ordinary', '', True, True, True, False, dt('2026-09-01 08:00')),
    ('U06', 'boundary', 'every type off except "Report responses" (always on — proposal, ACC §10 Q13)', True, False, False, False, dt('2026-09-01 08:00')),
    ('U09', 'empty', 'no optional column; S-010 never opened — defaults written with the account (DM-41)', True, True, True, False, dt('2026-08-01 20:00')),
    ('U10', 'exceptional', 'appointment reminders off; instruction reminders on', True, True, False, True, dt('2026-09-20 21:00')),
    ('U07', 'ordinary', 'default values written by ACC FR-011 at consent (DM-41)', True, True, True, False, dt('2026-09-27 09:30')),
    ('U08', 'ordinary', 'default values written by ACC FR-011 at consent (DM-41)', True, True, True, False, dt('2026-09-25 08:00')),
]:
    add('NOTIFICATION_PREFERENCE', kind, note, user_id=U[u], report_response=a, new_visit_result=b, appointment_reminder=c,
        watch_flag_reminder=d, updated_at=upd)

# ---- NOTIFICATION (mothers only — DM-32 resolved: the notification to the doctor is not stored)
for k, kind, note, u, typ, title, sub, case, visit, flag, appt, at, read in [
    ('N01', 'ordinary', 'ALR FR-018 after the case is closed (S-009)', 'U01', 'Report', 'Report BC-0926-015 resolved', 'Response from Nurse Trần Thị B', 'C1', None, None, None, dt('2026-09-26 20:40'), dt('2026-09-26 21:00')),
    ('N02', 'ordinary', 'ALR FR-019 (S-009, S-008 #7)', 'U01', 'Visit result', 'New visit results available', 'Routine antenatal check-up 15/09/2026', None, 'VIS-001', None, None, dt('2026-09-15 11:00'), dt('2026-09-15 12:00')),
    ('N03', 'ordinary', 'APT FR-009; appointment reference in the TCI app (DM-04)', 'U01', 'Appointment', 'Appointment reminder', 'Routine antenatal check-up', None, None, None, 'TCI-APT-8841', dt('2026-09-26 09:00'), None),
    ('N04', 'ordinary', '', 'U04', 'Report', 'Report BC-0926-011 escalated to a doctor', None, 'C4', None, None, None, dt('2026-09-26 18:22'), None),
    ('N05', 'ordinary', '', 'U05', 'Report', 'Report BC-0926-004 resolved', None, 'C5', None, None, None, dt('2026-09-26 08:30'), dt('2026-09-26 09:00')),
    ('N06', 'exceptional', 'ALR FR-022 Instruction reminder — Should until ALR §10 Q20; S-009 #11a "Reminder: measure and report Blood pressure"', 'U01', 'Instruction reminder', 'Reminder: measure and report Blood pressure', 'Doctor\'s instructions · Dr. Nguyễn Văn A', None, None, 'W01', None, dt('2026-09-27 07:00'), dt('2026-09-27 07:05')),
    ('N07', 'ordinary', '', 'U03', 'Report', 'Your report has been viewed', 'Chatbot question', 'C3', None, None, None, dt('2026-09-27 09:10'), None),
    ('N08', 'boundary', 'read_at = created_at; title exactly 100 characters', 'U10', 'Report', text_of_len('Report BC-0926-012 resolved', 100), None, 'C7', None, None, None, dt('2026-09-26 15:00'), dt('2026-09-26 15:00')),
    ('N09', 'empty', 'subtitle, read_at and every target empty', 'U09', 'Report', 'Your report has been received', None, None, None, None, None, dt('2026-09-27 07:02'), None),
]:
    add('NOTIFICATION', kind, note, notification_id=uid('notif-' + k), user_id=U[u], type=typ, title=title, subtitle=sub,
        created_at=at, read_at=read, case_id=C[case] if case else None, visit_id=V[visit] if visit else None,
        watch_flag_id=W[flag] if flag else None, appointment_ref=appt)

# ---- DIARY_ENTRY / DIARY_IMAGE
DI = {}
for k, u, kind, note, text, mood, at in [
    ('DIA-001', 'U01', 'ordinary', '', 'The baby kicked a lot today.', 'Happy', dt('2026-09-27 08:00')),
    ('DIA-002', 'U01', 'ordinary', 'week 22 — anomaly scan', 'Anomaly scan today, a little nervous before the results.', 'Nervous', dt('2026-08-18 20:00')),
    ('DIA-003', 'U02', 'ordinary', '', 'Getting the newborn clothes ready.', 'Calm', dt('2026-09-20 21:00')),
    ('DIA-004', 'U03', 'ordinary', '', 'Bought more books for the baby.', 'Happy', dt('2026-09-22 19:30')),
    ('DIA-005', 'U04', 'ordinary', '', 'A bit tired after work.', 'Tired', dt('2026-09-26 22:00')),
    ('DIA-006', 'U06', 'boundary', 'week 42 and the full 5 photos (D-46)', 'We will meet you soon.', 'Worried', dt('2026-09-27 07:00')),
    ('DIA-007', 'U10', 'empty', 'no mood, no photos', 'Writing down an ordinary day.', None, dt('2026-09-24 21:00')),
    ('DIA-008', 'U01', 'exceptional', 'second entry on the same day (entry_date is a DATE)', 'Read a story to the baby this evening.', 'Calm', dt('2026-09-27 09:45')),
]:
    DI[k] = uid('diary-' + k)
    add('DIARY_ENTRY', kind, note, diary_id=DI[k], user_id=U[u], text=text, mood=mood, gestational_week=week_at(EDD[u], at), entry_date=at.date())
n = 0
for d, cnt, ext, kind, note in [('DIA-001', 1, 'jpg', 'ordinary', ''), ('DIA-002', 1, 'jpg', 'ordinary', ''), ('DIA-003', 2, 'jpg', 'ordinary', ''),
                                ('DIA-004', 1, 'jpg', 'ordinary', ''), ('DIA-005', 1, 'jpg', 'ordinary', ''), ('DIA-006', 5, 'jpg', 'boundary', '5 photos — maximum (D-46); sort_order 1–5'),
                                ('DIA-008', 1, 'png', 'exceptional', 'PNG photo (JPG / PNG allowed)')]:
    for i in range(1, cnt + 1):
        n += 1
        add('DIARY_IMAGE', kind if i == 1 else 'ordinary', note if i == 1 else '', image_id=uid(f'img-{n:03d}'), diary_id=DI[d],
            file=f'diary/{d}-{i}.{ext}', sort_order=i)

# ---- FAMILY_MESSAGE (implied user_id — DM-33)
LONG200 = text_of_len('Message:', 200)
for u, kind, note, week, author, text, at in [
    ('U01', 'ordinary', '', 28, 'Mother', 'Mom loves you so much.', dt('2026-09-27 08:05')),
    ('U01', 'ordinary', 'the father writes on the mother\'s device (BR-004)', 28, 'Father', 'Dad is counting the days until you arrive.', dt('2026-09-27 08:06')),
    ('U02', 'ordinary', '', 33, 'Mother', 'Be good, little one.', dt('2026-09-20 21:05')),
    ('U03', 'ordinary', '', 25, 'Father', 'Hello, my love.', dt('2026-09-22 19:35')),
    ('U04', 'ordinary', '', 31, 'Mother', 'Mom has your room ready.', dt('2026-09-26 22:05')),
    ('U06', 'boundary', 'exactly 200 characters (D-03, BR-004)', 42, 'Mother', LONG200, dt('2026-09-27 07:05')),
    ('U10', 'exceptional', 'message for a week other than the current one', 40, 'Father', 'For you, on the day you are born.', dt('2026-09-24 21:10')),
]:
    add('FAMILY_MESSAGE', kind, note, user_id=U[u], week=week, author=author, text=text, created_at=at)


# Appointment demo fixtures (invented). Calendar offsets are resolved only by the
# simulated host at startup; the canonical CSV seed remains byte-for-byte stable.
APPOINTMENT_DEMO = []
for k, ref, name, phone, offset in [
    ('U11', 'tci-000133', 'Nguyễn Thị An Nhiên', '0900000111', None),
]:
    U[k] = uid('user-' + k)
    EDD[k] = NOW.date() + timedelta(days=109)
    add('USER_ACCOUNT', 'ordinary', 'appointment demo: tomorrow' if offset else 'appointment demo: no appointment',
        user_id=U[k], tci_account_ref=ref, full_name=name, phone=phone,
        date_of_birth=date(1997, 5, 16), sex='Female', record_code=None, role='Mother')
    add('CONSENT_RECORD', 'ordinary', 'invented demo consent', user_id=U[k], accepted_at=NOW,
        accepted=True, terms_version='v1.0', tci_data_permission=True, mood_sharing=False)
    add('PREGNANCY_PROFILE', 'ordinary', 'demo EDD rebased by host on first install', user_id=U[k],
        edd=EDD[k], lmp=None, edd_source='Self-entered', height_cm=None, first_visit_date=None)
    add('NOTIFICATION_PREFERENCE', 'ordinary', 'appointment demo defaults', user_id=U[k],
        report_response=True, new_visit_result=True, appointment_reminder=True,
        watch_flag_reminder=False, updated_at=NOW)
    APPOINTMENT_DEMO.append(dict(user_id=U[k], days_until_appointment=offset,
        time=None, days_until_edd=109, place=None))

APPOINTMENT_DEMO[0].update(gestational_days=6 * 7 + 4, use_lmp=True)
APPOINTMENT_DEMO.extend([
    dict(user_id=U['U04'], days_until_appointment=None, time=None,
         days_until_edd=None, place=None, gestational_days=13 * 7 + 4),
    dict(user_id=U['U01'], days_until_appointment=1, time='09:00',
         days_until_edd=None, place='Bệnh viện Thu Cúc', gestational_days=32 * 7 + 6),
    dict(user_id=U['U06'], days_until_appointment=0, time='16:00',
         days_until_edd=None, place='Bệnh viện Thu Cúc', gestational_days=39 * 7 + 4, fresh_only=True),
])

# Week-indexed clinical fixtures for fresh demos. The fixed CSV seed remains the
# reproducible baseline for module tests.
SHOW_VISITS = {
    'U04': [(7, '108/68', '52.0', '145', 7), (12, '112/70', '53.0', '155', 12)],
    'U01': [(8, '108/68', '51.0', '146', 8), (12, '110/70', '52.0', '153', 12),
            (16, '112/70', '53.5', '150', None), (21, '114/72', '55.0', '148', 21),
            (27, '116/74', '57.5', '146', None), (31, '118/76', '59.0', '144', 31)],
    'U06': [(8, '110/70', '54.0', '146', None), (12, '112/72', '55.0', '154', 12),
            (16, '114/72', '56.0', '150', None), (21, '116/74', '58.0', '148', 21),
            (27, '118/76', '60.0', '146', None), (31, '120/78', '62.0', '144', 31),
            (36, '122/78', '64.0', '142', 36), (38, '140/90', '64.8', '140', None),
            (39, '124/80', '65.0', '142', None)],
}
SHOW_GLUCOSE = {'U01': '4.8', 'U06': '4.9'}
# D-145 (proposed): Lan's visit results by week: conclusion, doctor's note, fetal length (cm), estimated weight (g).
# Invented like the rest of the demo, Pending SME (D-81).
SHOW_RESULTS = {'U01': {
    8: ('Thai trong tử cung, có tim thai', 'Đã thấy tim thai. Bác sĩ dặn mẹ khám lại ở tuần 12.', None, None),
    12: ('Kết quả sàng lọc nguy cơ thấp', 'Độ mờ da gáy trong giới hạn. Hẹn khám lại sau 4 tuần.', 6.1, 18),
    16: ('Thai phát triển tốt', 'Mẹ ăn uống tốt hơn. Tiếp tục viên sắt theo đơn.', None, None),
    21: ('Hình thái thai trong giới hạn bình thường', 'Siêu âm hình thái chưa thấy bất thường.', 26.7, 400),
    27: ('Đường huyết trong giới hạn', 'Kết quả đường huyết lúc đói trong giới hạn. Hẹn khám lại sau 4 tuần.', None, None),
    31: ('Thai phát triển phù hợp tuổi thai', 'Mẹ theo dõi huyết áp tại nhà và khám lại sau 2 tuần.', 41.1, 1500),
}}
# D-145: self-entered values of a fresh demo (days ago, time, metric, value, unit); they replace the fixed-date seed rows,
# so the weight always continues from the latest visit.
SHOW_SELF = {
    'U01': [(9, '07:30', 'Weight', '59.3', 'kg'), (2, '07:30', 'Weight', '59.6', 'kg'), (1, '07:30', 'Temperature', '36.8', '°C'),
            (1, '07:30', 'Heart rate', '82', 'bpm'), (1, '06:00', 'Sleep', '22:30-06:00', None)],
    'U06': [(1, '20:00', 'Heart rate', '88', 'bpm')],
}
for fixture in APPOINTMENT_DEMO:
    key = next(key for key, user in U.items() if user == fixture['user_id'])
    visits = []
    for week, bp, weight, fhr, image in SHOW_VISITS.get(key, []):
        metrics = [('Blood pressure', bp, 'mmHg'), ('Weight', weight, 'kg'), ('Fetal heart rate', fhr, 'bpm')]
        if week >= 14:
            metrics.append(('Urine protein', 'Negative', None))
        if week == 27:
            metrics.append(('Blood glucose', SHOW_GLUCOSE[key], 'mmol/L'))
        visits.append(dict(week=week, image=f'demo/us-{image}.svg' if image else None, metrics=metrics))
        if week in SHOW_RESULTS.get(key, {}):
            visits[-1]['result'] = SHOW_RESULTS[key][week]
    fixture['visits'] = visits
    fixture['self_tracked'] = SHOW_SELF.get(key, [])
    fixture['tci_ref'] = next(row['tci_account_ref'] for row in T['USER_ACCOUNT'] if row['user_id'] == fixture['user_id'])
    fixture['clinical_case'] = {'U06': 'escalated_bp', 'U04': 'chatbot'}.get(key)     # D-145: the new mother U11 starts without a case

# Diary plans are indexed by weeks since the first recorded visit.
SHOW_DIARIES = {
    'U04': (1, [1, 2, 1, 2, 3, 3, 3]),
    'U01': (0, [1, 2, 1, 2, 2, 3, 2, 3] + [5] * 6 + [4] * 10 + [6]),
    'U06': (1, [1, 2, 1, 2, 2, 3, 2, 3] + [5] * 13 + [4] * 11),
    'U11': (0, []),
}
for fixture in APPOINTMENT_DEMO:
    key = next(key for key, user in U.items() if user == fixture['user_id'])
    phase, counts = SHOW_DIARIES[key]
    fixture['diary'] = dict(photo_phase=phase, counts=counts)

# ============================================================================= checks
# The schema is the source of the column order, keys and CHECK constraints.
DBX = sqlite3.connect(':memory:')
DBX.executescript(SCHEMA_SQL)
LOAD_ORDER = [r[0] for r in DBX.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY rowid")]
COLS = {t: [r[1] for r in DBX.execute(f'PRAGMA table_info({t})')] for t in LOAD_ORDER}
PKS = {t: [r[1] for r in sorted(DBX.execute(f'PRAGMA table_info({t})'), key=lambda r: r[5]) if r[5]] for t in LOAD_ORDER}
FKS = {t: {r[3]: r[2] for r in DBX.execute(f'PRAGMA foreign_key_list({t})')} for t in LOAD_ORDER}
# Keep the fixture labels stable, including IDs derived from loop positions.
# Select the show accounts and remove their excluded peers' dependent rows
# before validating and serializing the seed.
kept_accounts = {U[k] for k in ('U01', 'U04', 'U06', 'U11')}
excluded = defaultdict(set)
excluded['USER_ACCOUNT'] = {row['user_id'] for row in T['USER_ACCOUNT']} - kept_accounts
while True:
    before = sum(map(len, excluded.values()))
    for table in LOAD_ORDER:
        for column, parent in FKS[table].items():
            excluded[table].update(row[PKS[table][0]] for row in T[table]
                                   if row[column] in excluded[parent])
    if sum(map(len, excluded.values())) == before:
        break
for table in LOAD_ORDER:
    KIND[table] = [entry for entry in KIND[table] if entry[0][PKS[table][0]] not in excluded[table]]
    T[table] = [row for row, _, _ in KIND[table]]

assert set(COLS) == set(T), f'tables differ: {set(COLS) ^ set(T)}'
for t, rows in T.items():
    for r in rows:
        assert list(r) == COLS[t], f'{t}: column order {list(r)} != schema {COLS[t]}'
    keys = [tuple(iso(r[c]) for c in PKS[t]) for r in rows]
    dup = [k for k, n in Counter(keys).items() if n > 1]
    assert not dup, f'{t}: duplicate PK {dup}'
errors = []
for t, rows in T.items():
    for c, parent in FKS[t].items():
        pcol = PKS[parent][0]
        pvals = {iso(r[pcol]) for r in T[parent]}
        for r in rows:
            if r[c] is not None and iso(r[c]) not in pvals:
                errors.append(f'FK {t}.{c}={r[c]} not in {parent}.{pcol}')
assert not errors, '\n'.join(errors)
for t, c, n in [('WATCH_FLAG', 'custom_text', 1000), ('STAFF_RESPONSE', 'custom_text', 1000), ('GUIDANCE_TEMPLATE', 'content', 1000)]:
    for r in T[t]:
        assert len(r[c] or '') <= n, f'D-46 {t}.{c}'
for r in T['CHAT_MESSAGE']:
    if r['sender'] == 'Mother':
        assert len(r['text']) <= 500, 'D-46 question length'
    else:
        assert r['parsed_intent'] is None and r['handoff_choice'] is None and not r['is_risk'], 'BOT §6: intent / hand-off only on the mother\'s questions'
for r in T['DIARY_IMAGE']:
    assert 1 <= r['sort_order'] <= 5 and r['file'].rsplit('.', 1)[1] in ('jpg', 'png')
assert max(Counter(r['diary_id'] for r in T['DIARY_IMAGE']).values()) <= 5, 'D-46'
for r in T['VISIT']:
    assert 0 <= r['gestational_week'] <= 42
for r in T['DIARY_ENTRY']:
    assert 0 <= r['gestational_week'] <= 42, 'gestational_week INTEGER 0–42 (04 type decision)'

# DM-08 / DM-41 / ACC BR-004: every account has >= 1 accepted consent and exactly one preference row
for u in T['USER_ACCOUNT']:
    cons = [c for c in T['CONSENT_RECORD'] if c['user_id'] == u['user_id']]
    assert cons and all(c['accepted'] for c in cons), 'DM-08 / ACC BR-004'
    assert sum(p['user_id'] == u['user_id'] for p in T['NOTIFICATION_PREFERENCE']) == 1, 'DM-41'
    first = min(c['accepted_at'] for c in cons)
    assert all(s['created_at'] >= first for s in T['SESSION'] if s['user_id'] == u['user_id']), 'session after consent'

# D-14 either value: systolic OR diastolic
assert over_threshold('Blood pressure', '132/92', None) and over_threshold('Blood pressure', '141/80', None)
assert not over_threshold('Blood pressure', '139/89', None) and over_threshold('Blood pressure', '140/90', None)

# BR-017 / D-41 / D-23
sym = defaultdict(list)
for r in T['REPORT_SYMPTOM']:
    sym[r['report_id']].append(r['symptom'])
hmr_by_id = {r['record_id']: r for r in T['HEALTH_METRIC_RECORD']}
case_by_report = {r['metric_report_id']: r for r in T['CARE_CASE'] if r['metric_report_id']}
for r in T['METRIC_REPORT']:
    s = sym[r['report_id']]
    assert s and not ('No symptoms' in s and len(s) > 1), 'BR-017'
    assert ('Other' in s) == bool(r['other_symptom_text']), 'Other text only with Other'
    assert (r['metric'] == 'Symptom') == (r['health_metric_record_id'] is None), 'D-41'
    over = False
    if r['health_metric_record_id']:
        h = hmr_by_id[r['health_metric_record_id']]
        assert h['user_id'] == r['user_id'] and h['metric'] == r['metric'] and h['measured_at'] <= r['submitted_at']
        assert h['created_at'] == r['submitted_at'], 'ALR FR-020 stores record and report together'
        over = over_threshold(r['metric'], h['value'], h['glucose_context'])
        assert not below_threshold(r['metric'], h['value']), f'{r["report_code"]}: the seed has no low reading (D-123 routes it like BR-008 branch 1)'
        assert h['source'] == ('Doctor-assigned' if r['watch_flag_id'] else 'Self-entered'), 'D-33 as revised'
        assert r['watch_flag_id'] == FLAG_OF.get((r['user_id'], r['metric'])) is not None, f'ALR BR-006 {r["report_code"]}: only a metric with an active instruction is reported'
    else:
        assert r['watch_flag_id'] is None, 'ALR §6: no instruction for a symptom report'
    c = case_by_report.get(r['report_id'])
    real_sym = any(x != 'No symptoms' for x in s)
    assert (c is not None) == (over or real_sym), f'BR-008 {r["report_code"]}'
    if c:
        assert c['case_source'] == ('Metric report' if over else 'Symptom')
        assert c['created_at'] == r['submitted_at'] and c['user_id'] == r['user_id'], 'DM-39'

# chatbot (BOT BR-002, D-34)
conv_user = {r['conversation_id']: r['user_id'] for r in T['CONVERSATION']}
for r in T['CHAT_MESSAGE']:
    opened = [c for c in T['CARE_CASE'] if c['chat_message_id'] == r['message_id']]
    assert bool(opened) == (r['handoff_choice'] == 'Connect to nurse'), 'D-34'
    assert r['handoff_choice'] is None or r['is_risk'], 'offer only for a risk question'
    if opened:
        assert opened[0]['created_at'] >= r['sent_at'] and opened[0]['user_id'] == conv_user[r['conversation_id']], 'DM-39'
    if r['sender'] == 'Mother':
        replies = [m for m in T['CHAT_MESSAGE'] if m['conversation_id'] == r['conversation_id'] and m['sender'] == 'Chatbot']
        assert len(replies) == 1 and replies[0]['sent_at'] >= r['sent_at'], 'one reply per question (DM-29 default)'
        assert (replies[0]['text'] == HANDOFF) == bool(r['is_risk']), 'BOT BR-002'
for c in T['CARE_CASE']:
    assert (c['metric_report_id'] is None) != (c['chat_message_id'] is None), 'exactly one origin'
    assert (c['case_source'] == 'Chatbot') == (c['chat_message_id'] is not None)

# BR-016 / D-43 / D-37 / DM-28
ORDER_ST = ['Not viewed', 'Viewed', 'Escalated to doctor', 'Resolved']
hist = defaultdict(list)
for h in T['CASE_STATUS_HISTORY']:
    hist[h['case_id']].append(h)
for c in T['CARE_CASE']:
    hs = hist[c['case_id']]
    idx = [ORDER_ST.index(h['status']) for h in hs]
    assert idx[0] == 0 and all(a < b for a, b in zip(idx, idx[1:])), 'BR-016 forward only, each status once'
    assert len(idx) == 1 or idx[1] == 1, 'BR-016: Viewed is recorded before later steps'
    assert all(a['changed_at'] <= b['changed_at'] for a, b in zip(hs, hs[1:]))
    assert hs[0]['role'] == 'System' and hs[0]['changed_by'] is None, 'ALR FR-021: System writes Not viewed'
    assert all(h['changed_by'] and h['role'] == STAFF_ROLE[h['changed_by']] for h in hs[1:]), 'DM-39'
    assert hs[-1]['status'] == c['status'] and hs[0]['changed_at'] == c['created_at'], 'DM-28'
    esc = [h for h in hs if h['status'] == 'Escalated to doctor']
    if esc:
        assert STAFF_ROLE[esc[0]['changed_by']] == 'Nurse' and c['assigned_doctor_id'], 'escalated by a nurse'
        day = esc[0]['changed_at'].date()
        active = [a for a in T['PATIENT_ASSIGNMENT'] if a['user_id'] == c['user_id'] and a['valid_from'] <= day and (a['valid_to'] is None or a['valid_to'] >= day)]
        assert active and active[0]['doctor_id'] == c['assigned_doctor_id'], 'assigned doctor = responsible doctor'
    else:
        assert c['assigned_doctor_id'] is None
    for h in hs[1:]:  # CLI permission table (D-29, D-37, D-43): nurse views / escalates; closing depends on escalation
        want = ('Doctor' if esc else 'Nurse') if h['status'] == 'Resolved' else 'Nurse'
        assert h['role'] == want, f'CLI BR-004 permission: {h["status"]} by {h["role"]}'
    # CLI BR-014, BR-023 – BR-025 (D-167, proposed): the holder is the latest assignment; the nurse who viewed the case
    # acknowledged an assignment at that time; nothing is acknowledged while the case is "Not viewed"
    rows = sorted((a for a in T['CASE_ASSIGNMENT'] if a['case_id'] == c['case_id']), key=lambda a: a['assigned_at'])
    assert rows and rows[0]['reason'] in ('New case', 'Taken') and rows[0]['assigned_at'] >= c['created_at'], 'R43: the first row comes with the case'
    assert (c['claimed_by'], c['claimed_at']) == ((rows[-1]['staff_id'], rows[-1]['assigned_at']) if rows[-1]['staff_id'] else (None, None)), 'N8: holder = latest assignment'
    viewed = [h for h in hs if h['status'] == 'Viewed']
    if viewed:
        assert STAFF_ROLE[viewed[0]['changed_by']] == 'Nurse', 'BR-014 owner'
        assert any(a['staff_id'] == viewed[0]['changed_by'] and a['acknowledged_at'] == viewed[0]['changed_at'] for a in rows), 'BR-024: viewed = acknowledged'
    else:
        assert all(a['acknowledged_at'] is None for a in rows), 'BR-024: nothing acknowledged while Not viewed'
    if c['status'] == 'Resolved':
        assert c['closed_at'] == hs[-1]['changed_at'] and c['closed_by'] == hs[-1]['changed_by'], 'DM-28'
        if esc:
            assert STAFF_ROLE[c['closed_by']] == 'Doctor', 'D-37'
    else:
        assert c['closed_at'] is None and c['closed_by'] is None
HEAD = {r['staff_id'] for r in T['STAFF'] if r['is_head_nurse']}
DOCTOR_STEPS = ('Doctor on duty', 'Responsible doctor', 'All doctors')   # D-169 (proposed): an Urgent case given to a doctor
for a in T['CASE_ASSIGNMENT']:   # D-167 (proposed): CLI §6 Case Assignment, BR-015, BR-023 – BR-025
    if a['reason'] in DOCTOR_STEPS:   # D-169 (proposed — CLI BR-023, BR-024, FR-045)
        assert (a['staff_id'] is None) == (a['reason'] == 'All doctors'), 'All doctors names nobody'
        assert a['assigned_by'] is None or (a['reason'] != 'Doctor on duty' and STAFF_ROLE[a['assigned_by']] == 'Doctor'), 'FR-045: passed on by a doctor'
        if a['reason'] == 'Doctor on duty':
            assert STAFF_ROLE[a['staff_id']] == 'Doctor' and next(d for d in T['STAFF'] if d['staff_id'] == a['staff_id'])['on_duty'], 'BR-023: the doctor on duty'
        if a['reason'] == 'Responsible doctor':
            case = next(c for c in T['CARE_CASE'] if c['case_id'] == a['case_id'])
            day = a['assigned_at'].date()
            active = [p for p in T['PATIENT_ASSIGNMENT'] if p['user_id'] == case['user_id'] and p['valid_from'] <= day and (p['valid_to'] is None or p['valid_to'] >= day)]
            doctor = next(d for d in T['STAFF'] if d['staff_id'] == a['staff_id'])
            assert active and active[0]['doctor_id'] == a['staff_id'] and doctor['availability'] == 'Available', 'BR-024: the responsible doctor, available'
        continue
    assert a['staff_id'] is None or STAFF_ROLE[a['staff_id']] == 'Nurse', 'a case is assigned to a nurse'
    assert (a['reason'] == 'Head nurse') == (a['assigned_by'] in HEAD), 'BR-015: only the head nurse gives a case'
    assert a['acknowledged_at'] is None or a['acknowledged_at'] >= a['assigned_at'], 'BR-024'
    if a['reason'] in ('New case', 'Late', 'Handed back', 'Shift end', 'Absent', 'Reassigned'):   # the system's own choice: a nurse present (BR-025)
        here = [n for n in T['STAFF'] if n['role'] == 'Nurse' and present_at(n['staff_id'], a['assigned_at'])]
        if a['staff_id'] is None:
            assert not here, 'BR-023: nobody only when no nurse is present'
        else:
            assert present_at(a['staff_id'], a['assigned_at']), 'BR-025: assigned to a nurse present'
            if a['staff_id'] in HEAD and a['reason'] != 'Late':
                assert all(n['staff_id'] in HEAD for n in here), 'BR-023: the head nurse only when she is alone'
for c in T['CARE_CASE']:   # D-169 (proposed — CLI BR-024): a move by the head nurse or a doctor step never waits past its limit
    rows = sorted((a for a in T['CASE_ASSIGNMENT'] if a['case_id'] == c['case_id']), key=lambda a: a['assigned_at'])
    for a, b in zip(rows, rows[1:]):
        if a['reason'] == 'Late' and a['staff_id'] in HEAD and b['reason'] != 'Head nurse':
            assert b['assigned_at'] - a['assigned_at'] >= timedelta(minutes=TAKE['Urgent']), 'A6: the head nurse has her take limit first'
        if a['reason'] in ('Doctor on duty', 'Responsible doctor') and b['assigned_by'] is None and b['reason'] in DOCTOR_STEPS:
            assert b['assigned_at'] - a['assigned_at'] >= timedelta(minutes=TAKE['Urgent']), 'R5: the doctor has the Urgent take limit'
    if c['status'] != 'Resolved' and rows and rows[-1]['reason'] == 'Head nurse' and rows[-1]['acknowledged_at'] is None:
        assert NOW - rows[-1]['assigned_at'] < timedelta(minutes=TAKE['Urgent']), 'D-169: at NOW the head nurse\'s last move is still inside the take limit'
for n in T['STAFF']:   # BR-026: nobody holds more than her cap at NOW — in points (D-169), counted with the heaviest weight
    held = [c for c in T['CARE_CASE'] if c['claimed_by'] == n['staff_id'] and c['status'] != 'Resolved']
    assert n['max_load'] is None or len(held) * WEIGHT['Urgent'] <= n['max_load'], 'BR-026'
    if n['role'] == 'Nurse' and on_shift_at(n['staff_id'], NOW) and not covering(n['staff_id'], NOW, ('On', 'Off')):
        assert not held, 'BR-027 (D-168): at NOW no nurse on shift who has not started it holds an open case'
case_by_id = {c['case_id']: c for c in T['CARE_CASE']}
for r in T['STAFF_RESPONSE']:
    assert r['template_id'] or r['custom_text'], 'ALR §6: template or text'
    assert r['sent_at'] >= case_by_id[r['case_id']]['created_at'] and r['responder_role'] == STAFF_ROLE[r['responder_id']]
    if r['responder_role'] == 'Doctor':  # CLI permission table: doctor sends guidance on escalated cases only
        esc = [h for h in hist[r['case_id']] if h['status'] == 'Escalated to doctor']
        assert esc and esc[0]['changed_at'] <= r['sent_at'], 'CLI BR-004 doctor guidance'
for r in T['WATCH_FLAG']:
    assert STAFF_ROLE[r['flagged_by']] == 'Doctor', 'D-29'
    if r['visit_id']:
        vu, vd = VD[r['visit_id']]
        assert vu == r['user_id'] and vd.date() <= r['flagged_at']
assert max(Counter((r['user_id'], r['metric']) for r in T['WATCH_FLAG'] if r['active']).values()) == 1, 'DM-21 default'
for r in T['GUIDANCE_TEMPLATE']:
    assert r['created_by'] is None or r['created_by'] in STAFF_ROLE
assert sum(r['is_default'] for r in T['GUIDANCE_TEMPLATE']) == 1, 'one default template (BR-013)'
for u in U.values():
    rows = sorted([a for a in T['PATIENT_ASSIGNMENT'] if a['user_id'] == u], key=lambda a: a['valid_from'])
    for a, b in zip(rows, rows[1:]):
        assert a['valid_to'] is not None and a['valid_to'] < b['valid_from'], 'CLI §6: one active assignment'
    for a in rows:
        assert STAFF_ROLE[a['doctor_id']] == 'Doctor'

# notifications
pref = {p['user_id']: p for p in T['NOTIFICATION_PREFERENCE']}
SWITCH = {'Report': 'report_response', 'Visit result': 'new_visit_result', 'Appointment': 'appointment_reminder', 'Instruction reminder': 'watch_flag_reminder'}
TARGET = {'Report': 'case_id', 'Visit result': 'visit_id', 'Appointment': 'appointment_ref', 'Instruction reminder': 'watch_flag_id'}
flag_by_id = {r['flag_id']: r for r in T['WATCH_FLAG']}
for r in T['NOTIFICATION']:
    targets = [c for c in ('case_id', 'visit_id', 'watch_flag_id', 'appointment_ref') if r[c] is not None]
    assert len(targets) <= 1 and (not targets or targets[0] == TARGET[r['type']]), 'one target matching the type'
    assert r['read_at'] is None or r['read_at'] >= r['created_at']
    p = pref.get(r['user_id'])
    assert p is None or p[SWITCH[r['type']]], 'ALR FR-018 / FR-019 / FR-022, APT FR-009: switch on'
    if r['case_id']:
        assert case_by_id[r['case_id']]['user_id'] == r['user_id']
    if r['watch_flag_id']:
        f = flag_by_id[r['watch_flag_id']]
        assert f['active'] and f['user_id'] == r['user_id'], 'ALR FR-022: active instruction of this mother'
    if r['visit_id']:
        assert VD[r['visit_id']][0] == r['user_id'] and VD[r['visit_id']][1] <= r['created_at']

# timestamps and other rules
for r in T['SESSION']:
    k = [kk for kk, v in U.items() if v == r['user_id']][0]
    assert r['created_at'] < r['expires_at'] and CONSENT[k] <= r['created_at'], 'ACC BR-004: session after consent'
for r in T['EMR_LINKAGE_REQUEST']:
    assert (r['status'] == 'Linked') == (r['linked_at'] is not None) and (r['linked_at'] is None or r['requested_at'] <= r['linked_at'])
for r in T['HEALTH_METRIC_RECORD']:
    assert r['measured_at'] <= r['created_at'] <= NOW and 0 <= r['gestational_week'] <= 42
    assert (r['source'] == 'From visit') == (r['visit_id'] is not None)
    assert r['metric_group'] == GROUP[r['metric']], 'DM-39: metric_group follows the metric'
    assert (r['metric'] == 'Fetal heart rate') <= (r['source'] == 'From visit'), 'HLT BR-005'
    assert (r['metric_group'] == 'Group 1') <= (r['source'] != 'Doctor-assigned'), 'HLT BR-003'
    if r['visit_id']:
        vu, vd = VD[r['visit_id']]
        assert vu == r['user_id'] and vd == r['measured_at']
    assert (r['metric'] == 'Blood glucose') == (r['glucose_context'] is not None)
for r in T['PREGNANCY_PROFILE']:
    assert 0 <= week_at(r['edd'], NOW) <= 42
    if r['first_visit_date']:
        assert r['edd'] - timedelta(days=280) <= r['first_visit_date'] <= NOW.date(), 'D-72: first visit inside the pregnancy, not in the future'
for r in T['USER_ACCOUNT']:
    assert r['sex'] == 'Female', 'ACC BR-007: only a female TCI account opens the sub-app'
    assert r['date_of_birth'] < NOW.date()
for r in T['DIARY_ENTRY']:
    assert r['entry_date'] <= NOW.date()
for r in T['FAMILY_MESSAGE']:
    assert len(r['text']) <= 200 and 0 <= r['week'] <= 42

# row kinds
NA = {
    'REPORT_SYMPTOM': {'empty': 'both columns are part of the primary key; BR-017 needs at least 1 item per report'},
    'DIARY_IMAGE': {'empty': 'every column is required'},
    'FAMILY_MESSAGE': {'empty': 'every column is required (TML §6)'},
    'STAFF': {'empty': 'every column is required (CLI §6)'},
    'STAFF_SHIFT': {'ordinary': 'one row per nurse (four nurses); real rosters come from the hospital (CLI §10 Q30)', 'empty': 'every column is required (CLI §6 Staff Shift)'},
    'RESPONSE_RULE': {'ordinary': 'one row per level (three levels)', 'boundary': 'configuration only; tests check the limits', 'exceptional': 'configuration only'},
    'STAFF_PRESENCE': {'ordinary': 'eight rows tell the demo story (a break, an early end of shift, the boundary nurse kept out of automatic assignment, and the starts of shift they need — D-168); Start shift, Away, I\'m back and End shift are tested in the CLI tests (FR-041, FR-044)'},
    'THRESHOLD_RULE': {'boundary': 'the configuration holds only the rows of ALR BR-004 and BR-004a; boundary values are exercised in HEALTH_METRIC_RECORD (140/90, 6.7)'},
}
# Explicit per-table exceptions for the reduced show dataset.
SHOW_ROW_EXCEPTIONS = {
    'USER_ACCOUNT': (('ordinary', 'empty', 'exceptional'), 'four show accounts; the no-profile and late-consent accounts were retired'),
    'CONSENT_RECORD': (('ordinary', 'empty', 'exceptional'), 'one consent per show account; multiple terms versions and blank terms were retired'),
    'CONVERSATION': (('ordinary', 'empty', 'exceptional'), 'kept the show conversations; empty sessions and retired handoff examples are outside the show'),
    'DIARY_ENTRY': (('ordinary', 'empty'), 'kept the show diaries; the empty mood example belonged to a retired account'),
    'EMR_LINKAGE_REQUEST': (('ordinary', 'empty', 'exceptional'), 'kept linked show records; Pending and repeated requests are exercised in ACC test fixtures'),
    'FAMILY_MESSAGE': (('ordinary', 'exceptional'), 'kept the show messages and the length boundary; the off-week example was retired'),
    'NOTIFICATION_PREFERENCE': (('ordinary', 'empty', 'exceptional'), 'one row per show account; retired preference combinations are outside the show'),
    'PATIENT_ASSIGNMENT': (('ordinary', 'empty', 'exceptional'), 'kept current show assignments; assignment changes are tested with a CLI fixture'),
    'PATIENT_CLINICAL_PROFILE': (('ordinary', 'empty', 'exceptional'), 'kept the show clinical profiles; other profile combinations are outside the show'),
    'PREGNANCY_PROFILE': (('ordinary', 'empty'), 'kept the four show profiles; the unconfigured account is simulated in ACC tests'),
    'SESSION': (('ordinary', 'empty', 'exceptional'), 'kept show sessions; expired and short-lived examples were retired'),
    'VISIT': (('ordinary', 'empty'), 'kept visits of show accounts; the retired visit without measurements is outside the show'),
    'AI_RESPONSE_LOG': (('ordinary', 'empty'), 'only logs for retained conversations are included'),
    'CHAT_MESSAGE': (('empty', 'exceptional'), 'retired conversations held these examples; declining handoff is tested separately'),
    'HEALTH_METRIC_RECORD': (('boundary',), 'exact report thresholds are checked by test_thresholds.py and the CLI boundary fixture'),
    'WATCH_FLAG': (('ordinary', 'boundary', 'exceptional'), 'kept show instructions; protein and inactive instructions are exercised in report form tests'),
    'METRIC_REPORT': (('boundary', 'empty', 'exceptional'), 'kept show reports; boundary and symptom submission are covered by ALR and CLI tests'),
    'CARE_CASE': (('boundary', 'empty', 'exceptional'), 'kept show cases; edge and status transitions are exercised by CLI fixtures'),
    'CASE_STATUS_HISTORY': (('boundary', 'empty'), 'kept history of show cases; automatic Viewed and doctor closure are exercised by CLI fixtures'),
    'NOTIFICATION': (('ordinary', 'boundary', 'empty'), 'kept notices linked to show accounts; retired notice variants are outside the show'),
    'STAFF_RESPONSE': (('ordinary', 'boundary', 'empty', 'exceptional'), 'kept only responses linked to show cases'),
}
for table, (kinds, reason) in SHOW_ROW_EXCEPTIONS.items():
    NA.setdefault(table, {}).update(dict.fromkeys(kinds, 'Reduced show demo: ' + reason))
NA['THRESHOLD_RULE']['boundary'] = 'configuration only; test_thresholds.py checks the exact thresholds'
summary, gaps = [], []
for t in COLS:
    cnt = Counter(k for _, k, _ in KIND[t])
    for kind in ('ordinary', 'boundary', 'empty', 'exceptional'):
        need = 5 if kind == 'ordinary' else 1
        if cnt[kind] < need and kind not in NA.get(t, {}):
            gaps.append(f'{t}: {kind} rows {cnt[kind]} < {need}')
    summary.append((t, cnt))
assert not gaps, '\n'.join(gaps)


# ============================================================================= write
FILES, FILE_OF = {}, {}
for i, t in enumerate(LOAD_ORDER, 1):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(COLS[t])
    for r in sorted(T[t], key=lambda r: tuple(iso(r[c]) for c in PKS[t])):
        w.writerow([iso(r[c]) for c in COLS[t]])
    name = f'{i:02d}_{t}.csv'
    FILE_OF[t] = name
    FILES[os.path.join(OUT, name)] = buf.getvalue()


def load_into(con):
    """Gate G3: create the schema, then load every seed file in filename order with foreign keys on."""
    con.executescript(SCHEMA_SQL)
    con.execute('PRAGMA foreign_keys = ON')
    for path in sorted(p for p in FILES if p.endswith('.csv')):
        table = re.match(r'\d\d_([A-Z_]+)\.csv$', os.path.basename(path)).group(1)
        rows = list(csv.reader(io.StringIO(FILES[path])))
        head, data = rows[0], rows[1:]
        sql = f'INSERT INTO {table} ({", ".join(head)}) VALUES ({", ".join("?" * len(head))})'
        con.executemany(sql, [[None if v == '' else v for v in row] for row in data])
    con.commit()
    bad = con.execute('PRAGMA foreign_key_check').fetchall()
    assert not bad, f'foreign key errors: {bad[:5]}'
    return {t: con.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in LOAD_ORDER}


LOADED = load_into(sqlite3.connect(':memory:'))
assert LOADED == {t: len(T[t]) for t in LOAD_ORDER}, 'row counts after load'


def pk_text(t, r):
    return ' / '.join(LABEL.get(iso(r[c]), iso(r[c]))[:40] for c in PKS[t])


lines = ['# Seed report', '',
         'Generated by `data/seed/generate_seed.py` — do not edit by hand. `python3 data/seed/generate_seed.py --check` confirms that the files on disk equal a fresh run, without writing. All checks, including the load test below, run before any file is written.', '',
         f'Fixed clock: {iso(NOW)}; no random numbers. Dates are ISO (`YYYY-MM-DD`, `YYYY-MM-DD HH:MM`), UTF-8, LF, rows sorted by primary key; an empty cell is NULL; BOOLEAN is `1` / `0`. '
         'Every id column is a UUID derived from a readable label (U01, C1, RPT-002 …) with uuid5; the labels are used below. '
         '**Seed assumption, not a decided rule:** gestational week = whole weeks counted back from the EDD with a 280-day pregnancy (`spec-ACC.md` §10 Q10 is open).', '',
         'S01 and S02 keep the placeholder names drawn in the wireframes ("Trần Thị B", "Nguyễn Văn A"); every other person is invented. Phone numbers follow the fictitious pattern 0900 000 1xx. Guidance templates and chatbot answers are placeholders, not clinical content; the hand-off offer quotes BOT BR-002. Thresholds come only from ALR BR-004 (D-14; D-15 Pending SME).', '',
         'The rows follow the wireframes: Lan (U01) has 2 reports being handled — C9 (symptom) and C10 (chatbot), both "Not viewed" (S-008, S-023, S-029); her 26/09 report C1 is "Resolved" (S-026, S-061); S-064 shows C1 at 20:18, before the nurse handled it.', '',
         'Appointment demo: U01 (Lan) has a next-day host appointment; U11 (An Nhiên, new mother without visits) and U04 (Phạm Ngọc Mai) have no appointment. A fresh hosted demo sets relative pregnancy dates, with a same-day appointment for U06. Reopening an existing demo preserves its profile and host dates. The generated `appointment-demo.json` stores relative fixture offsets, not an MB360 entity. The simulated host resolves these at startup and creates an unread Appointment notice only when enabled. One-day timing and retaining received notices when disabled are demo assumptions; S-010 Q3/Q4 remain open. See `docs/build/appointment-part-a.md`.', '',
         'The generated host fixture also contains week-indexed visits and diary plans for fresh demos. The row-kind and ENUM registers below describe the fixed CSV baseline.', '', '## Load test (gate G3)', '',
         f'The schema `data/schema/schema-MB360.sql` was created in an empty SQLite 3 in-memory database (the version is not written, so the report is the same on every machine) and the {len(LOAD_ORDER)} files were loaded in filename order with `PRAGMA foreign_keys = ON`: no constraint error, `PRAGMA foreign_key_check` empty, {sum(LOADED.values())} rows.', '',
         '| File | Table | Rows |', '|---|---|---|']
lines += [f'| `{FILE_OF[t]}` | {t} | {LOADED[t]} |' for t in LOAD_ORDER]
lines += ['', '## Row kinds per table', '', '| Table | Rows | ordinary | boundary | empty | exceptional | Not applicable (reason) |', '|---|---|---|---|---|---|---|']
for t, cnt in summary:
    na = '; '.join(f'{k}: {v}' for k, v in NA.get(t, {}).items()) or '—'
    lines.append(f'| {t} | {len(T[t])} | {cnt["ordinary"]} | {cnt["boundary"]} | {cnt["empty"]} | {cnt["exceptional"]} | {na} |')
lines.append(f'| **Total** | {sum(len(v) for v in T.values())} | | | | | |')
lines += ['', '## Non-ordinary rows', '', '| Table | Kind | Row (primary key) | Why |', '|---|---|---|---|']
for t in COLS:
    for r, kind, note in KIND[t]:
        if kind != 'ordinary':
            lines.append(f'| {t} | {kind} | {pk_text(t, r)} | {note} |')
# ---- edge-case register (C4): enumerated values, empty states, boundaries, business rules
ENUM_NA = {
    ('THRESHOLD_RULE', 'combine', 'all'): 'no rule in ALR BR-004 combines rows with "all"; a threshold is never invented to fill the value',
}
SHOW_ENUM_EXCEPTIONS = {
    ('EMR_LINKAGE_REQUEST', 'status', 'Pending'): 'covered by tests/unit/test_acc_profile.py::test_pending_due_date_can_be_changed_and_clears_the_lmp',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'A+'): 'valid schema/display value with no dedicated branch or per-value test; common rendering covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'B+'): 'valid schema/display value with no dedicated branch or per-value test; common rendering covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'B−'): 'valid schema/display value with no dedicated branch or per-value test; common rendering covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'AB+'): 'valid schema/display value with no dedicated branch or per-value test; common rendering covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'AB−'): 'valid schema/display value with no dedicated branch or per-value test; common rendering covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('PATIENT_CLINICAL_PROFILE', 'blood_type', 'O−'): 'covered by tests/integration/test_cli_case_page.py::test_report_block_and_profile',
    ('CHAT_MESSAGE', 'handoff_choice', 'No thanks'): 'covered by tests/unit/test_bot_chat.py::test_no_thanks_creates_no_case',
    ('HEALTH_METRIC_RECORD', 'metric', 'Blood glucose'): 'covered by tests/integration/test_cli_instructions_page.py::test_doctor_adds_an_instruction_and_the_mother_sees_it',
    ('HEALTH_METRIC_RECORD', 'glucose_context', 'fasting'): 'covered by tests/integration/test_cli_instructions_page.py::test_doctor_adds_an_instruction_and_the_mother_sees_it',
    ('METRIC_REPORT', 'metric', 'Blood glucose'): 'covered by tests/integration/test_cli_instructions_page.py::test_doctor_adds_an_instruction_and_the_mother_sees_it',
    ('HEALTH_METRIC_RECORD', 'glucose_context', 'post_1h'): 'covered by tests/unit/test_hlt_history.py::test_glucose_line_only_for_one_context_and_rows_labelled_by_their_own',
    ('HEALTH_METRIC_RECORD', 'glucose_context', 'post_2h'): 'valid schema/display value with no dedicated branch or per-value persistence test; common history covered by tests/unit/test_hlt_history.py::test_glucose_line_only_for_one_context_and_rows_labelled_by_their_own and the exact threshold by tests/unit/test_thresholds.py::test_blood_glucose_by_timing',
    ('WATCH_FLAG', 'metric', 'Urine protein'): 'covered by tests/integration/test_report_form.py::test_inactive_instruction_does_not_count',
    ('METRIC_REPORT', 'metric', 'Urine protein'): 'covered by tests/integration/test_cli_instructions_page.py::test_instruction_without_guidance_uses_the_default_template',
    ('CARE_CASE', 'status', 'Viewed'): 'covered by tests/unit/test_cli_queue.py::test_filter_by_status',
    ('REPORT_SYMPTOM', 'symptom', 'Severe abdominal pain'): 'covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Waters breaking or fluid leakage'): 'covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Palpitations'): 'covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Fewer fetal movements than usual'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Contractions before 37 weeks'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Fever of 38 °C or higher'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Fits or fainting'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Difficulty breathing or chest pain'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Sudden swelling of the face or hands'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('REPORT_SYMPTOM', 'symptom', 'Pain in the upper abdomen or under the ribs'): 'D-123 symptom added after the show seed; covered by tests/integration/test_report_symptoms.py::test_every_symptom_creates_a_case',
    ('CASE_STATUS_HISTORY', 'role', 'Doctor'): 'covered by tests/unit/test_alr_status.py::test_escalated_then_closed_by_a_doctor',
}
ENUM_NA.update({key: 'Reduced demo for the show; ' + reason for key, reason in SHOW_ENUM_EXCEPTIONS.items()})
ENUM_NA[('RESPONSE_RULE', 'confirmation_status', 'Confirmed')] = 'D-130: no time limit is confirmed by the hospital yet (CLI §10 Q29)'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Handed back')] = 'D-167 (proposed): no seed case was handed back; "Hand back" (CLI FR-033) is tested in the CLI tests'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Shift end')] = 'D-167 (proposed): no seed nurse ended her shift holding an open case; End shift with its handover note (CLI FR-041) is tested in the CLI tests'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Absent')] = 'D-168 (proposed): no seed nurse holds an open case without having started her shift; the move past the grace (CLI BR-027) is tested in the CLI tests'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Reassigned')] = 'D-169 (proposed): a head nurse is present all day in the seed, so the system never reassigns a seed case by itself; "Reassigned" (CLI BR-024) is tested in the CLI tests'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Doctor overdue')] = 'D-170 (proposed): the one escalated seed case is answered by its doctor in time; the move to the head nurse (CLI BR-028) is tested in the CLI tests'
ENUM_NA[('CASE_ASSIGNMENT', 'reason', 'Backup doctor')] = 'D-170 (proposed): no seed doctor let an escalated case run late; giving it to the backup doctor on duty (CLI BR-028, FR-046) is tested in the CLI tests'
lines += ['', '## Edge-case register', '', '### Every enumerated value', '',
          'One row per value of every ENUM column (parsed from the CHECK constraints of the schema).', '',
          '| Table | Column | Value | First row with it | Not applicable (reason) |', '|---|---|---|---|---|']
for t in LOAD_ORDER:
    ddl = DBX.execute("SELECT sql FROM sqlite_master WHERE name = ?", (t,)).fetchone()[0]
    for col, vals in re.findall(r"\n    (\w+) TEXT[^\n]*?CHECK \(\1 IN \(([^)]*)\)\)", ddl):
        for v in re.findall(r"'((?:[^']|'')*)'", vals):
            v = v.replace("''", "'")
            hit = next((r for r in T[t] if r[col] == v), None)
            if hit is None:
                why = ENUM_NA.get((t, col, v))
                assert why, f'enum value not seeded: {t}.{col} = {v}'
                lines.append(f'| {t} | `{col}` | {v} | — | {why} |')
            else:
                lines.append(f'| {t} | `{col}` | {v} | {pk_text(t, hit)} | — |')
lines += ['', '### Empty states', '', '| Table | Row (primary key) | Empty state |', '|---|---|---|']
lines += [f'| {t} | {pk_text(t, r)} | {note} |' for t in LOAD_ORDER for r, kind, note in KIND[t] if kind == 'empty']
lines += ['', '### Scenario coverage', '', '| Area | Retained seed or host examples | Coverage moved to tests |',
          '|---|---|---|',
          '| ACC | U01 linked hospital EDD, U06 week 42, four consent and preference rows | Pending and missing-profile fixtures in test_acc_profile.py |',
          '| HLT | U01 visit results, self-tracked metrics and instructions | Glucose timing in test_thresholds.py and test_hlt_history.py |',
          '| ALR | RPT-001 normal with no case, RPT-002 → C1, RPT-004 → C4, RPT-010 → C9 | Exact 140/90 and doctor closure via tests/conftest.py case fixtures |',
          '| BOT | CV-001 general answer, MSG-015 → C10 accepted handoff | Declined handoff in test_bot_chat.py |',
          '| CLI | C1 resolved, C4 escalated, C9 and C10 not viewed and assigned automatically to Trần Thị B (D-167, proposed) | Viewed and assignment changes in test_cli_queue.py and test_cli_assignment.py |',
          '| TML | Show diaries, images and family messages | Journey empty states in test_tml_journey_pages.py |',
          '| APT | U11 tomorrow at 09:00, U04 no appointment, in the simulated host | test_appointment_demo.py |']
FILES[REPORT] = '\n'.join(lines) + '\n'
FILES[os.path.join(OUT, 'appointment-demo.json')] = json.dumps(APPOINTMENT_DEMO, ensure_ascii=False, indent=2) + '\n'
n_rows = sum(len(v) for v in T.values())


def read(path):
    try:
        with open(path, encoding='utf-8', newline='') as f:
            return f.read()
    except FileNotFoundError:
        return None


TABLE_CSV = re.compile(r'^\d\d_[A-Z][A-Z_]*\.csv$')
os.makedirs(OUT, exist_ok=True)
stale = sorted(f for f in os.listdir(OUT) if TABLE_CSV.match(f) and os.path.join(OUT, f) not in FILES)
if CHECK_ONLY:
    differ = sorted(os.path.relpath(p, ROOT) for p, text in FILES.items() if read(p) != text)
    if differ or stale:
        print('Checks passed, but the files on disk differ from a fresh run:')
        print('\n'.join([f'  differs: {d}' for d in differ] + [f'  not produced by the script: {e}' for e in stale]))
        sys.exit(1)
    print(f'OK — {len(T)} tables, {n_rows} rows; all checks passed; the {len(FILES)} files on disk are identical to a fresh run (nothing written)')
else:
    for old in stale:
        os.remove(os.path.join(OUT, old))
    for p, text in FILES.items():
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    print(f'OK — {len(T)} tables, {n_rows} rows; all checks passed; wrote {len(LOAD_ORDER)} CSV files + seed-report.md + appointment-demo.json')
