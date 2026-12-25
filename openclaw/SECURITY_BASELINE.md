# KYM CORE OpenClaw security baseline (pre-deployment proposal)

**Status:** documentation only. This file does not install OpenClaw, change a host, connect a channel, or authorize deployment.

This baseline translates the current upstream OpenClaw security guidance into review gates for KYM CORE. Confirm every key against the exact OpenClaw release selected for installation; configuration schemas and defaults can change.

## 1. Gateway trust boundary

- Keep the Gateway bound to loopback for the initial owner-only deployment.
- Treat one Gateway as one trust domain. Do not place mutually untrusted people or organizations behind the same Gateway; use separate Gateways and preferably separate OS users or hosts.
- Do not expose the control UI or Gateway port to the public internet.
- Prefer an SSH tunnel or an authenticated private network for owner access.
- Do not treat a reverse-proxy password prompt as a substitute for OpenClaw authentication and authorization.

## 2. Agent tool isolation

Sandboxing is disabled by default in OpenClaw. It must be deliberately enabled and verified; an agent manifest in this repository does not itself enable runtime sandboxing.

Illustrative starting point only (validate against the installed release):

```json5
{
  agents: {
    defaults: {
      sandbox: {
        mode: "all",
        scope: "session",
        workspaceAccess: "ro"
      }
    }
  },
  gateway: {
    bind: "loopback"
  }
}
```

- Use a read-only workspace for research and review agents.
- Grant writable workspace access only to an agent with a documented need.
- Do not mount production repositories, personal files, credentials, or shared business records into general-purpose agents.
- Treat sandboxing as defense in depth, not a perfect security boundary.
- Keep the Gateway process under a dedicated non-root OS identity.

## 3. Telegram activation gate

Telegram remains disabled until separately approved.

Before activation:
1. Use private pairing and a strict sender allowlist; do not enable open DMs.
2. Keep group access disabled unless a specific trusted group is approved.
3. Restrict cross-channel and cross-agent messaging.
4. Store the bot token in an approved secret manager or protected host environment, never in Git, workflow logs, or chat.
5. Test pairing, denied unknown senders, and message authorization with one owner-controlled account.
6. Confirm that no agent can send outbound messages without the relevant owner approval.

A configuration template or passing policy test is not proof that a live Telegram integration is secure.

## 4. Audit semantics and release gate

Use the installed release's own CLI help and documentation before running security checks.

- `openclaw security audit`: local configuration/state audit; documented as read-only.
- `openclaw security audit --deep`: also performs live Gateway checks. Run only on an explicitly approved host and treat output as sensitive.
- `openclaw security audit --fix`: changes configuration and file permissions. **Do not include this in unattended preflight or CI.** It requires a separately reviewed change and owner approval.

Before any deployment approval, record:
- Exact OpenClaw version and pinned installation source.
- Gateway bind/authentication mode and approved trust boundary.
- Sandbox mode, backend, workspace access, and per-agent tool policy.
- OS user, runtime directory owner/mode, backup and recovery path.
- Audit findings and disposition, without copying tokens or sensitive config into GitHub.
- Rollback procedure and explicit owner authorization.

## 5. KYM-specific stop conditions

Stop before installation or activation if host ownership/access is unverified, a new charge is required, production impact is possible, secrets cannot be protected, or a proposed permission exceeds the documented agent role.

KYM TIME, Cloudflare, existing deployments, the main branch, and all production services remain out of scope.

## Upstream references

- Security model: https://docs.openclaw.ai/gateway/security
- Sandboxing: https://docs.openclaw.ai/gateway/sandboxing
- Running the security audit: https://docs.openclaw.ai/gateway/security/running-the-audit
- Security CLI: https://docs.openclaw.ai/cli/security
