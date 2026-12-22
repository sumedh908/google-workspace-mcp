# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 1.x     | Yes       |
| < 1.0   | No        |

## Reporting a vulnerability

Please do not open a public issue. Use
[GitHub private vulnerability reporting](https://github.com/sumedh908/google-workspace-mcp/security/advisories/new)
and include the version, steps to reproduce and the impact. Leave out real tokens, email content and
other personal data.

This project is maintained on a best-effort basis, with no guaranteed response time.

## What to keep in mind when running it

- The server acts with the Google account that `gws` is signed in to. It can send email and modify or
  delete calendar events and Drive files.
- The HTTP transports have no authentication. Keep them bound to `127.0.0.1`.
- Tools can read and write local files (`drive_upload_file`, `drive_update_file`, `drive_read_file`), and
  email or documents the assistant reads may contain instructions aimed at it. Review tool calls before
  approving them.
