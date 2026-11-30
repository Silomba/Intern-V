# LogiTrack

Dispatch receives routes with weighted travel costs. The routing service picks the first path, ignores cheaper alternatives and cannot report unreachable destinations. Repair route cost calculation for non-negative edges.

## Acceptance criteria
- Return minimum travel cost
- Handle cycles
- Return null for unreachable nodes
- Return zero when origin equals destination
- Respect directed edges

Run `node test.cjs` (Node.js required). Starter is deliberately defective. Run `node test.cjs preview` to inspect a sample response.

Git workflow: `git init`, `git add .`, `git commit -m "baseline"`, `git switch -c fix/logitrack`, edit files, run tests, commit, then review `git diff main...HEAD` (use your actual base branch). Never deploy this synthetic training system.
