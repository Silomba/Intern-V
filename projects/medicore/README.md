# MediCore

A synthetic patient portal leaks records to unauthorized users. Fix server-side access decisions and return only necessary fields. No actual patient information is used.

## Acceptance criteria
- Reject anonymous access
- Allow clinician assigned to patient
- Allow patient to see own record
- Reject other users
- Exclude internal notes from returned data

Run `node test.cjs` (Node.js required). Starter is deliberately defective. Run `node test.cjs preview` to inspect a sample response.

Git workflow: `git init`, `git add .`, `git commit -m "baseline"`, `git switch -c fix/medicore`, edit files, run tests, commit, then review `git diff main...HEAD` (use your actual base branch). Never deploy this synthetic training system.
