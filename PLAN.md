# App plan and ideas

## Goal

One place to run every job, so the owner can see what a job really cost against what was charged. The aims are more profit per job and less office work.

## Who uses it

- A small concrete crew that also does some building work. Jobs are mostly foundations and flatwork, often for general contractors.
- Two people enter information. The rest of the crew does not.
- Mostly used on a phone at the job site, sometimes on a computer.

## What the owner wants

One central place for everything about a job, with the files backed up to organized Dropbox folders.

| Wanted | In the app now | Still missing |
|---|---|---|
| Hours | Daily hours by person and job, weekly totals | Nothing known yet |
| Manpower | Who worked, on which day | Planning who goes where ahead of time |
| Materials | Cost by category | Quantities, such as yards of concrete |
| Equipment | Rental cost only | Which machines were on the job, and their hours |
| Dates | Start and finish | A schedule or calendar |
| Permits | Cost, and the notes box | Number, status, inspections |
| Locations | Address as text | Map or directions |
| Quotes | Price, estimate, and Bid or Lost status | Building and sending a quote |
| Notes | One notes box per job | Dated notes |
| Plans and design | Nothing | Storing or linking drawings |
| Files backed up to Dropbox | CSV downloads by hand | Automatic backup and job folder links |

It should also be:

- Quick to use on a phone, with large buttons and plain words
- Clear about money: what was estimated, what was spent, what is left
- Good at catching missed money, such as extras that were never approved or billed

### Questions for the owner

- Which missing item would help most on the next job?
- Should quotes be built here, or stay in QuickBooks?
- Is linking to Dropbox folders enough, or should files open inside the app?

## Decided

- Build our own app instead of buying one.
- It will be a private web app hosted on Hostinger. Version 1 runs as a Claude artifact until that is ready.
- QuickBooks stays the official books, and the CPA keeps payroll. The app does not replace either one.
- Cost categories use the same numbers as QuickBooks, so the two can be compared.
- Try it on one real job before adding features.

## Version 1: built

- [x] Jobs with status, dates, price, amount collected and square feet
- [x] Estimate next to actual cost, by category
- [x] Daily hours by person and job, with weekly totals
- [x] Costs, with a mark for ones still waiting on the bill
- [x] Extras: customer approval, then billing
- [x] List of what needs attention
- [x] CSV downloads

## Next: move to Hostinger

Version 1 gets its sign-in and saved data from Claude. On Hostinger the app needs its own. The screens and the math can stay mostly as they are.

- [x] Hosting plan: Hostinger, shared with the company website
- [x] Web address: https://tracker.jensencustomconstruction.com
- [x] Automatic updates: every push to `main` goes to that address
- [x] Automatic tests on every push and pull request
- [ ] Server code between the page and the data. Proposed: Node.js, which Hostinger web plans run
- [ ] Database for jobs, people, hours, costs and extras. Proposed: MySQL, included with Hostinger
- [ ] Sign-in for each person. No public sign-up. The server checks the sign-in on every read and save, not only the page
- [ ] Passwords stored hashed, HTTPS only, and a limit on failed sign-ins
- [ ] Decide who may see pay rates and profit
- [ ] Daily database backup, with one test restore
- [ ] Move the saved version 1 data over, then check that the totals match

Database passwords and keys go in Hostinger's settings, never in this repository. The Hostinger address shows a "not ready" message until the sign-in and database are built. The working app is still in Claude.

Open question: move first, or try version 1 on a real job while the Hostinger version is built?

## Try it on a real job

- [ ] Use it on a real phone at a job site, including with poor signal
- [ ] Get both people entering information
- [ ] Write down what is slow, missing or confusing

## Ideas for later

Not in order, and not promised. The trial job decides what comes first.

- [ ] Machine hours by job
- [ ] Materials and equipment used on each job
- [ ] Permits: number, status, inspection dates
- [ ] Photos
- [ ] Plans and design files
- [ ] Quotes and bids, with a log of won, lost and why
- [ ] Job locations on a map
- [ ] Links to each job's Dropbox folder, and files backed up there
- [ ] Actual costs brought in from QuickBooks

## Known limits

- Needs an internet connection to save.
- Until the move to Hostinger, each user needs a Claude sign-in and an invitation to the app.
- A push to `main` updates the Hostinger address right away, even if the tests fail. The working app in Claude is updated separately, through Claude.

## What success looks like

Three finished jobs, each showing the estimate, the actual cost, the biggest miss and the profit.

## Working on the code

1. Make a branch and open a pull request that says what changed and why. Merge it only after the tests pass, because `main` goes live by itself.
2. Run `python3 tests/test_app.py`. It uses made-up data and checks the math and the phone layout.
3. Version 1 is one file with no build step. The Hostinger version will add server code, so agree on its layout before starting.
4. Keep saved data working: do not rename collections or fields without a plan to convert what is already saved.
5. **This repository is public.** Never commit customer names, addresses, prices, hours, pay, passwords or keys. Use made-up data in tests, issues and screenshots.
