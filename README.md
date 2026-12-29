# Job tracker

[How to use it](manual.html) is the owner's manual. In the app it is under Settings.

A phone-first app for a small concrete and building contractor: jobs, hours, equipment, costs, receipts, permits, checklists, documents and quotes.

See [PLAN.md](PLAN.md) for what works, what is next, and how to work on the code.

## How it is built

| File | Job |
|---|---|
| `index.html` | The page |
| `hosted.js` | Sign-in, saving, documents, and connection settings |
| `api.php` | The server. PHP 8.3 with SQLite, no other packages |
| `sw.js`, `manifest.json` | Opening with no signal, and the home screen icon |
| `.htaccess` | Serves only the app's own files, over HTTPS |

Saved data, backups and keys live in a `private` folder next to the website folder on the server. It is never in this repository and cannot be downloaded from the site. Documents live in the owner's Dropbox.

## Backups

With Dropbox connected, the site sends a copy of its data to `_Job Tracker Backups` in the owner's Dropbox: every 3 hours while the app is in use, and at night when `.github/workflows/backup.yml` asks for it. It sends one only when something changed. The data goes from the site to Dropbox and never through GitHub. Fourteen days are also kept in `private/backups`. Copies hold no passwords, sign-ins or connection keys. GitHub turns off nightly jobs in a repository with no changes for 60 days, and emails first. If that happens, turn it back on under Actions. The copies made while the app is in use do not depend on it.

To put one back:

1. Turn off the site or make sure nobody is using it. Keep a copy of `private/tracker.sqlite`.
2. Delete `tracker.sqlite-wal` and `tracker.sqlite-shm` in `private` if they are there.
3. Upload the backup to `private` and name it `tracker.sqlite`.
4. Put a random code of 20 or more characters, using only 0 to 9 and a to f, in `private/setup-code.txt`.
5. Open `/#setup-CODE` and use the owner's old email with a new password. The link works once.
6. In Settings, send each person a new sign-in link and connect Dropbox and the others again.

First use: put a random code of 20 or more characters in `private/setup-code.txt`, then open `/#setup-CODE` once to make the owner's sign-in.

The same `index.html` also runs as a Claude artifact, without sign-ins or documents.

## Test

```
pip install playwright pillow && playwright install chromium
python3 tests/test_app.py
python3 tests/test_server.py
```
