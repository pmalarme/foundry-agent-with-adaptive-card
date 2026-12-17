# Cap'n Jokebeard: a pirate joke agent for Microsoft Teams and Microsoft 365 Copilot Chat (Foundry hosted agent, Python)

> [!WARNING]
> **Sample only.** This project demonstrates Adaptive Cards with a Foundry hosted agent. It is not
> production-ready or supported for production use. Review authorization, data handling, and
> operational limits before adapting it.

A Microsoft Agent Framework (MAF) agent hosted on Foundry. A pirate tells jokes in Teams and Copilot as
**Adaptive Cards** (schema 1.5), and the user rates each joke from 1 to 5 stars. The container speaks
only the **Activity** protocol. Foundry builds the agent from source (code deploy), so no Docker image
is needed.

## Solution overview

![Activity flow: Teams and Copilot Chat, the hosted agent, model, conversation state, and telemetry](docs/diagrams/pirate-joke-agent/activity-flow.png)

Users chat with the agent in Microsoft Teams or Microsoft 365 Copilot Chat. Messages reach the
Foundry hosted agent over the Activity protocol. The agent asks a Foundry model for a joke, keeps a
bounded conversation history in `ConversationState`, and replies with an Adaptive Card. Ratings are
recorded as OpenTelemetry spans in Application Insights.

What a user sees:

- Send a topic, for example "sharks", and get a card with the setup, a hidden punchline behind
  **Reveal punchline**, **1⭐ to 5⭐** rating buttons, an optional comment and
  **🦜 Another joke, Cap'n!**
- Rate the joke. The card updates to show the score, and the first rating for each card is recorded.
- The same card works in Microsoft Teams, Microsoft 365 Copilot Chat and Microsoft 365 Agents
  Playground.

## Documentation

| Topic | Where |
|---|---|
| Modules, request flows, behavior, telemetry | [Software architecture](docs/architecture.md) |
| Configuration, deployment without Azure Bot Service, publishing, known limits | [Deploy and publish](docs/deploy-and-publish.md) |
| Setup, local run, quality checks, PyDoc | [DEVELOPING.md](DEVELOPING.md) |
| Verified SDK APIs and open questions | [NOTES.md](NOTES.md) |
| Principles and Copilot custom agents (`developer`, `reviewer`, `devops`) | [AGENTS.md](AGENTS.md) |
| Contributing, conduct, support, security | [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SUPPORT.md](SUPPORT.md), [SECURITY.md](SECURITY.md) |

## License and trademarks

The sample code is licensed under the [MIT License](LICENSE). The
[Code of Conduct](CODE_OF_CONDUCT.md) is licensed separately under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Microsoft, Azure, Microsoft Foundry, Microsoft Teams, Microsoft 365, and Microsoft Copilot are
trademarks of the Microsoft group of companies. Other names and marks are the property of their
respective owners. Microsoft icons are used for identification under the
[Azure architecture icon terms](https://learn.microsoft.com/en-us/azure/architecture/icons/#icon-terms)
and [Microsoft 365 architecture icon terms](https://learn.microsoft.com/en-us/previous-versions/microsoft-365/solutions/architecture-icons-templates#terms-and-download).
The MIT License does not grant rights to these marks or icons or imply Microsoft endorsement.
