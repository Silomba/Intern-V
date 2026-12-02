# CodeWithEli Engineering Workplace V3.0 — hosted beta

Status: deployment candidate, not a live deployment. This release preserves V2.3's internship, virtual team, onboarding, five miniature software projects and optional AI coaching. It adds a WSGI production gateway, PostgreSQL support, invite-only registration, a manual account-linked progress backup, persistent request counters, HTTPS cookies and deployment configuration. It is an invitation-only training pilot, not a security-audited public service.

## 1. GitHub

Use the existing GitHub repository `Silomba/Intern-V`. Its visibility was public when checked; change it to private before uploading if you want the training source and reference solutions to stay private. Extract the ZIP and open the `codewitheli-workplace` folder. If upgrading an existing Git repository, copy these files onto a new branch instead of reinitializing or overwriting the repository. Back up existing work.

```powershell
git init
git branch -M main
git add .
git status
git diff --cached
git commit -m "Prepare V3.0 invite-only cloud beta"
git remote add origin https://github.com/Silomba/Intern-V.git
git push -u origin main
```

Never commit the API key, database URL, admin password, invitations or local student data. The `.gitignore` excludes usual secret and database files but does not replace inspection. The repository exists but this package has not been pushed.

## 2. Neon PostgreSQL

Create a PostgreSQL project on Neon using its free plan if available. Copy the connection string from its Connect dialog, retaining TLS settings (`sslmode=require` or stronger). Prefer the pooled URL for the small web service. Use a dedicated database/project for this beta. The app creates its tables automatically on first startup. Existing SQLite accounts and local browser data do not automatically migrate; this is a new account database. Keep backups of earlier evidence.

## 3. Render

Connect the private GitHub repository in Render. Use New > Blueprint, choose the repository and use its root `render.yaml`. The template requests a Free Python web service; verify the plan and any costs before confirming. Enter the following as secret environment values, never as source files:

| Variable | Value |
|---|---|
| DATABASE_URL | Neon connection string |
| CWE_INVITE_CODE | Unique random invitation code, 16–128 characters |
| CWE_ADMIN_USERNAME | Unique administrator username (3–32 lowercase letters, numbers, underscores, dots, dashes) |
| CWE_ADMIN_PASSWORD | Unique random password, 16–128 characters |
| OPENAI_API_KEY | Optional. Add later in Render Environment, only if live AI is wanted |
| CWE_AI_MODEL | gpt-5-mini (template default; use a model available to your API project) |
| CWE_PUBLIC_ORIGIN | Optional override: exact HTTPS URL of deployment without a path. Defaults to Render's RENDER_EXTERNAL_URL. |

Generate secrets locally using a password manager. Do not paste them into ChatGPT or commit them to Git. After the administrator account is created and its login verified, remove both admin bootstrap variables from Render (not just one). The bootstrap only creates an admin if none exists. Changing those variables does not reset a password. There is no password recovery UI.

The configuration uses `pip install -r requirements.txt`, `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 75 --preload 'cloud:production_app()'` and `/health`. Keep one worker/instance for this small pilot. No persistent disk is required because accounts, sessions, evidence, reviews, snapshots and counters are stored in PostgreSQL. The free service may sleep and cold-start. Do not enable paid plans without approval.

After Render reports a successful deployment, open the actual HTTPS service URL shown by Render, not an invented URL. `/portal` is the sign-in and registration page. Sign in as admin, then make a student account using the invitation code. Share the invitation privately with your initial pilot cohort. Rotate the invitation if it leaks.

## 4. Test hosted deployment before inviting students

- GET `/health` returns `ok`; `/portal` renders on the actual HTTPS domain.
- Register with invitation, sign in, open `/workplace`; incorrect invites and credentials fail.
- Check the session cookie has Secure, HttpOnly and SameSite=Strict. Verify cross-origin POST and unauthenticated requests fail.
- Run a failing exercise, repair it, rerun tests and submit a review. Check CSP does not block required worker or UI behavior. Source code is run only in the learner's browser worker; not on the server. Browser practice results can be manipulated; do not treat them as certified assessments. Do not run third-party untrusted code. A browser worker is not a hardened general-purpose sandbox.
- Settings & data > Cloud progress backup: back up progress; sign in with the same account on another browser and restore. Restore replaces the local snapshot only after confirmation. Save overwrites the latest server snapshot; no automatic sync, merge or version history. A separate account must not be able to see the snapshot.
- Submit evidence to the account portal; create a mentor and verify authorized review. All mentors can review all evidence in this beta; share only synthetic material. Confirm data persists across a redeploy.
- Optionally add an API key in Render, then check AI status and send one small consented test request. Limit spending in the API account; request quotas are not a guaranteed monetary cap. AI is disabled in the UI's independent assessment mode, an honor-system setting rather than proctoring.

## 5. Continuous development

Use GitHub Codespaces or your Windows editor. Work on a branch, run `node tests/check.js`, `node tests/check-projects.cjs`, `python tests/check-portal.py`, `python tests/check-ai.py`, and `python tests/check-cloud.py` (unset DATABASE_URL and real API keys before local tests; use a disposable database only). Open a pull request and merge tested changes into main; Render can auto-deploy main. Configure branch protection and review as appropriate. For local Python use `python portal.py --port 8080` and visit `http://127.0.0.1:8080/portal`; the original XAMPP mode also works. Never expose the local development server to the internet.

## 6. Limits and verification

The 32 original reference cases and 30 repository cases passed, as did original local HTTP authorization and mocked AI tests. The new WSGI tests passed with temporary SQLite: host/origin pinning, invitations, secure cookies, CSRF, private backups, persistence across app recreation, quota and CSP headers. PostgreSQL, Gunicorn installation/runtime, actual Render HTTPS and real AI requests still require deployment verification. No live service or database has been created by this release; the existing GitHub repository has not been populated. Do not treat this candidate as production-ready. Prior browser progress is tied to its original origin; export it before migration. This release does not implement automated migration, password recovery, full multiplayer, automated cloud sync, or a hardened remote code runner. Quotas are deliberately restrictive for the initial pilot; review data retention, accessibility, backups, privacy and abuse monitoring before broader public release.

Official references: https://render.com/docs/web-services ; https://render.com/docs/free ; https://render.com/docs/blueprint-spec ; https://neon.com/docs/connect/connect-from-any-app

## Password recovery and transactional mail (V3.5)

Configure `RESEND_API_KEY` and `CWE_EMAIL_FROM` as private Render environment variables. Verify your sending domain in Resend and use an authorized From address; configuration alone does not confirm delivery. Do not expose keys in GitHub or browser code. The login page includes Forgot password. Only verified account-profile emails are eligible. Reset codes are single-use, stored hashed, expire in 15 minutes, and are entered on `/reset-password` rather than included in URLs. Password reset revokes existing sessions and sends a security notification on a best-effort basis. Legacy accounts can add a verified recovery email at `/account-security` while signed in using their existing password. Existing recovery addresses cannot be replaced there. Admins may test email delivery to their own verified email. All mail requests are rate limited. Test locally using `python tests/check-recovery.py` (mocked delivery, temporary SQLite); real email delivery requires a live sender test. If a legacy administrator is locked out without a verified address, this feature cannot recover that account.

## AI provider configuration

`CWE_AI_PROVIDER=groq` selects Groq using `GROQ_API_KEY`; `CWE_AI_MODEL=openai/gpt-oss-120b` selects the recommended Groq model. `CWE_AI_PROVIDER=openai` selects the existing OpenAI Responses adapter, using `OPENAI_API_KEY` and an appropriate OpenAI model (default `gpt-5-mini`). No automatic cross-provider fallback: students explicitly consent to the selected provider. The administrator dashboard displays the provider and model and offers a rate-limited synthetic connection test. The browser never receives provider keys. Provider limits remain applicable even in AI Developer Mode. `python tests/check-groq.py` checks the mocked adapter without live credentials or billable calls.

Groq troubleshooting: the Render blueprint defaults to Groq with `openai/gpt-oss-120b`. The AI Tools status and administrator diagnostics now show specific missing-key or incompatible-model errors. Startup logs show provider, recognized model, key presence and configuration readiness, never the key. Request start/response logs contain only provider, mode and completion status. A configured connection is not proof of provider acceptance.

Groq HTTP 403: check organization/project model permissions and model terms in the Groq Console. Intern-V identifies its server-side client with an application-specific User-Agent and distinguishes known gateway error 1010 from model access errors without logging raw provider responses. It does not bypass provider policies or access controls.

## My profile

The authenticated cloud `/profile` page replaces browser-only name editing. `/account-security` remains an alias. Name changes update the user record; the signed-in workspace uses that account name. Email changes for verified password accounts require current-password authentication and a new-email verification code; the old email remains active until confirmation. Google-linked addresses remain unchanged. Successful email or password changes revoke all sessions and pending password-reset codes. Security notifications use the configured email service on a best-effort basis. Legacy accounts can still enroll a verified recovery address. Test with `python tests/check-profile.py` (temporary database, mocked email).

## Interview evaluation
Practice sessions display feedback after submission; mock sessions reveal feedback at completion only. Live evaluations use a separate explicitly consented structured AI request, with server-side score/format validation. Ten additional per-user evaluation requests per day are allowed; general, global and minute caps still apply. Local questions use 30 curated model answers and approximate concept rubrics, not semantic grading. Skipped and ungraded answers are excluded from the mean and counted separately. Existing session answers without evaluation remain ungraded. Evaluation failures allow retry or ungraded continuation. Feedback is formative only and is not a hiring assessment.

## AI Economy resource management
Exact validated mentor, review and evaluation responses are cached per authenticated account for up to one hour (40 entries per account; expired entries are ignored and removed on cache writes). No raw prompts are stored in the cache; response text can contain submitted information, so never submit secrets. Consent and assessment restrictions apply before cache retrieval; cache hits do not consume request allowances. Identical in-flight cacheable requests are rejected to avoid duplicate calls within the single-worker deployment. The administrator sees daily UTC provider attempts, cache hits, provider errors and reported tokens; these are application counters, not billing data. Provider 429 responses trigger a bounded cooldown without automatic retries. Optional `CWE_AI_ECONOMY_MODEL=openai/gpt-oss-20b` routes selected simple tasks to the smaller Groq model; default stays at the configured primary model pending quality validation. No private response is shared across accounts.

### Expanded offline question bank
500 local question formulations: the original 30 plus 94 authored concepts with five equivalent phrasings each, sharing a model answer and approximate rubric. Sessions after the original three rounds choose one concept from each of ten disciplines. These are 500 question formulations, not 500 distinct competencies. Old session IDs are unchanged.

### Password policy
Student registration, recovery and password changes accept 6–128 characters and require at least one uppercase letter, digit or printable non-whitespace symbol. Longer unique passwords are recommended. Mentor and administrator accounts retain a minimum of 12 characters with the same character requirement; cloud administrator bootstrap still requires 16 characters. Existing passwords remain valid for login until changed. Recovery and profile protections remain unchanged.

### Administrator email services
Open `/admin/email` from the administrator dashboard. The page shows Resend configuration, sender, verification status and the latest test outcome for the signed-in admin. API keys remain in Render environment variables and are never displayed. Test messages go only to the admin's verified recovery address; provider acceptance is not proof of inbox delivery. An additive `email_admin_tests` table is initialized automatically on startup; it stores only the administrator ID, timestamp and provider acceptance result.

### Student email verification switch
`CWE_STUDENT_EMAIL_VERIFICATION` defaults to `false`. Students may register and sign in without receiving a code; unverified email addresses stay unverified in the database. Student email enrollment, changes by verification code and email password recovery are disabled, including direct POST endpoints and previously issued reset codes. Staff recovery remains available for verified staff accounts. Google authentication keeps its existing identity checks. To restore student verification, set the variable to `true` and redeploy; existing unverified students will again need verification if mail is configured. Do not use unverified addresses for ownership or account recovery.

### Operations and workspace upgrade
Additive operations tables record unique password sign-ins (UTC day, 90-day write-time cleanup), selected administrator actions, and a student service announcement. Google sign-ins are not included in the new activity measure. Profile users can revoke other sessions after current-password confirmation. The project editor gains indentation, wrapping, cursor position and a simulated terminal; it never executes shell commands. AI receives aggregate practice progress with the existing consent workflow. Dark mode is device-local and needs browser/accessibility validation. No remote language runner, MFA, automatic database backups or production security audit is claimed. Run `python tests/check-operations.py` and existing suites before merging.

### My Library launch feature
Authenticated students open `/my-library`. Documents are stored as extracted text in account-scoped browser localStorage (15 documents, 120,000 characters each; 6 MiB imports). TXT/MD and pasted notes remain local. PDF/DOCX extraction uses a single bounded transient subprocess, requires a valid student session and CSRF, and does not store raw files or send them to AI. Scanned PDFs and original page formatting are not supported. AI requests use explicit provider consent and the selected 3,500-character section only, shared AI caps; no persistent server cache for new library responses. Quiz evidence is checked for an exact excerpt match, not independently certified for factual correctness. Timer history uses browser visibility and timestamp gaps; it does not monitor other applications, attention, or exact background behavior. History is device-local; clear browser storage to remove it. Test with `node tests/check-study-clock.cjs`.

The last 200 interruption events are retained per session; total interrupted duration and count are maintained separately. Reader section position is also saved locally. Run `python tests/check-study-library.py` after installing pypdf to check route and imports.


### Organized source and 6 MiB study imports
Root launch commands remain unchanged. Service modules are in `backend/`, browser assets in `web/`, and guides in `docs/`. My Library allows 6 MiB decoded files, with route-specific request allowance for base64 overhead. Other routes retain prior limits. New library AI responses are not cached server-side. Local export/erase controls and a public `/privacy` notice are available. Review `docs/PRIVACY.md` before public launch.

### Account lifecycle and examination practice
Non-admin users can export profile/submission/backup data, deactivate while retaining progress, reset student progress or permanently delete their account and active database records. Admins can deactivate or delete non-admin accounts after password confirmation. All operations use CSRF/origin checks, explicit confirmation and session revocation. Google-only self-service requires a recent sign-in; administrator accounts are protected. Browser cleanup is limited to the current user's browser and cannot erase other devices or provider backups. SQLite keeps a non-identifying ID high-water mark to prevent account ID reuse. My Library includes quick quizzes and written Bloom examinations with optional level selection, model answers, marks and self-assessment. First-login guide opens automatically for signed-in students on browsers where it has not been completed/skipped.

### Simplified library navigation
My Library now opens on Documents (or Study for a saved active session). Four tabs separate Documents, Study, Practice and History. Reader and Practice count toward the timer; Documents and History count as interruptions during an active session, while manual breaks remain separate. Privacy and export/erase controls are grouped under Documents. All storage keys, limits and AI consent remain unchanged.

### Balanced written exams
No student-facing level selector or taxonomy labels. The server requests and validates six distinct questions covering all internal cognitive levels; only questions, marks, answers, rubric and evidence are returned. Insufficient material produces a friendly retry message rather than an incomplete paper. Quick quizzes remain separate.

### Compact workspace UX
Home shows a single next assignment, two progress metrics, six direct-access tiles and optional tools/settings accordions. Page introductions, optional scenarios, mentor hints, learning instructions, project previews and workflow guidance use expandable native details. Required briefs, acceptance criteria, consent, safety warnings and active controls remain visible. No data, scoring or AI behavior changes.

### Readable study documents and full-document assessments
The default reader displays all saved text with adjustable 16–26px font, optional section view, and conservative PDF word-per-line reflow. No original PDF is stored or reconstructed. Assessments send the entire saved text (up to 120,000 characters) with explicit consent, not only the current section; explanations still use sections. Newly detected truncated imports or unreadable PDF pages disable full-document assessments. Older saved imports may not have completeness metadata; reimport if uncertain. Provider rate, context and token limits may reject long documents; the app does not silently sample. Evidence validation accepts whitespace-only differences, never fabricated quotations. No new server-side document or AI response persistence.

### Simplified exam provider contract
The full readable document is numbered into contiguous source passages. The model returns six question texts, suggested answers, marking criteria and passage IDs. The server verifies all six opening verbs, assigns marks and distributes them across criteria, and attaches actual source text. Source references are checked for existence, not independent semantic correctness. Only fixed diagnostic categories are logged; no note content. Invalid responses still fail safely. Quick quizzes are unchanged.
