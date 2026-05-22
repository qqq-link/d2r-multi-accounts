# D2R Multi ACCOUNTS Launcher

Launcher for managing and launching multiple Diablo II: Resurrected accounts.


## UI Preview

![D2R Multi Accounts Launcher UI](./ui-image.png)

## Features

- Automatically requests administrator permission when needed.
- Launch all configured accounts in one action.
- Close all running Diablo II: Resurrected instances in one action.
- Create groups of accounts and launch selected groups together.
- Manage account display names, login details, server, window mode, and optional mod settings from the UI.
- Show each account's display name in the D2R window title when running in Windowed mode.
- Controled logs

## Risk Notice

- This project is a local launcher and account configuration manager. It is not a bot, gameplay automation tool, map assistant, loot helper, or farming script.
- The launcher does not modify Diablo II: Resurrected game files and does not inject code into the game.
- The tool is intended to help users manage their own local launch workflow, saved account entries, window titles, and account groups.
- Use the tool responsibly and make sure it complies with the rules, terms, and policies that apply to your game account and region.
- This launcher uses Sysinternals `handle64.exe` to inspect and close D2R handles so multiple game instances can run. Closing the wrong handle or using the tool on the wrong process can make an application unstable, crash it, or cause data loss.
- `handle64.exe` requires elevated permissions for some operations. Only download it from Microsoft Sysinternals, and review any administrator permission prompt before approving it.
- Account configuration is saved locally, including login details. Keep local config file private, do not commit it to Git, and do not share the folder without removing sensitive data first.
- Local logs and screenshots may contain account names, paths, or other personal information. Review them before sharing debug files.

## Requirements

- Windows
- Python 3, if running from source
- Diablo II: Resurrected installed
- Sysinternals `handle64.exe`
- Administrator permission when launching games or closing handles. The launcher can request this automatically.

Download Handle from Microsoft Sysinternals:

```text
https://learn.microsoft.com/sysinternals/downloads/handle
```

## How to Use

1. Start the launcher from source or from the built EXE [Download D2R-Multi-Accounts.exe](https://github.com/qqq-link/d2r-multi-accounts/raw/main/.
   - Source entry file: `python d2r_launcher.py`
2. In the Global section, choose:
   - `D2R.exe`
   - `handle64.exe`
   - default server
   - optional log settings
3. Add account rows.
4. Fill in each account:
   - display name
   - username/email
   - password
   - server
   - window mode
   - optional mod name
   - display name, which is used in the D2R window title when the account runs in Windowed mode
5. Click `Save Settings`.
6. Use:
   - `Launch` to start one account
   - `Launch All` to log in and start every configured account
   - group `Launch` to start selected accounts in a group
   - `Close Handles` to only clear D2R multi-instance handles
   - `Close All Instances` to force close all running configured D2R instances

The same setup flow applies whether you run the Python file directly or run the compiled EXE. Use the UI buttons to set paths, then save.

## Groups

Groups let you organize multiple accounts and launch a selected set together.

1. Add accounts first.
2. Add a group.
3. Give the group a display name.
4. Use `Select...` to choose accounts from existing account display names.
5. Save settings.
6. Click the group's `Launch` button.

You can create multiple groups for different account combinations, then launch only the group you need instead of launching every saved account.

## Logs

Runtime logs are written under:

```text
logs/
```

Enable `Log Enabled` in the UI to also show runtime logs in the launcher window.


## Important Notes

- Passwords are saved in plain text in the launcher config. Keep the config private.
- `Launch All` uses the saved account configuration to start all configured accounts.
- `Close All Instances` force closes all running `D2R.exe` processes.
- The launcher is intended for Windows. Launch and handle features are not available on non-Windows systems.

## Donate

If this launcher makes your D2R routine a little easier, a coffee for the author is always appreciated:

[https://buymeacoffee.com/silverwind](https://buymeacoffee.com/silverwind)