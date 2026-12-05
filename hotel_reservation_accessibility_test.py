#!/usr/bin/env python3
"""Single-file hotel form and four-case accessibility learning test.
Setup: python -m pip install playwright
       python -m playwright install chromium
Run:   python hotel_reservation_accessibility_test.py
       python hotel_reservation_accessibility_test.py --headed --slow-mo 150
Only Playwright is required. All HTML, CSS, JS, fixtures and reporting are here.

Scope: controlled fixture, not a general WCAG auditor. FIELD metadata supplies
business-required status and intended label relationships independently of DOM.
Visibility covers display/visibility/opacity/rect/clip-path checks used here;
complex occlusion, offscreen labels, language quality and actual screen-reader
speech still need manual review. Names/states come from Chromium's AX tree.
Focus-to-first-error is a requested UX check, not alone a WCAG failure.
"""
import argparse
import html
import json
import re
import sys
from datetime import date, timedelta
from playwright.sync_api import sync_playwright, expect

FIELDS = [
    dict(id='name', label='Full name', tag='input', type='text', required=True),
    dict(id='mobile', label='Mobile number', tag='input', type='tel', required=True),
    dict(id='email', label='Email address', tag='input', type='email', required=True),
    dict(id='checkin', label='Check-in date', tag='input', type='date', required=True),
    dict(id='checkout', label='Check-out date', tag='input', type='date', required=True),
    dict(id='guests', label='Number of guests', tag='input', type='number', required=True),
    dict(id='room', label='Room type', tag='select', required=True),
    dict(id='meal', label='Meal preference', tag='button', required=False),
    dict(id='requests', label='Special requests', tag='textarea', required=False),
]

CSS = """
body{font:17px/1.5 system-ui;background:#f4f7fb;color:#142c48;margin:0;padding:28px}
main{max-width:760px;margin:auto;background:white;padding:28px;border-radius:12px}
h1{color:#111}.field{margin-bottom:20px}.field-label{display:block;font-weight:650}
input,select,textarea,button{font:inherit;padding:10px;box-sizing:border-box}
input,select,textarea{display:block;width:100%;border:1px solid #52657a;border-radius:4px}
button{cursor:pointer;border:2px solid #17365d;background:white;color:#17365d}
#submit{background:#17365d;color:white} :focus-visible{outline:3px solid #111;outline-offset:3px}
.error{color:#a01515;font-weight:600;margin:4px 0}.marker{font-weight:400}
[aria-invalid=true]{border:2px solid #a01515} [hidden]{display:none!important}
#meal-options{padding:10px;border:1px solid #52657a}small{display:block}
"""

JS = r"""
const fields = __FIELDS__;
const broken = __BROKEN__;
const form = document.getElementById('reservation');
let validationRun = 0;
const mealButton = document.getElementById('meal');
const mealPanel = document.getElementById('meal-options');
mealButton.addEventListener('click', () => {
    mealPanel.hidden = !mealPanel.hidden;
    mealButton.setAttribute('aria-expanded', String(!mealPanel.hidden));
    if (!mealPanel.hidden) mealPanel.querySelector('button').focus();
});
mealPanel.addEventListener('click', event => {
    if (!event.target.matches('button')) return;
    mealButton.textContent = event.target.textContent;
    mealPanel.hidden = true;
    mealButton.setAttribute('aria-expanded', 'false');
    mealButton.focus();
});
mealPanel.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        mealPanel.hidden = true;
        mealButton.setAttribute('aria-expanded','false');
        mealButton.focus();
    }
});
function validate(field) {
    const el = document.getElementById(field.id);
    const value = (el.value || '').trim();
    if (field.required && !value) return 'Please provide ' + field.label.toLowerCase() + '.';
    if (!value) return '';
    if (field.id === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value))
        return 'Enter a valid email address, e.g. guest@example.com.';
    if (field.id === 'mobile' && !/^\d{10}$/.test(value))
        return 'Enter a 10-digit mobile number using digits only.';
    if (field.id === 'guests' && (!Number.isInteger(Number(value)) || Number(value)<1 || Number(value)>6))
        return 'Enter a whole number of guests from 1 to 6.';
    if (field.id === 'checkout' && document.getElementById('checkin').value &&
        value <= document.getElementById('checkin').value)
        return 'Choose a check-out date after the check-in date.';
    return '';
}
form.addEventListener('submit', event => {
    event.preventDefault();
    let firstError = null;
    let count = 0;
    fields.forEach(field => {
        const el = document.getElementById(field.id);
        const error = document.getElementById(field.id + '-error');
        const errorId = error.id;
        // Preserve unrelated descriptions such as the mobile format hint.
        let ids = (el.getAttribute('aria-describedby') || '').split(/\s+/)
                    .filter(id => id && id !== errorId);
        el.removeAttribute('aria-invalid');
        error.hidden = true;
        error.textContent = '';
        const message = validate(field);
        if (message) {
            count++;
            if (!firstError) firstError = el;
            el.setAttribute('aria-invalid','true');
            // Deliberate broken fixture: name has no error text.
            if (!(broken && field.id === 'name')) {
                error.textContent = message;
                error.hidden = false;
                // Deliberate broken fixture: mobile error not associated.
                if (!(broken && field.id === 'mobile')) ids.push(errorId);
            }
        }
        if (ids.length) el.setAttribute('aria-describedby', [...new Set(ids)].join(' '));
        else el.removeAttribute('aria-describedby');
    });
    document.getElementById('status').textContent = count
        ? count + ' field(s) need correction.'
        : 'Reservation details validated. This demo does not send a booking.';
    if (firstError && !broken) firstError.focus();
    form.dataset.validationRun = String(++validationRun);
});
"""


def build_html(broken):
    parts = []
    for f in FIELDS:
        fid, tag, title = f['id'], f['tag'], f['label']
        marker = '<span class="marker"> (required)</span>' if f['required'] else ''
        if broken and fid == 'guests':
            marker = ''
        if broken and fid == 'checkin':
            marker = '<span class="marker"> *</span>'
        label = (f'<span class="field-label" id="{fid}-label"><span data-label-text>{title}</span>{marker}</span>'
                 if tag == 'button' else
                 f'<label class="field-label" id="{fid}-label" for="{fid}"><span data-label-text>{title}</span>{marker}</label>')
        if broken and fid in ('name', 'meal'):
            label = ''
        if broken and fid == 'mobile':
            label = label.replace('for="mobile"', 'for="wrong-mobile"')
        if broken and fid == 'checkout':
            label = label.replace('class="field-label"', 'class="field-label" style="display:none"')
        attrs = f'id="{fid}" name="{fid}" class="form-control {fid}"'
        if f['required'] and not (broken and fid in ('checkin', 'guests')):
            # Exercise both allowed programmatic required mechanisms.
            attrs += ' aria-required="true"' if fid == 'room' else ' required'
        if fid == 'email':
            attrs += ' aria-label="Enter your age"' if broken else ' aria-label="Email address"'
        if fid == 'mobile':
            attrs += ' aria-describedby="mobile-hint"'
        if tag == 'input':
            extra = ' min="1" max="6" step="1"' if fid == 'guests' else ''
            control = f'<input {attrs} type="{f["type"]}"{extra}>'
        elif tag == 'select':
            control = f'<select {attrs}><option value="">Choose a room</option><option value="deluxe">Deluxe</option><option value="suite">Suite</option></select>'
        elif tag == 'textarea':
            control = f'<textarea {attrs} rows="3"></textarea>'
        else:
            attrs = f'id="{fid}" class="btn dropdown-toggle btn-default" type="button" aria-expanded="false" aria-controls="meal-options"'
            if not broken:
                attrs += ' aria-labelledby="meal-label"'
            control = f'<button {attrs}>{"▾" if broken else "Choose preference"}</button>'
            control += '<div id="meal-options" hidden><button type="button">Vegetarian</button> <button type="button">No preference</button></div>'
        hint = '<small id="mobile-hint">Use a 10-digit mobile number.</small>' if fid == 'mobile' else ''
        parts.append(f'<div class="field" data-field="{fid}">{label}{control}{hint}<p class="error" id="{fid}-error" hidden></p></div>')
    script = JS.replace('__FIELDS__', json.dumps(FIELDS)).replace('__BROKEN__', json.dumps(broken))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<title>Hotel reservation accessibility lab</title><style>' + CSS + '</style></head><body><main>'
            '<h1>Hotel reservation</h1><p>Demo form: no data is sent and no booking is made.</p>'
            '<form id="reservation" novalidate>' + ''.join(parts) +
            '<button id="submit" type="submit">Validate reservation</button>'
            '<p id="status" role="status"></p></form></main><script>' + script + '</script></body></html>')


VISIBLE = r"""el => {
    if (!el || !el.textContent.trim()) return false;
    for (let node=el; node && node.nodeType===1; node=node.parentElement) {
        const s=getComputedStyle(node);
        if (node.hidden || s.display==='none' || s.visibility==='hidden' ||
            s.visibility==='collapse' || Number(s.opacity)===0 || s.clipPath==='inset(50%)') return false;
    }
    const r=el.getBoundingClientRect();
    return r.width>0 && r.height>0;
}"""


def visible_text(locator):
    return locator.count() == 1 and locator.evaluate(VISIBLE)


def normalize(text):
    # Case/punctuation/whitespace normalization for this English sample.
    return ' '.join(re.findall(r'\w+', text.casefold()))


class Report:
    def __init__(self, version):
        self.version, self.rows = version, []

    def add(self, case, field, check, ok, criterion, actual, expected, recommendations):
        self.rows.append(dict(case=case, field=field, check=check, passed=bool(ok),
                              criterion=criterion, actual=actual, expected=expected,
                              recommendations=recommendations))

    def show(self):
        print('\n' + '=' * 65 + '\n' + self.version.upper() + '\n' + '=' * 65)
        for case in (1, 2, 3, 4):
            rows = [r for r in self.rows if r['case'] == case]
            print(f'Case {case}: {sum(r["passed"] for r in rows)}/{len(rows)} checks passed')
        failures = [r for r in self.rows if not r['passed']]
        for n, r in enumerate(failures, 1):
            print(f'\nIssue {n} | Case {r["case"]} | {r["field"]} | {r["check"]}')
            print('Criterion / guidance:', r['criterion'])
            print('Actual:', r['actual'])
            print('Expected:', r['expected'])
            print('Recommendation:')
            for i, rec in enumerate(r['recommendations'], 1):
                print(f'{i}. {rec}')
        print(f'\nTOTAL: {len(self.rows)-len(failures)}/{len(self.rows)} checks passed; {len(failures)} findings.')
        return failures


def ax_node(cdp, selector):
    """Read Chromium-computed accessible name, description and states."""
    root = cdp.send('DOM.getDocument')['root']['nodeId']
    node_id = cdp.send('DOM.querySelector', dict(nodeId=root, selector=selector))['nodeId']
    backend = cdp.send('DOM.describeNode', dict(nodeId=node_id))['node']['backendNodeId']
    nodes = cdp.send('Accessibility.getPartialAXTree', dict(backendNodeId=backend, fetchRelatives=False))['nodes']
    node = next(n for n in nodes if n.get('backendDOMNodeId') == backend)
    props = {p['name']: p['value'].get('value') for p in node.get('properties', [])}
    return dict(name=node.get('name', {}).get('value', ''),
                description=node.get('description', {}).get('value', ''), props=props)


def static_checks(page, cdp, report):
    ids = page.locator('[id]').evaluate_all('els => els.map(el => el.id)')
    for f in FIELDS:
        fid, tag = f['id'], f['tag']
        control = page.locator('#' + fid)
        label = page.locator(f'[data-field="{fid}"] > .field-label')
        ref = f'<{tag}> with id="{fid}" and class="{control.get_attribute("class")}"'
        visible = visible_text(label)
        if tag == 'button':
            label_recs = [f'Provide a visible label using a <span> for {ref}, e.g. "{f["label"]}".',
                          'Assign a unique id to the <span> and reference it using aria-labelledby on the button.',
                          'Ensure the span id matches an aria-labelledby ID reference exactly.']
        else:
            label_recs = [f'Provide a visible label using <label> for {ref}, e.g. "{f["label"]}".',
                          f'Use the unique input/control id "{fid}" and set the label for attribute to "{fid}".',
                          'Keep the label visible, including after users enter a value.']
        report.add(1, fid, 'Visible label', visible, '3.3.2 — Labels or Instructions',
                   f'{ref} has no visible purpose label in this fixture.',
                   'The control has a visible, meaningful purpose label.', label_recs)
        ax = ax_node(cdp, '#' + fid)
        if visible:
            associated = control.evaluate(r"""el => {
                const label=el.closest('[data-field]').querySelector('.field-label');
                const ids=(el.getAttribute('aria-labelledby')||'').split(/\s+/);
                return [...(el.labels||[])].includes(label) || (label.id && ids.includes(label.id));
            }""") and ids.count(fid) == 1
            report.add(1, fid, 'Label association', associated, '1.3.1 — Info and Relationships',
                       f'The visible label is not properly associated with {ref}.',
                       'The intended visible label is programmatically associated with its control.', label_recs)
            label_text = label.locator('[data-label-text]').inner_text().strip()
            name = ax['name']
            # Full normalized label phrase must occur; exact equality is unnecessary.
            match = f' {normalize(label_text)} ' in f' {normalize(name)} '
            report.add(2, fid, 'Label in computed name', match, '2.5.3 — Label in Name',
                       f'Visible label is "{label_text}"; Chromium-computed name is "{name}".',
                       'The accessible name contains the visible label text.',
                       ['Associate the visible label correctly.',
                        f'Remove a conflicting aria-label, or update the effective naming source to include "{label_text}".',
                        'If aria-labelledby is present, check its references because it takes precedence over aria-label.'])
        if f['required']:
            native = control.evaluate('el => el.required === true')
            aria = control.get_attribute('aria-required') == 'true'
            exposed = ax['props'].get('required', 'not reported by Chromium')
            report.add(4, fid, 'Programmatic required state', native or aria,
                       'Required-state check; related to 1.3.1 / 3.3.2',
                       f'{ref} is required by the form rules; required={native}, aria-required={aria}, AX required={exposed}.',
                       'Required status is programmatically available.',
                       [f'Add required to the supported native {tag}, or aria-required="true" to the supported control.',
                        'Retain validation logic: aria-required alone does not enforce input validation.'])
            marker = label.locator('.marker') if label.count() else None
            marker_text = marker.inner_text().strip() if marker is not None and visible_text(marker) else ''
            report.add(4, fid, 'Visible required indicator', bool(marker_text), '3.3.2 — Labels or Instructions',
                       f'{ref} is required but has no visible required indicator in this sample.',
                       'Users can identify that this field is required.',
                       ['Add "(required)" or an asterisk next to the visible label.',
                        'If using an asterisk, explain before the form: Fields marked with an asterisk (*) are required.'])
            if '*' in marker_text:
                explanation = page.locator('#required-note')
                explained = visible_text(explanation) and 'required' in explanation.inner_text().lower()
                report.add(4, fid, 'Asterisk explanation', explained, '3.3.2 — Labels or Instructions',
                           'The required-field asterisk has no visible explanation before the form.',
                           'The meaning of the asterisk is explained.',
                           ['Provide before the form: Fields marked with an asterisk (*) are required.'])


def valid_values():
    return dict(name='Demo Guest', mobile='9876543210', email='guest@example.com',
                checkin=(date.today()+timedelta(days=10)).isoformat(),
                checkout=(date.today()+timedelta(days=12)).isoformat(), guests='2', room='deluxe')


def fill(page, values):
    for fid, value in values.items():
        if fid == 'room':
            page.locator('#room').select_option(value)
        else:
            page.locator('#' + fid).fill(value)


def submit(page):
    form = page.locator('#reservation')
    before = int(form.get_attribute('data-validation-run') or '0')
    page.locator('#submit').click()
    expect(form).to_have_attribute('data-validation-run', str(before+1))


def error_checks(page, cdp, report, scenario, expected_ids):
    submit(page)
    for fid in expected_ids:
        control, error = page.locator('#'+fid), page.locator('#'+fid+'-error')
        present = visible_text(error)
        recs = [f'Provide a descriptive error identifying what is wrong with "{fid}" and how to correct it.',
                f'Give its error container a unique id, e.g. "{fid}-error", and include it in the control aria-describedby.',
                'Preserve existing description IDs such as format hints.',
                'On failed submission, move focus to the first erroneous field; avoid repeated announcements.']
        report.add(3, fid, scenario+' / error text', present, '3.3.1 — Error Identification',
                   f'After {scenario}, invalid field "{fid}" has no visible error text.',
                   'An invalid field is identified and its error described in text.', recs)
        if present:
            refs = (control.get_attribute('aria-describedby') or '').split()
            error_id = error.get_attribute('id')
            unique = page.locator('[id]').evaluate_all('(els,id)=>els.filter(e=>e.id===id).length', error_id) == 1
            message = error.inner_text().strip()
            desc = ax_node(cdp, '#'+fid)['description']
            associated = error_id in refs and unique and normalize(message) in normalize(desc)
            report.add(3, fid, scenario+' / error association', associated,
                       '1.3.1 — Info and Relationships (sample aria-describedby technique)',
                       f'Error "{message}" is not exposed as the description of field "{fid}". AX description: "{desc}".',
                       'The error is associated with its corresponding field.', recs)
        report.add(3, fid, scenario+' / invalid state', control.get_attribute('aria-invalid') == 'true',
                   'ARIA validation-state check', f'Invalid field "{fid}" does not expose aria-invalid="true".',
                   'After validation failure the field exposes invalid state.',
                   ['Set aria-invalid="true" when validation detects an error; clear it when corrected.'])
    actual_focus = page.evaluate('document.activeElement.id')
    report.add(3, 'form', scenario+' / first-error focus', actual_focus == expected_ids[0],
               'Requested interaction / UX check (not a standalone WCAG failure)',
               f'Focus is on "{actual_focus}" instead of first invalid field "{expected_ids[0]}".',
               'After failed submission, focus moves to the first invalid field.',
               ['Render error messages and associate them first.',
                'Call focus() on the first erroneous field after the user submits.'])


def run_version(browser, broken):
    page = browser.new_page()
    report = Report('Broken version' if broken else 'Corrected version')
    cdp = page.context.new_cdp_session(page)
    try:
        page.set_content(build_html(broken))
        static_checks(page, cdp, report)
        required_ids = [f['id'] for f in FIELDS if f['required']]
        # A valid untouched form must not be required to display errors.
        error_checks(page, cdp, report, 'empty submission', required_ids)
        fill(page, valid_values())
        fill(page, dict(email='not-an-email', mobile='123', guests='0',
                        checkout=date.today().isoformat()))
        error_checks(page, cdp, report, 'invalid-value submission',
                     ['mobile', 'email', 'checkout', 'guests'])
        fill(page, valid_values())
        submit(page)
        expect(page.locator('#status')).to_contain_text('Reservation details validated')
        stale = page.locator('[aria-invalid="true"]').count()
        visible_errors = page.locator('.error:visible').count()
        stale_refs = page.locator('[aria-describedby]').evaluate_all(
            "els => els.some(e=>(e.getAttribute('aria-describedby')||'').split(/\\s+/).some(id=>id.endsWith('-error')))"
        )
        report.add(3, 'form', 'Error cleanup after correction', not(stale or visible_errors or stale_refs),
                   'Validation cleanup check', 'Corrected fields retain stale errors or invalid states.',
                   'Corrected submission clears errors, invalid states and obsolete description references.',
                   ['Clear resolved error text and aria-invalid; remove only resolved error IDs from aria-describedby.'])
        hint_retained = 'mobile-hint' in (page.locator('#mobile').get_attribute('aria-describedby') or '').split()
        report.add(3, 'mobile', 'Preserve existing description', hint_retained,
                   'Description preservation check', 'Mobile format hint association was removed.',
                   'Existing hint references survive validation and correction.',
                   ['Keep the existing hint IDs when adding or removing error IDs.'])
        failures = report.show()
        return report, failures
    finally:
        cdp.detach()
        page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--headed', action='store_true', help='Show Chromium while checks run')
    parser.add_argument('--slow-mo', type=int, default=0, help='Delay browser actions in milliseconds')
    parser.add_argument('--mode', choices=['both', 'broken', 'corrected'], default='both')
    args = parser.parse_args()
    reports = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headed, slow_mo=args.slow_mo)
        try:
            for broken in ([True, False] if args.mode == 'both' else [args.mode == 'broken']):
                report, failures = run_version(browser, broken)
                reports.append(report)
                if broken:
                    found = {r['case'] for r in failures}
                    if found != {1, 2, 3, 4}:
                        raise AssertionError(f'Expected broken findings in all four cases; got {found}')
                elif failures:
                    raise AssertionError('Corrected sample has unexpected findings; review output.')
        finally:
            browser.close()
    print('\nTEST VERIFIED: Expected fixture behavior matched.')
    print('Scope: these four checks only. No actual screen-reader speech or full WCAG compliance verified.')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'\nEXECUTION / TEST ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
