# CampusFlow

The registrar reports that ineligible students can register and capacity is exceeded. Repair the registration service without changing the API contract. Each request receives a synthetic database snapshot.

## Acceptance criteria
- Reject missing prerequisites
- Reject duplicate enrollments
- Reject a full course
- Preserve original input data
- Return the agreed response codes

Run `node test.cjs` (Node.js required). Starter is deliberately defective. Run `node test.cjs preview` to inspect a sample response.

Git workflow: `git init`, `git add .`, `git commit -m "baseline"`, `git switch -c fix/campusflow`, edit files, run tests, commit, then review `git diff main...HEAD` (use your actual base branch). Never deploy this synthetic training system.
