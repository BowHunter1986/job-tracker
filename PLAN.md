# App plan

Live at https://tracker.jensencustomconstruction.com. Every push to `main` goes there by itself, even if the tests fail.

## Goal

One place to run every job, so the owner can see what a job really cost against what was charged. The aims are more profit per job, accurate invoices and less office work. It is used mostly on a phone at the jobsite.

## Working now

- [x] Sign-in for each person. Owners see everything. Everyone else sees only the projects they are put on
- [x] A separate setting for who can see prices, costs and pay. Others never receive those numbers, not only on screen
- [x] Jobs, details, permits with a copy attached, and checklists with who ticked what
- [x] Man hours and equipment hours, with cost and charge rates, and a total to invoice from
- [x] Costs with a photo of the receipt, estimate next to actual, and extras with customer approval
- [x] Quotes with a price list, a concrete calculator, and a printable page
- [x] Works with no signal: entries wait on the phone and send later. Files need a signal
- [x] Can be added to a phone's home screen like an app
- [x] Daily backup, kept 14 days
- [x] Light mode, dark mode, or same as the phone

## Built and tested against stand-ins, waiting to be connected

| Connection | What it does | What it needs |
|---|---|---|
| Dropbox | Makes a folder for each project with 01 Bid, 02 Contract, 03 Plans and Permits, 04 Photos, 05 Change Orders, 06 Invoices and 07 Receipts. Files added on either side show on the other | The owner presses Connect Dropbox on the More page. The Dropbox app is made and can open only its own folder |
| Claude | Measures from up to 6 photos, draws a plan with lengths, and starts a quote | An Anthropic API key |
| QuickBooks | Saves a quote as an estimate, emails it, and makes the invoice from it | An Intuit developer app with production keys |

Photo measurements are estimates. The app says to check with a tape before bidding or ordering.

## What we took from similar apps

We looked at Raken, Fieldwire, CompanyCam, Buildertrend, JobTread, Contractor Foreman, Projul and concrete calculator apps.

- Reviewers complain about weak phone versions and hard-to-find menus. So the phone menu sits at the bottom, with one Add button on every screen
- Daily hours, photos and notes are what crews use most. So each is two taps away
- Concrete contractors figure extra for waste. So the calculator adds it
- Poor signal is normal on a jobsite. So hours save without one

## Next, in this order

1. Connect Dropbox, then try one real job from start to finish
2. Connect Claude and compare its measurements with a tape on three jobs
3. Connect QuickBooks and send one test quote to the owner's own email
4. Pour tickets: truck, yards, time and ticket photo, matched against yards ordered
5. Daily log: weather, who was there, work done, and photos in one report
6. Machine hour meters and service reminders
7. Calendar for pours, pump and inspections
8. Customer approval of a quote or an extra from a link

## Look

Taken from the company logo. Orange is an accent only: the main buttons and money spent. Backgrounds are white, black and concrete grey. Headings use Barlow Condensed, like the logo's lettering. Check changes in both light and dark.

## Known limits

- Files and photos cannot be added without a signal
- QuickBooks stays the official books, and the CPA keeps payroll
- Once an invoice is made, change it in QuickBooks

## Working on the code

1. MULLET156 is the main developer and can push straight to `main`. No approval is needed. Run the tests first, because `main` goes live by itself
2. Run `python3 tests/test_app.py` and `python3 tests/test_server.py`. They use made-up data
3. No build step. `index.html` is the page, `hosted.js` is sign-in, documents and connections, `api.php` is the server, `sw.js` is for no signal
4. Keep saved data working. Do not rename collections or fields without a plan to convert what is already saved
5. Check access on the server, in `api.php`. Hiding something on the page is not enough
6. **This repository is public.** Never commit customer names, addresses, prices, hours, pay, passwords or keys. Use made-up data in tests, issues and screenshots

## Finding your way around

The open tab is filled in. Each section has its own color (Jobs blue, Time olive, Quotes plum, More gray), and the bar under the logo and the page title match it. Orange is kept for the main action buttons. The idea of colored, filled tabs with counts comes from TDC Supply Room.

## Equipment

The equipment list is kept on the More page. The Equipment tab shows each machine's hours or miles, what service is due, and its history. Machine hours are logged on a job with the crew's hours, and they count toward the next service from the last meter reading. Anyone signed in can log service. Only people who can see money see or enter the cost.

## Connections

Each connection on the More page has a box: green when the last test worked, red when it did not, plain when it is not connected. Test really uses the service: Dropbox saves and removes a small file, Claude answers one word, QuickBooks reads the company name. A new connection tests itself once.

## Import and export

More > Import and export. Every list exports to CSV, and the same columns can be imported. Import shows what is new, what will be updated and what has a problem before anything is saved, and can be undone right after. Names match existing jobs, people, machines and prices. The equipment list goes in this way once it is finished.

## Sending things to a customer

"Send to customer" in a job makes a private link to the quotes, photos and files that were picked. The owner texts or emails it from his own phone or email, so the app needs no mail or text service. The page needs no sign-in. A link holds a copy of the quote as it was, works for 60 days, shows when it was opened, and can be turned off on the job's Files tab. Later: let the customer approve a quote from that page.
