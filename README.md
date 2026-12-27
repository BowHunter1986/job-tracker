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

First use: put a random code of 20 or more characters in `private/setup-code.txt`, then open `/#setup-CODE` once to make the owner's sign-in.

The same `index.html` also runs as a Claude artifact, without sign-ins or documents.

## Test

```
pip install playwright pillow && playwright install chromium
python3 tests/test_app.py
python3 tests/test_server.py
```
