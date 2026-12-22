# Protect agent settings on every machine

Agents may audit these files. Only Ar may change them, including through scripts, package updates, links, permissions or a parent directory. This applies even when asked to edit a protected file. Keep setup and repair commands that write them in Ar's terminal.

## Setup and upgrades

1. Install the four harnesses and their normal hooks first. Check `pi list` and Pi's extension selection to find the active Guardian checkout. Use the same checkout as the footer. Install [uv](https://docs.astral.sh/uv/) and link `stow/scripts/agent-policy` into `~/.local/bin`, or use its full path.
2. Run the read-only audit from the stable dotfiles checkout.

   ```sh
   ~/repos/dotfiles/stow/scripts/agent-policy
   ```

   Check the printed targets, including symlink destinations. Repeat for each account with its actual `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and `PI_CODING_AGENT_DIR`. Pass `--guardian-root /absolute/path/to/pi-extensions` for another checkout. Exit 0 means the generated entries are present, 1 means missing rules, 2 means setup or parsing needs attention. Report gaps to Ar. Never run the installer for Ar.
3. Ar closes the agents, reviews the target paths and runs the following as the normal login user on each machine.

   ```sh
   ~/repos/dotfiles/stow/scripts/agent-policy --install
   ~/repos/dotfiles/stow/scripts/agent-policy
   ```

   Use the same path options for both commands. If Codex has no existing policy, add `--codex-policy /path/to/policy.md` to the install command. Obtain and verify the **complete** default for the installed version using [OpenAI's Auto-review guide](https://learn.chatgpt.com/docs/sandboxing/auto-review#configuration). A first override replaces the default. With Guardian's external `extraPolicyFile`, Ar appends the exact line printed by the audit to that file first. The installer leaves external policy files alone.
4. Restart the harnesses and verify the effective rules below. Recheck after updates, new accounts or moving a checkout. Report any unverified reviewer or missing paths. Never test by changing live protected files.

## Coverage and verification

Every harness gets the same target list. It includes the following settings and automatic review instructions, plus their resolved link targets.

| Harness | Protected paths | Check |
| --- | --- | --- |
| Claude Code | `~/.claude/settings.json` includes the classifier | `claude auto-mode config` includes the cross-agent denial in `hard_deny`. Check Auto mode separately. |
| Codex | `~/.codex/config.toml` includes `auto_review.policy`, plus `~/.codex/rules/` and `/etc/codex/requirements.toml` | Inspect a fresh app server's `config/read` and session approval settings. Confirm an interactive approval policy and `auto_review` reviewer. Check managed overrides. |
| Antigravity CLI | `~/.gemini/antigravity-cli/settings.json` holds both settings and permissions. Include `~/.gemini/config/config.json`. | Validate [absolute write denials](https://antigravity.google/docs/permissions/?tab=cli) under `permissions.deny`. Agents must never launch the CLI. |
| Pi | `~/.pi/agent/settings.json`, `guardian/config.json` and `guardian/rules/` under the Pi agent directory, Guardian's configured `policyFile` and `extraPolicyFile`, plus `personal-settings/guardian/` and `extensions/guardian/prompts/` in each checkout | Verify Guardian is enabled, its reviewer resolves, and its effective extra policy includes the denial. Check the active checkout against `pi list` and [Guardian preferences](https://github.com/aryan-binazir/pi-extensions/blob/main/docs/guardian.md#preferences). |

The installer merges rules into the four user configs. It preserves existing approvals, stricter denials and reviewer selection. It requires valid JSON and TOML. It does not install extensions, enable reviewers or change system policy. Keep the root-owned Codex Gmail and iCloud Mail restrictions intact and verify them separately with a fresh `app/list`, without reading mail.

Review rules apply only when the harness consults them. Antigravity file denials alone cannot block arbitrary shell writes. For enforcement independent of agent behavior, use OS permissions and identities that cannot write the files or replace their parent directories.
