# Security Policy

## Scope

ORBIT-EDGE X is a research and educational edge-computing prototype. It is not intended to provide production-grade security guarantees.

## Reporting a vulnerability

Please do not publish credentials, private data, or exploit details in a public issue. Contact the repository maintainers privately through the contact method listed on the repository profile, and include:

- A concise description of the issue.
- Affected component and version/commit.
- Reproduction steps using an authorized test environment.
- Potential impact and any suggested mitigation.

## Development security rules

- Never commit API keys, passwords, tokens, private keys, or real `.env` files.
- Authenticate Head and Worker nodes before accepting control commands.
- Use encrypted transport where supported outside isolated local experiments.
- Treat telemetry and tracking metadata as potentially sensitive.
- Use only datasets and devices that the team is authorized to access.
