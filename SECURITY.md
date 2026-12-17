# Security policy

> [!WARNING]
> This repository is a **sample** and is not production-ready. Review authentication, authorization,
> data handling and network exposure before adapting it.

## Supported versions

Only the latest commit on the `main` branch receives security fixes.

## Reporting a vulnerability

**Do not report security vulnerabilities through public issues, discussions or pull requests.**

Report them privately with GitHub
[private vulnerability reporting](https://docs.github.com/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability):
open the repository's **Security** tab and select **Report a vulnerability**.

Include as much as you can:

- the type of issue (for example credential exposure, injection through model output or card data,
  authorization bypass);
- the affected files, commit or version;
- steps to reproduce, and a proof of concept if possible;
- the impact and how an attacker could exploit it.

Remove real tokens, tenant or subscription IDs and resource names from the report.

Maintainers will acknowledge the report, investigate, and coordinate a fix and disclosure with you.
Please give them reasonable time before any public disclosure.

If the vulnerability is in a Microsoft product or service rather than in this sample's code, report it
to the [Microsoft Security Response Center](https://msrc.microsoft.com/create-report).

## Security practices in this repository

- **Security by Default:** no secrets in the repository, `DefaultAzureCredential` and managed identity
  only, payload logging off unless `LOG_PAYLOAD=true`, no Azure Bot Service and no public ingress.
- **Security by Design:** model output is validated and never used as card JSON; card action data is
  validated; conversation state is bounded; external calls have timeouts.
- **Supply chain:** pinned dependencies, Dependabot updates, CodeQL analysis of Python and GitHub
  Actions, and workflow actions pinned to commit SHAs with read-only default permissions.
