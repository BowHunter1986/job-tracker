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
- [x] Quotes with a price list (kept in Settings), a concrete calculator, and a printable page
- [x] Works with no signal: entries wait on the phone and send later. Photos and files wait too
- [x] Can be added to a phone's home screen like an app
- [x] The phone menu is Jobs, Quotes, Calendar and More. Equipment, Time sheet and Settings are under More. On a wide screen Equipment is in the bar and the rest is under the initials. Each job in progress has Log work and Log expense on its card
- [x] Job types, each with a starter checklist the owner can edit. A new job gets its list by itself, and every job shows its next step with a Done button
- [x] Customers approve a quote or an extra from their link, for 30 days
- [x] Log work: hours, machines, what got done, weather and photos in one form, and a daily report to print
- [x] Pours and truck tickets, yards in against yards ordered, and a weather warning
- [x] Calendar of pours, pump times, inspections, job starts and past work days, and a private link to see it in Google Calendar
- [x] Payments by date, and what each customer still owes
- [x] Quiet sounds and small effects, with an off switch for each device
- [x] Daily backup, kept 14 days, and a copy to Dropbox each night that says when it fails and can be put back
- [x] Light mode, dark mode, or same as the phone

## Built and tested against stand-ins, waiting to be connected

| Connection | What it does | What it needs |
|---|---|---|
| Dropbox | Makes a folder for each project with 01 Bid, 02 Contract, 03 Plans and Permits, 04 Photos, 05 Change Orders, 06 Invoices and 07 Receipts. Files added on either side show on the other | The owner presses Connect Dropbox in Settings, under Connections. The Dropbox app is made and can open only its own folder |
| Claude | Reads a receipt or truck ticket and fills in the form. Measures from up to 6 photos, draws a plan with lengths, and starts a quote | An Anthropic API key |
| QuickBooks | Saves a quote as an estimate, emails it, and makes the invoice from it | An Intuit developer app with production keys |

Photo measurements are estimates. The app says to check with a tape before bidding or ordering.

## What we took from similar apps

We looked at Raken, Fieldwire, CompanyCam, Buildertrend, JobTread, Contractor Foreman, Projul and concrete calculator apps.

- Reviewers complain about weak phone versions and hard-to-find menus. So the phone menu sits at the bottom with four items, and adding things happens inside a job
- Daily hours, photos and notes are what crews use most. So each is two taps away
- Concrete contractors figure extra for waste. So the calculator adds it
- Poor signal is normal on a jobsite. So hours save without one

## Next, in this order

1. Connect Dropbox, then try one real job from start to finish
2. Connect Claude and compare its measurements with a tape on three jobs
3. Connect QuickBooks and send one test quote to the owner's own email
4. Send a test email alert and see that it arrives, in Settings, under Email alerts. They are off until an owner turns them on
5. Photos marked before, during and after, and drawing on a photo
6. Spanish screens, if the crew wants them

## Look

Taken from the company logo. Orange is an accent only: the main buttons and money spent. Backgrounds are white, black and concrete grey. Headings use Barlow Condensed, like the logo's lettering. Check changes in both light and dark.

## No lost work

What is typed in a form is kept on the phone until it is saved, so it comes back if the phone closes the page. Leaving a form with something typed takes a second press. Photos are made smaller before they are sent (2560 pixels on the long side), and ones the phone names IMG_1234 are named by date and time instead.

## Known limits

- Photos added with no signal wait on that phone until it has one. Signing out first loses them, and the app warns about that
- QuickBooks stays the official books, and the CPA keeps payroll
- Once an invoice is made, change it in QuickBooks

## Working on the code

The owner's manual is `manual.html`, linked from Settings and from the Get set up list. Any change that alters what someone taps or sees updates the manual in the same commit, with its date. `tests/test_server.py` checks that the buttons it names exist.

1. MULLET156 is the main developer and can push straight to `main`. No approval is needed. Run the tests first, because `main` goes live by itself
2. Run `python3 tests/test_app.py` and `python3 tests/test_server.py`. They use made-up data
3. No build step. `index.html` is the page, `hosted.js` is sign-in, documents and connections, `api.php` is the server, `sw.js` is for no signal
4. Keep saved data working. Do not rename collections or fields without a plan to convert what is already saved
5. Check access on the server, in `api.php`. Hiding something on the page is not enough
6. **This repository is public.** Never commit customer names, addresses, prices, hours, pay, passwords or keys. Use made-up data in tests, issues and screenshots

## Finding your way around

The open tab is filled in. Each section has its own color (Jobs blue, Quotes plum, Calendar brown, Equipment teal, Time olive, Settings gray), and the bar under the logo and the page title match it. Orange is kept for the main action buttons. The colored tabs, status stripes, Settings tiles, sounds and effects follow the Dental Office Suite.

- Red needs someone now, orange soon, green is done or good news. The same everywhere
- Fill in what the app can know, and put rarely used fields in a closed group. Ask for each thing once: the customer's name, phone and email live on the job, and quotes read them from there
- Hints sit behind a small (i)
- Sounds play only after the person's own tap: tick, untick, chime (saved), finish (a whole list, paid in full), whoosh (undo), bonk (not saved)

## Equipment

The Equipment tab is the only place machines are listed. It shows each machine's hours or miles, what service is due, and its history. Machine hours are logged on a job with the crew's hours, and they count toward the next service from the last meter reading. Anyone signed in can log service. Only people who can see money see or enter the cost.

## Connections

Each connection in Settings has a box: green when the last test worked, red when it did not, plain when it is not connected. Test really uses the service: Dropbox saves and removes a small file, Claude answers one word, QuickBooks reads the company name. A new connection tests itself once.

## Import and export

Settings > Import and export. Every list exports to CSV, and the same columns can be imported. Import shows what is new, what will be updated and what has a problem before anything is saved, and can be undone right after. Names match existing jobs, people, machines and prices. The equipment list goes in this way once it is finished.

## Sending things to a customer

"Send to customer" in a job makes a private link to the quotes, photos and files that were picked. The owner texts or emails it from his own phone or email, so the app needs no mail or text service. The page needs no sign-in. A link holds a copy of the quote as it was, works for 60 days, shows when it was opened, and can be turned off on the job's Files tab.

The customer signs with a finger, or uses their typed name, to approve each quote or extra, or turns it down. The server saves the signature, name, time, internet address and a copy of exactly what they saw. It accepts one answer for each item, refuses if the quote or extra was changed after it was sent, and refuses anyone signed in to the app. Approving a quote on a Bid sets the job price and moves it to Scheduled.

A yes makes a PDF: a contract for a quote, a change approval for an extra. The app writes it itself (class Pdf in api.php), always from the saved answer, so it never changes. A copy goes in 02 Contract or 05 Change Orders in Dropbox. Settings > Contracts holds the business address and the owner's rights wording, copied into each link when it is made.

Work on a home (every quote, unless it is marked Not work on a home) carries the right to cancel in ORS 83.710 to 83.750: the bold line beside the signature, the date signed, a box to confirm they were told out loud, and two filled-in copies of the notice at the end of the PDF. `CANCEL_LINE` and `cancel_text()` hold the words the law sets, so do not reword them. `cancel_by()` counts three business days and skips weekends and holidays. The contract terms are in `CLAUSES` and `RIGHTS` until an owner edits them in Settings. A lawyer has not reviewed any of this yet.

Oregon's three notices are not part of the PDF. The state's form says the lien notice is delivered in person or by mail, so the quote page links to the forms and records the day they were signed.

A bill goes on the same kind of link. `bill_of()` in api.php adds it up from the saved price, approved extras and payments, and refuses to ask for more than is owed. Sending one sets `billed` on the job and, without QuickBooks, marks approved extras billed. It takes no payment.

Quotes also carry `scope` and `excl` (what is and is not included), one item on each line. `bidopts` holds wording to tick. A line whose unit is "allowance" shows as an allowance. `notices` on a quote is a date, `no` (not a home) or `sub` (working for a builder), and the last two leave out the homeowner's right to cancel. Job numbers come from `next_num()` on the server and are never used twice. `catch_up()` runs once to number older jobs and add the bid wording and foundation lists. This repo is public: never put a real customer or real prices in it.

A pump rental is a job with `kind` pump and a `time`. A pour's `place` is blank, `own` (our pump) or `hire`. `pumpDay()` finds who has the pump on a day.

Machines carry `bill` (an hour), `minHours`, `day`, `week`, `month`, `op`, and move-in rules (`move` own or hire, `moveFee`, `moveMiles`, `moveRate`, `movePct`). `moves` holds each trip to a job: `bill` is the charge, `cost` the hauler's price. `machineDays()` adds up hours by machine and day. A quote line that starts "Move-in: " is matched to a logged move by the machine's name.

## Proposal drawings and AI photos

`drawing.js` turns one saved list of shapes into the picture, the PDF and the DXF, for the app and the customer's page. `draw()` in api.php has Claude turn a description into those shapes. Claude cannot make pictures, so `slab_photo()` sends the site photo, an outline of the four dots and the description to OpenAI's image edit API, 30 a day at most. The setting `img_model` picks another model.

## Invoices in QuickBooks

One invoice for each approved quote, and one for each approved extra, to the same customer. The job name and address go in the customer memo, and the job, quote number or who approved the extra go in the private note. No tags or Projects are needed. "Check QuickBooks" adds up what was paid on all of a job's invoices.

## Forecast and calendar link

Each open job gets the forecast at its own address. The Census Bureau finds the address, and if it cannot, the ZIP in it is used, then the default ZIP from Settings. Forecasts are from the National Weather Service. All of it is free and needs no key. Forecasts are kept 3 hours. If it cannot be reached, nothing else is affected.

The calendar link is made in Settings by each person and shows only the projects they can see, with no prices. It is one way: change things here, not in Google. Google decides how often it checks.

Inspections are their own list, so a permit can have any number. The old `inspect` date on a permit is turned into one by `split_inspection()`, once for old permits and whenever an older copy of the page sends it.
