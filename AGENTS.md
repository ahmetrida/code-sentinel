# Code Sentinel

## Development

- Read docs/design.md before changing scanner behaviour or report formats.
- Use Python 3.11+ and a src-layout package. Keep the CLI usable on Windows, macOS and Linux.
- Keep the core scanner offline and read-only. Never import or execute scanned project code.
- Use established analysers through explicit adapters. Document their versions, rule identifiers and limitations.
- Treat file paths, source snippets and analyser output as untrusted. Escape HTML and avoid leaking secrets into reports.
- Keep dependencies small. Never add network services or paid APIs without a deliberate scope change.
- Add tests for changed behaviour. Run targeted tests, then the full suite before opening a pull request.
- Prefer small, focused pull requests. Update public documentation to reflect tested behaviour.
- Do not commit local reports, credentials, private source code or generated caches.
