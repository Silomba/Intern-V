# Privacy and public-launch checklist

## Data map

| Data | Purpose / handling |
|---|---|
| Name, username, email when supplied, role, password hash | Account authentication and profile |
| Google subject (optional) | Sign-in identity |
| Session tokens | Authenticated sessions; never export or log |
| Password sign-in day, selected admin actions | Security and operations; write-time cleanup after 90 days |
| Training evidence / reviews | Submitted deliberately; accessible to authorized staff reviewers |
| Optional cloud backup | Private account snapshot; remains until deletion process |
| Library text and study history | Account-keyed browser storage; shared device risk; export and erase controls |
| PDF/DOCX raw files | Transient authenticated extraction; no deliberate application persistence |
| Study excerpt or full readable document for assessments | Sent to configured AI only after consent; new library AI output not persisted in server cache |
| Other AI outputs | Per-account cache, one-hour reuse window; physical deletion on cache writes/startup |
| Provider logs/backups | Subject to separate hosting/provider retention settings and policies |

## Safeguards and outstanding risks

- Retain HTTPS, secure session cookies, CSRF/origin checks, authorization, rate limits, bounded extraction, no-store responses and explicit AI consent.
- Do not upload sensitive or third-party personal records, copyrighted materials without permission, or confidential content. The application cannot automatically detect all such information.
- Browser local storage is not encrypted against someone with access to the same browser profile; sign-out does not erase it. No device-wide surveillance is performed.
- Do not assume provider retention is zero. Verify Groq/OpenAI settings, Render/Neon regions, backups, Resend, Google terms, processor contracts and deletion procedures.
- Before public launch: identify the legal operator and public privacy contact; validate the implemented account deletion and server-data export against production, retention schedule and backup deletion workflow, incident response, staff access review and backup recovery. Review child-user eligibility and age/guardian requirements. Complete independent security and privacy assessment.
- Zambia's Data Protection Act No. 3 of 2021 regulates personal-data handling, controller registration and cross-border transfers. Consult the Data Protection Commission (https://www.dataprotection.gov.zm/) and registration portal (https://registration.dataprotection.gov.zm/) for applicable registration and authorization. This document is not a legal determination or certification.
