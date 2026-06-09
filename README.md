# ableton-cleaner

A macOS CLI tool that finds and removes all traces of Ableton Live from your system — including app files, preferences, caches, receipts, and user data.

## Requirements

- macOS
- Python 3.6+

## Usage

### Scan

List all Ableton Live traces found on your system:

```bash
python3 ableton_cleaner.py scan
```

Example output:

```
Scanning for Ableton Live traces...

[APP FILES]
──────────────────────────────────────────────────────────────────────────────────────────
  APP            /Applications/Ableton Live 12 Suite.app                        7.6 GB
  PREFS          ~/Library/Preferences/com.ableton.live.plist                   4.0 KB
  APP SUPPORT    ~/Library/Application Support/Ableton                         59.6 MB
  CACHE          ~/Library/Caches/com.ableton.live                            856.0 KB

[USER DATA]
──────────────────────────────────────────────────────────────────────────────────────────
  USER DATA      ~/Music/Ableton                                                73.6 MB

──────────────────────────────────────────────────────────────────────────────────────────
  Total: 7.7 GB across 5 items
```

### Clean

Move all found traces to the Trash (reversible):

```bash
python3 ableton_cleaner.py clean
```

You will be shown the total size and asked to confirm before anything is deleted.

#### Options

| Flag | Description |
|---|---|
| `--permanent` | Delete permanently instead of moving to Trash |
| `--yes` / `-y` | Skip the confirmation prompt |

```bash
# Delete permanently without confirmation
python3 ableton_cleaner.py clean --permanent --yes
```

## What gets removed

| Category | Location |
|---|---|
| Application | `/Applications/Ableton Live*.app` |
| Preferences | `~/Library/Preferences/com.ableton.*` |
| App Support | `~/Library/Application Support/Ableton/` |
| Caches | `~/Library/Caches/com.ableton.*` |
| Logs | `~/Library/Logs/Ableton/` |
| Launch Agents | `~/Library/LaunchAgents/com.ableton.*` |
| Containers | `~/Library/Containers/com.ableton.*` |
| Group Containers | `~/Library/Group Containers/com.ableton.*` |
| Package Receipts | `/var/db/receipts/com.ableton.*` |
| User Library | `~/Music/Ableton/` |

> **Note:** Items in system locations (package receipts) require `sudo` and are always permanently deleted — they cannot be moved to the Trash.

## License

MIT
