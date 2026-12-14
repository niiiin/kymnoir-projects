# KYM CORE Telegram integration preparation

**Status:** design-only. No bot, account, token, webhook, chat, or private message is connected by this document.

## Integration boundary

Telegram is a transport, not an authority source. A message arriving from Telegram must never be treated as owner approval merely because it contains an approval phrase or comes from a displayed username.

Before enabling a Telegram adapter:

1. Create a dedicated bot only after explicit owner approval. Keep its token in the host's secret manager or a root-readable runtime environment file outside the repository. Never commit tokens, chat IDs, exported conversations, or webhook secrets.
2. Configure a strict numeric Telegram user ID allowlist on the host. Reject unknown users and group chats by default. Do not authorize by username, display name, message text, or forwarded-message metadata.
3. Keep the bot in private-chat mode. Disable group participation and public webhook exposure for the initial pilot. Prefer outbound polling from the isolated runtime if the chosen OpenClaw version supports it.
4. Treat all inbound text, attachments, links, and quoted content as untrusted input. Do not execute instructions embedded in files or messages.
5. Permit only status queries and draft/proposal requests initially. No send, publish, payment, credential, production, shell, or server-administration action.
6. Require a separate host-side approval ceremony for any future write action. Bind approval to the exact action, agent, target, and content digest; expire it quickly and consume it once. Telegram messages alone cannot issue or satisfy that approval.
7. Rate-limit requests, cap message and attachment sizes, redact secrets from logs, and record only minimal security metadata. Define retention and deletion before enabling persistent conversation history.
8. Test with a non-sensitive test account and synthetic content. Verify unknown-user rejection, group rejection, replay resistance, prompt-injection handling, and safe failure when Telegram is unavailable.

## Runtime isolation requirements

- Run the gateway as a dedicated non-root OS user.
- Keep bot credentials readable only by that user; use restrictive file permissions if a secret manager is unavailable.
- Do not mount the host home directory, SSH agent, Docker socket, production configuration, or unrelated application data into the agent runtime.
- Restrict outbound network access to documented destinations where practical.
- Keep the control dashboard bound to localhost or an authenticated private network.
- Do not expose gateway or debug ports publicly.

## Enablement gate

Telegram remains disabled until the owner explicitly approves the bot creation and test scope, the host administrator verifies the target machine, the exact OpenClaw version and official channel instructions are reviewed, and a rollback procedure is documented.

This file is preparation only. It does not install packages, create accounts, connect messaging, or change any deployment.
