# Architecture and maintenance

Root entrypoints preserve the Render start command and local CLI. Backend services live in backend/. The web directory contains the static client code; the server serves only explicitly allowed filenames, not arbitrary repository paths. Public asset URLs, browser origin and progress keys remain unchanged.

Projects contain synthetic standalone exercises. Tests use fixtures and temporary SQLite databases. Verify PostgreSQL production separately.

The historical archive-import workflow is retired to prevent reintroducing obsolete root files. Git history preserves earlier releases. Do not commit live data, exports, credentials or student documents. Review changes on branches and inspect CI results before release.

The library allows 6 MiB decoded files and 8 MiB + 1 KiB JSON body only on its extraction route. Single request/parser slots, CPU/memory/time, archive XML, page and text bounds remain. See [privacy checklist](PRIVACY.md).
