# Contributing

Thanks for helping out. Everyone taking part is expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Setup

```bash
uv sync
uv run pytest
```

Tests mock `gws`, so no Google account is needed to run them. See the
[Onboarding Guide](docs/ONBOARDING.md) to run the server.

## Making a change

1. For anything larger than a small fix, open an issue first.
2. Branch from `main`.
3. Follow the conventions in [AGENTS.md](AGENTS.md), including the tool description standard when adding
   or changing a tool. The verified `gws` commands are in [docs/gws-commands.md](docs/gws-commands.md).
4. Add tests: happy path, edge case and `GwsError` path for a new tool, a regression test for a bug fix.
5. Update the README and `CHANGELOG.md` when behaviour changes.
6. Open a pull request.

Security problems go through [SECURITY.md](SECURITY.md), not public issues.

## License

By contributing, you agree that your contribution is released into the public domain under the
[Unlicense](LICENSE), and that you have the right to release it.
