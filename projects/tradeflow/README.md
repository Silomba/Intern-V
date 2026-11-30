# TradeFlow

Support reports negative inventory and fractional quantities. The checkout API receives stock and cart items. Validate the entire order before calculating an inventory update.

## Acceptance criteria
- Reject invalid or non-integer quantity
- Combine duplicate SKU lines
- Reject unavailable stock
- Calculate cents as integers
- Do not mutate inventory

Run `node test.cjs` (Node.js required). Starter is deliberately defective. Run `node test.cjs preview` to inspect a sample response.

Git workflow: `git init`, `git add .`, `git commit -m "baseline"`, `git switch -c fix/tradeflow`, edit files, run tests, commit, then review `git diff main...HEAD` (use your actual base branch). Never deploy this synthetic training system.
