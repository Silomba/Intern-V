"""ELI fallback review. No model calls or student-code execution in local mode."""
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
