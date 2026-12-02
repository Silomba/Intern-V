"""ELI code-review report validation and offline evidence checks."""
import json
SCHEMA="""CREATE TABLE IF NOT EXISTS eli_reviews(
evidence_id INTEGER PRIMARY KEY REFERENCES evidence(id),
feedback TEXT NOT NULL,
source TEXT NOT NULL CHECK(source IN ('local','live')),
created BIGINT NOT NULL DEFAULT 0);"""

def local_review(data):
    snap=data['snapshot']
    lines=['ELI — local rule-based engineering feedback (not a live AI review).',
           'Evidence: '+data['title']+'. Completion and results are reported by the practice workspace, not independently verified.']
    tests=snap.get('tests')
    if isinstance(tests,list):
        valid=[t for t in tests if isinstance(t,dict) and type(t.get('pass')) is bool]
        if valid:
            passed=sum(t['pass'] for t in valid)
            lines.append(f'Recorded checks: {passed}/{len(valid)} passed. These are supplied visible-test outcomes, not new test executions.')
            if passed<len(valid):
                failed=next(t for t in valid if not t['pass'])
                lines.append('Investigate the first recorded failure: '+str(failed.get('label','unnamed check'))[:180]+'.')
        else:lines.append('No usable individual test results were included. Record inputs, expected outputs and actual results.')
    else:lines.append('No current individual test results were included. Check whether the task requires tests and record the verification evidence.')
    notes=snap.get('notes')
    if not isinstance(notes,str) or len(notes.strip())<40:lines.append('Documentation: expand the explanation of the defect, decision, verification and remaining risks.')
    else:lines.append('Documentation: investigation notes were included. Check that each claim is supported by a specific observation or test.')
    if snap.get('aiAssisted') or snap.get('assisted'):lines.append('Assistance was recorded; be prepared to explain the implementation independently.')
    if data.get('criteria'):lines.append('Acceptance criteria: verify every supplied criterion individually and identify any that lack evidence.')
    if data['kind']=='project':
        lines.append('Next step: inspect the reviewed source for input validation and error handling; add a boundary or regression test, and explain why the snapshot fixes the issue.')
    else:lines.append('Next step: explain one alternative decision and its trade-offs; relate the chosen solution to the acceptance criteria.')
    lines.append('This feedback does not certify correctness, code quality or professional competence. The existing practice result is unchanged.')
    return '\n\n'.join(lines)


CATEGORIES=('correctness','maintainability','security','testing','requirements','documentation')
SEVERITIES=('blocking','major','minor')
VERDICTS=('changes_requested','no_blocking_findings','insufficient_evidence')

def sources(data):
    snap=data.get('snapshot',{})
    files=snap.get('files')
    if isinstance(files,dict):
        return {k:v for k,v in files.items() if isinstance(k,str) and len(k)<=100 and isinstance(v,str)}
    if isinstance(snap.get('code'),str) and snap['code'].strip():
        return {'assignment.js':snap['code']}
    return {}

def clean_text(value,limit):
    if not isinstance(value,str) or not 1<=len(value.strip())<=limit:raise ValueError('Invalid review text')
    return value.strip()

def validate_report(report,data):
    """Reject malformed output and invented file/line citations; never run code."""
    if not isinstance(report,dict) or set(report)!=set(('summary','verdict','findings','next_step')):raise ValueError('Invalid report')
    if report['verdict'] not in VERDICTS:raise ValueError('Invalid verdict')
    clean_text(report['summary'],700);clean_text(report['next_step'],500)
    findings=report['findings']
    if not isinstance(findings,list) or len(findings)>6:raise ValueError('Invalid findings')
    files=sources(data)
    for item in findings:
        if not isinstance(item,dict) or set(item)!=set(('category','severity','title','file','line','evidence','recommendation')):raise ValueError('Invalid finding')
        if item['category'] not in CATEGORIES or item['severity'] not in SEVERITIES:raise ValueError('Invalid finding type')
        clean_text(item['title'],120);clean_text(item['evidence'],500);clean_text(item['recommendation'],500)
        file=item['file'];line=item['line']
        if file is None:
            if line is not None:raise ValueError('Line without source')
        else:
            if not isinstance(file,str) or file not in files or type(line) is not int:raise ValueError('Unknown source location')
            lines=files[file].splitlines()
            if not 1<=line<=len(lines):raise ValueError('Unknown source line')
            # For source-linked findings, the exact quoted text must appear on the cited line.
            if item['evidence'].strip() not in lines[line-1]:raise ValueError('Source evidence does not match')
    if report['verdict']=='no_blocking_findings' and any(x['severity'] in ('blocking','major') for x in findings):raise ValueError('Inconsistent verdict')
    if report['verdict']=='changes_requested' and not findings:raise ValueError('Missing findings')
    if not files and report['verdict']=='no_blocking_findings':raise ValueError('No code to assess')
    return report

def pack(report,data):
    return json.dumps({'format':'eli-code-review-v1','report':validate_report(report,data)},ensure_ascii=False)

def unpack(feedback):
    try:
        obj=json.loads(feedback)
        if isinstance(obj,dict) and obj.get('format')=='eli-code-review-v1' and isinstance(obj.get('report'),dict):return obj['report']
    except (TypeError,ValueError,RecursionError):pass
    return None

def local_report(data):
    snap=data['snapshot']; checks=snap.get('tests')
    checks=[t for t in checks if isinstance(t,dict) and type(t.get('pass')) is bool] if isinstance(checks,list) else []
    findings=[]
    for t in [t for t in checks if not t['pass']][:3]:
        findings.append({'category':'testing','severity':'major','title':'Recorded failing check','file':None,'line':None,'evidence':str(t.get('label') or 'Unnamed check')[:200]+': '+str(t.get('error') or 'Reported failure')[:250],'recommendation':'Reproduce this check, compare expected and observed behavior, and rerun after a focused change.'})
    if not checks:
        findings.append({'category':'testing','severity':'major','title':'No current test evidence','file':None,'line':None,'evidence':'The selected snapshot contains no usable individual test results.','recommendation':'Run relevant checks and submit an updated snapshot with recorded outcomes.'})
    if not sources(data):
        findings.append({'category':'documentation','severity':'minor','title':'No source code included','file':None,'line':None,'evidence':'This snapshot contains no source code to inspect.','recommendation':'For a coding task, include the submitted implementation. For written work, explain the reasoning and constraints.'})
    if not isinstance(snap.get('notes'),str) or len(snap['notes'].strip())<40:
        findings.append({'category':'documentation','severity':'minor','title':'Expand engineering explanation','file':None,'line':None,'evidence':'Investigation notes are absent or shorter than 40 characters.','recommendation':'Record the problem, attempted approach, verification and remaining risks.'})
    result={'summary':'Offline evidence checks only — not a live AI review. '+(f'{sum(t["pass"] for t in checks)}/{len(checks)} supplied checks passed. ' if checks else '')+'No independent code analysis or test execution has occurred.',
            'verdict':'changes_requested' if any(not t['pass'] for t in checks) else 'insufficient_evidence','findings':findings,'next_step':'Address the recorded issues, run relevant checks, and request a new review of your revised submission.'}
    return pack(result,data)
