# Intern-V — CodeWithEli

A fictional software engineering internship and personal study platform. Not employment or an accredited qualification.

## Repository structure

```
Intern-V/
├── portal.py             # Local entrypoint and application routing
├── cloud.py              # Production WSGI entrypoint
├── backend/              # AI, identity, email, operations and study extraction
├── web/                  # Browser UI, JavaScript and CSS
├── projects/             # Standalone synthetic engineering exercises
├── tests/                # Python, Node and browser regression suites
├── docs/                 # Deployment, architecture and release notes
├── .github/workflows/    # Continuous integration
├── render.yaml           # Render deployment blueprint
├── gunicorn.conf.py      # Production logging configuration
└── requirements.txt
```

## Run locally

From the repository root:

```sh
python -m pip install -r requirements.txt
python portal.py --port 8080
```

Open http://127.0.0.1:8080/portal. For offline static practice only, use `python -m http.server 8080 --bind 127.0.0.1 --directory web`. Never expose the local development server publicly.

## Deployment and testing

The production command remains `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 75 --preload 'cloud:production_app()'`. Use HTTPS and PostgreSQL. Keep credentials in Render environment variables, not source files.

- [Deployment guide](docs/DEPLOY.md)
- [Architecture and maintenance](docs/ARCHITECTURE.md)
- [Privacy and launch checklist](docs/PRIVACY.md)
- [Historical feature notes](docs/LEGACY_README.md)
- [ELI Mentor](docs/ELI_MENTOR.md)
- [Google Sign-In](docs/GOOGLE_SIGNIN.md)
- [UX release](docs/UX_RELEASE.md)

Run tests from the repository root. See [.github/workflows/account-tests.yml](.github/workflows/account-tests.yml) for the full suite. Use synthetic data and disposable databases only.

My Library accepts files up to 6 MiB (6,291,456 bytes). Text extraction is still subject to page, text, memory and time limits. Student email verification remains disabled by default.

My Library includes quick multiple-choice quizzes and written Bloom-taxonomy examinations. Students receive a first-login orientation and can export, reset, deactivate or delete their account data from My profile. Administrator accounts are protected; admins can manage non-admin accounts.
