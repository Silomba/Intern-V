# FinCore

A retrying payment client can debit the same synthetic account twice. Repair idempotency handling, balance validation and integer amount checks. This is not a real payment service.

## Acceptance criteria
- Require a valid positive integer amount
- Reject insufficient funds
- Return previous result on identical retry
- Reject conflicting reuse of a key
- Preserve prior ledger entries

Run `node test.cjs` (Node.js required). Starter is deliberately defective. Run `node test.cjs preview` to inspect a sample response.

Git workflow: `git init`, `git add .`, `git commit -m "baseline"`, `git switch -c fix/fincore`, edit files, run tests, commit, then review `git diff main...HEAD` (use your actual base branch). Never deploy this synthetic training system.
