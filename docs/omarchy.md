# Omarchy workspaces and shortcuts

Use these preferences when restoring Hyprland or checking what changed after an Omarchy update. The live files are local to each machine. Backups live in `~/repos/omarchy-setup`.

## Where apps open

In `~/.config/hypr/hyprland.lua`, assign new windows to the numbered workspace on the active monitor. Keep the current workspace in view when sending a window to 3, 4 or 5. Follow the window for the other destinations.

| Workspace | Apps |
| --- | --- |
| 1 | Thunderbird |
| 2 | Ghostty |
| 3 | Google Chrome |
| 4 | Chromium, Helium |
| 5 | Obsidian, Basecamp |
| 6 | YouTube, Steam, Omarchy Meeting Recorder, Todoist |
| 7 | Herdr, T3 Code |
| 8 | ChatGPT, Claude, Grok, Antigravity, Gemini |
| 9 | Slack, WhatsApp, Discord, X |
| 10 | Zoom |

## Keyboard shortcuts

Keep personal overrides in `~/.config/hypr/bindings.lua`. Use Alt for workspace navigation and these launchers. Keep Super for window controls.

| Shortcut | Action |
| --- | --- |
| Alt + 1–9 or Alt + 0 | Switch to the corresponding workspace (0 selects 10). Unbind Super + number. |
| Alt + Shift + number | Move the focused window to that workspace |
| Alt + Enter | Open a terminal |
| Alt + F / Alt + Shift + F | Open the file manager / open it in the current directory |
| Alt + B / Alt + Shift + B | Open the browser / open a private window |
| Alt + N / D / O | Open the editor / Lazydocker / Obsidian |
| Alt + Y / Alt + X / Alt + Shift + G | Open YouTube / X / WhatsApp |
| Alt + Shift + X | Compose a post on X |
| Alt + Space | Open the apps menu |
| Alt + Shift + S | Suspend |
| Super + H / J / K / L | Focus left / down / up / right |
| Super + Y / I / U | Toggle split / toggle workspace layout / show keybindings |
| **Super + Q** | Close the focused window. Unbind Super + W. |
| **Super + Ctrl + Q** | Lock the screen with `omarchy-system-lock`. Unbind Super + Ctrl + L. |
