# Changelog

## [1.0.0] - 2026-12-22

First stable release. Tool names, parameters and output shapes are now considered stable.

### Fixed

- `--transport http`, `sse` and `streamable-http` exited immediately without starting a server (broken in 0.1.0).
- `drive_list_files`: a `query` containing `or` could bypass the folder and trashed filters.
- `gmail_send`, `gmail_draft`, `gmail_reply`: HTML bodies containing newlines could be truncated on Windows.

### Changed

- Requires FastMCP 3.x.

### Added

- Security policy, contributing guide, code of conduct and issue and pull request templates.

## [0.1.0] - 2026-12-09

First (experimental) release.

- 16 MCP tools wrapping the `gws` CLI: Gmail (6), Calendar (5), Drive (5).
- stdio, SSE and streamable HTTP transports.
- Structured error dicts with a re-auth hint on `gws` auth failures.
- `GWS_PATH` and `GWS_WORKDIR` environment overrides.
- Released under the Unlicense (public domain).
