# V3.0 Cloud beta update

See [DEPLOY.md](DEPLOY.md) for the hosted deployment guide, verification and limitations. The original V2.3 local instructions remain below.

# V2.3 — Optional AI engineering lab

Seven live AI coaching activities are available: virtual mentor conversation, debugging, code review, test design, personalized learning, incident response and technical interview practice. The existing V2.2 workplace and six scripted colleagues remain available without AI. In XAMPP/static mode, AI lab provides clearly labeled local rule-based guidance only.

## Run live AI (Windows PowerShell)

1. Install Python 3 (no third-party runtime packages needed). Extract the ZIP and open PowerShell inside `codewitheli-workplace`.
2. Create an API key in your own OpenAI API project and configure API billing/limits if needed. ChatGPT subscriptions do not include API usage. Never paste the key into this app, browser JavaScript, source control, or chat. In PowerShell, enter it privately using the following commands (the key is held in the server process environment):

```powershell
$secure = Read-Host 'OpenAI API key' -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secure).Password
Remove-Variable secure
$env:CWE_AI_MODEL = 'gpt-5-mini'
py portal.py --port 8080
```

The model is configurable through `CWE_AI_MODEL`; use an available Responses API model. Open `http://127.0.0.1:8080/portal`, register a student account and sign in, then choose **Open engineering workplace → AI engineering lab**. No administrator is required for AI; `py portal.py --create-admin` is only for the optional human-review portal. The API key stays in Python. Stop the server with Ctrl+C, then use `Remove-Item Env:OPENAI_API_KEY` to clear the shell variable. Keep the server on loopback; it is not for public hosting.

## How AI works

- Pick a coaching activity, simulated colleague, and project/ticket/incident/competency context. Repository and ticket context contains the issue and visible tests; source and notes are opt-in. Competency context contains aggregate task results and unfinished ticket titles, not student account details. Marked stale tests must not be treated as current evidence.
- Enter a question, preview the exact JSON payload, review it for sensitive information, tick consent, and click Send to AI. Changes invalidate the preview. Previous answer/question may be explicitly included for a follow-up. No background AI calls; no AI agents operate independently.
- Python sends a bounded request to the OpenAI Responses API (`store: false`), with no tools and role-specific coaching instructions. The provider may still process/retain information under its own API policies. API charges may apply. The browser never receives the key. Outputs are rendered as escaped text, not executable HTML or code. AI cannot run tests, edit files, change grades or make autonomous decisions.
- Assessment mode disables AI and local hints in the lab (honor system only; not secure proctoring). AI feedback is advisory. Existing automated tests determine objective practice checks, and human review is required for credible assessment. Successful AI responses are logged locally by mode, context ID and time; source and answers are not automatically logged. Ticket/repository reviews include a separate `aiAssisted` field. The full workplace evidence export includes the last 200 successful AI-use records. The existing reference-use indicator is separate and does not prove independence.
- Local account API requires student authentication, same-origin requests and a CSRF token. Limits: five requests per student/minute, 30 requests/hour across server, at most two concurrent requests, 24 KB serialized context and 1,400 maximum output tokens. Limits reset on server restart and do not replace API account budgets. The server may return configuration, provider, or rate-limit errors; offline guidance remains available. Provider integration is tested with mocks, not a live key.
- The portal's same-origin fetch CSP is enabled only for the authenticated workplace; its code runner is a separate worker script with network-blocking CSP. Static mode retains the previous blob worker. This is a local training environment, not a hardened sandbox or public hosting architecture. Only run trusted training code; independent execution sandbox review is still required.
- Account-mode drafts are scoped to the local account/browser. XAMPP drafts are separate; export backups before migrating. Same origin/port preserves prior local progress. Do not submit real confidential, customer, student or patient data.

## Tests

From the extracted folder, run `node tests/check.js`, `node tests/check-projects.cjs`, `py tests/check-portal.py`, `py tests/check-ai.py`. Browser fixture: install Playwright (`py -m pip install playwright`, `py -m playwright install chromium`) then `py tests/check-ai-browser.py`, `py tests/check-team.py`. Browser fixtures mock local storage and omit CSP; AI browser fixture mocks network calls. Live API response quality, real-browser HTTP/CSP integration and production security require independent validation. Official API reference: https://developers.openai.com/api/reference/resources/responses/methods/create

---

# V2.2 — Team operations update

This version preserves the existing V2.1 workspace, onboarding, 24 tickets, five runnable mini-services, 12-week roadmap and optional local human-review portal. Existing localStorage keys are unchanged. Back up the previous folder and export progress before upgrading; use the same browser, URL and port to retain local progress. Do not reset browser storage.

## First launch and modes
- Solo internship (default): all virtual colleagues and tasks work locally without other students or a paid AI service.
- Collaborative practice: instructions for using external Git and peer pull requests. No built-in multi-user editing, live chat or synchronized repositories.
- Mentored practice: export the workplace or team evidence and submit via the optional Python/SQLite portal. The human mentor needs an administrator-created account. No automatic mentor assignment or live messaging.
- Choose a mode on the name-entry screen or in Team & standups / Settings & data. Existing users do not need to redo onboarding. Practice assistance modes (learning/workplace/assessment) are separate.

## Team & standups
The team engine (`team-engine.js`) generates deterministic messages as students work. Open the team hub to read/acknowledge messages, inspect project handoff readiness, complete meetings, respond to CR-07, resolve a simulated merge, escalate blockers, and view a supervisor check-in. The inbox mentor channel uses selected repository and current visible test outcomes as context. The simulated team generates updates when the application renders following relevant events; it does not run when the website is closed. No external AI or background communication is used.

- Initial messages introduce the registration issue and client acceptance criteria.
- Failing/passing tests, practice reviews, incident recovery and reported blockers trigger updates. Release dependencies reflect whether reviewed source is still current. These are practice handoffs, not actual deployments.
- Three decision meetings: sprint planning, technical disagreement and blameless retrospective. Planning unlocks a waitlist change request; the request is a planning exercise, not a new implemented feature.
- Merge exercise: edit a standalone conflict-marked JavaScript file so the release label preserves QA status and the internal-use warning. A canonical text-contract check (not a full Git merge or semantic code validator) checks the result. It cannot change the main repositories.
- Supervisor check-in summarizes actual recorded local work. Written notes and decisions are practice evidence; automated feedback does not establish competence, intelligence or dedication.
- Export team evidence from Portfolio, or use Export workplace evidence (which now includes team data). All simulation state stays in local browser storage; accounts and human reviews use the optional local portal. Do not include sensitive information.

## Verification
Run `node tests/check.js`, `node tests/check-projects.cjs`, `python tests/check-portal.py`, `python tests/check-team.py`, `python tests/check-onboarding.py --fixture`, and `python tests/check-browser-fixture.py` from the project directory. Browser tests require Playwright and Chromium; set CHROMIUM_PATH if needed. Team fixture and legacy fixture use mocked localStorage and omit CSP. Use `python tests/check-team.py --http` and `python tests/check-onboarding.py` for real HTTP/CSP testing on your own machine. Direct browser navigation was blocked by the build environment administrator policy. The optional portal remains a local development pilot, not suitable for public hosting. No actual multiplayer, live AI, external Git hosting or secure multi-language execution was implemented.

---

# CodeWithEli Engineering Workplace — v2.1
**A software engineering career simulator, not an accredited internship or employment placement.**

## Quick start (Windows / XAMPP)
1. Extract the ZIP. Copy the `codewitheli-workplace` folder into `C:\xampp\htdocs\`.
2. Open XAMPP and start Apache. MySQL is not required.
3. Visit `http://localhost/codewitheli-workplace/` in a modern browser.
4. Enter a first name or nickname (or continue without a name), then follow or skip the six quick-start cards.
5. Open Project repositories > CampusFlow. Run tests before editing. The starter intentionally fails some checks.

Alternatively, run `py -m http.server 8080 --bind 127.0.0.1` inside the folder and open `http://127.0.0.1:8080/`. Serve over HTTP rather than opening index.html directly. The basic version runs without a login, API key, package installation or internet connection. Progress is stored in local browser storage. Use the same browser and URL. Export before resetting or clearing browser data. Previous v1 browser data can migrate when served under the same origin.

## Optional account and human-review portal (Python 3; no third-party packages)
This is a separate local pilot backend, not a public hosting configuration. Open PowerShell inside the extracted folder:

```powershell
py portal.py --create-admin
py portal.py --port 8080
```
Enter a unique admin username, display name and password (12–128 characters). Visit `http://127.0.0.1:8080/portal`. If port 8080 is occupied, choose another port. Stop with Ctrl+C. Do not run the static Python server on the same port simultaneously. Students can register, administrators can create mentor accounts, mentors can download and review submitted evidence. Each student has a separate local workspace key. Students submit via Portfolio > Export workplace evidence, return to Account portal, choose the exported JSON, add a title and submit. Reviews appear in the student's account. The SQLite database is created in `%USERPROFILE%\.codewitheli\portal.sqlite3` (or `~/.codewitheli/portal.sqlite3` on other systems). Back up the database while the portal is stopped; no demo passwords or precreated accounts ship with the ZIP. Data in the browser is not automatically synced across devices: the database archives submitted evidence and human feedback. The portal uses parameterized SQL, PBKDF2 password hashes, expiring HTTP-only SameSite session cookies, origin/CSRF checks and role-based submission access. It is **loopback-only**, not hardened for public deployment: no TLS, rate limiting, MFA, password recovery, cohort isolation, retention UI or external security audit. All mentors/admins in a local pilot can see all submitted evidence; students can see their own. Use synthetic data only. The database is outside the web folder; do not publicly serve the database or expose this development server.

## First-launch onboarding (v2.1)
The first launch asks for a display name and offers six skippable orientation cards: Overview, roadmap, tickets, repositories, team/incidents, and competencies/portfolio. Next and Back navigate the guide; Skip tour or Escape closes it. The name and completion flag are stored with the existing local profile, including per-account storage in portal mode. Returning users go straight to the dashboard; existing V2 users see the guide once with their saved name prefilled. Use Quick start guide in the sidebar to replay the cards, and Settings & data to change the name. Resetting all progress also resets onboarding. No onboarding event affects assessment or participation. If storage is blocked, completion cannot persist across reloads.

## What's included
- New navy/slate/indigo interface; responsive dashboard, ticket backlog, workspaces, command center, sprint board, mentor inbox, competency and portfolio views.
- 24 original structured engineering assignments across nine tracks, six executable JavaScript function exercises, 32 tests, six scripted colleagues, standup and review history.
- Five multi-file runnable JavaScript services (15 source files, 30 regression tests): CampusFlow registration, TradeFlow checkout, MediCore record access, FinCore payment retry, LogiTrack route selection. Synthetic data; code is real, systems are miniature service simulations, not full production apps. Every project starts with intentional bugs.
- Repository editor, selected API request preview, failing/passing regression checks, baseline comparisons, local commit snapshots, review request, post-review reference and source export. A passing review requires all current visible tests, correct engineering decision, snapshot, and explanation length. It does not semantically grade the explanation.
- Twelve-week flexible roadmap with milestone-based simulated roles, adaptive recommendation using existing scores, assistance preferences, technical interview practice, sprint board and scripted incident response.
- Local SQLite account portal for human assessment. Source and evidence exports allow independent review.

## Recommended first assignment
Open CampusFlow > inspect issue and logs > run regression tests > open service.js > investigate missing prerequisites, duplicates and capacity checks > edit and run tests > send a sample API request > write a commit message and save snapshot > choose a decision and document the diagnosis and verification > request review > examine debrief. Run an actual Git workflow separately below. Never treat visible client-side tests or self-reported notes as verified qualifications.

## Real Git / local editor workflow
Node.js is only needed to run the standalone CLI tests, not the browser. Open PowerShell inside this folder:

```powershell
cd projects\campusflow
node test.cjs
node test.cjs preview
git init -b main
git add .
git commit -m "baseline: training repository"
git switch -c fix/CF-201
# edit service.js with your preferred editor, then run node test.cjs
git add .
git commit -m "fix: validate course registration"
git diff main...HEAD
```
The browser exports a JSON file with the source, notes and snapshots. To apply the export to its corresponding local project, return to the root folder and run:

```powershell
node projects/import-source.cjs "C:\path\to\campusflow-source.json"
```
This overwrites the three training source files. Commit or back them up first. Inspect any code before running it. Browser snapshots are simulated source control, not actual Git objects. Push to your own private training repository only if you choose; no GitHub integration is configured.

## Assessment / safety
The old assignment grading uses visible test checks, multiple choice and keyword coverage; the new repositories use tests, an engineering decision, a source snapshot and a written submission. The latter is checked for presence, not verified for reasoning or quality. Scripted mentor responses and the operational incident are illustrative and are not AI or live telemetry. Assistance mode hides in-app references but cannot prevent external help or inspecting the local source. Recorded active days, revision count, standups and other activity are not measures of personal dedication, intelligence or employment suitability. Human reviewers must verify originality, maintainability, reasoning and communication. All model answers and test cases are shipped locally. The browser Worker has a time limit and a restrictive CSP; this is not a hardened untrusted-code sandbox. Only run your own reviewed code; never run untrusted code on a server. No third-party services are contacted. Avoid real credentials, private information and company source code.

## Verification
`node tests/check.js` checks original 24 missions, all six reference implementations (32 tests), eight original view renderers, scoring and mocked persistence. `node tests/check-projects.cjs` verifies all five defective starters fail at least one test and all 30 reference tests pass without input mutation. `py tests/check-portal.py` checks real HTTP login, roles, mentor creation, CSRF rejection, cross-student access, submission, review and logout using a temporary SQLite database. A Chromium fixture with CSS and app scripts loaded from files exercised all nav views, real Web Worker execution for CampusFlow, code edits, tests, review and incident closure. Direct HTTP browser navigation was blocked by the build environment; the fixture used mocked browser storage and omitted the meta CSP. The packaged site has the CSP enabled. Manually verify actual browser navigation, CSP/Worker behavior, downloads, storage persistence and mobile behavior on your machine. No public deployment/security audit was performed.

## Remaining production work
A full version requires a hardened isolated execution service, multi-language runtime, real hosted Git/CI integrations, actual multi-user team editing and messaging, AI backed by validated scenario templates, richer projects and changing requirements, SQL/real databases and infrastructure labs, accessibility and load/security audits, institution cohorts, validated competency rubrics, and university/employer pilots. The portal is a local pilot, not production SaaS. No paid service, external AI, verified credentials, job placement or employer access is included.

### Onboarding test
With Playwright and Chromium installed, run `python tests/check-onboarding.py` to verify the guide over local HTTP. In restricted environments, `python tests/check-onboarding.py --fixture` exercises the UI with mocked storage and without CSP. The fixture passed in this build; real browser navigation was blocked by the build environment.
