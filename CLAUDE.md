# Momentum — month-end close for St. Moritz Watch

Scripts that run the monthly close in **Xoro** (St. Moritz Watch Corp, CAD home currency, FY ends **July 31**)
and **QuickBooks Online** (SMWCO = St. Moritz Watch Company Inc., USD). The checklist is the Todoist project
**Job Overview**; work only from it unless asked otherwise.

Read before working: `AUTOMATIONS.md` (what is scripted and how), `XORO_API.md` (endpoints, payload quirks).

## Ground rules
- Confirm before any write to Xoro, QuickBooks, a bank or email: show the exact entries first. Reads are free.
- Commits: no `Co-Authored-By: Claude` trailer. Work on a `<mon>-<yyyy>-close` branch and push.
- New Xoro writes: capture the real page's payload first (CDP on the debug Chrome, `execAjx` stubbed), then send.
  `xoro_cdp/` has the helpers; reload the page before each run. Xoro allows one session — if a tab shows
  `LoggedOut.aspx`/`login.aspx`, ask the user to log in on the debug Chrome (`--remote-debugging-port=9222`).
- FY2026 (to 2026-07-31) is under audit and **locked**. Changes there need the user to unlock and re-lock,
  and anything that moves a 7/31 balance must be reported to the auditors (D&H, Pan Zhang).
- Rec report PDF for a finished rec: `xoro_cdp/rec_report.sh <bankRecId> "<YY MM>"` (exports from the debug Chrome, files it).
- Rec PDFs the user sends: `python3 file_rec.py <pdf>` files it and ticks Todoist only at $0.00 uncleared.
  Old carry-overs (FY2025 AJE JE015996 on BMO USD / Umpqua; 2022–2025 pennies) are normal — explain, then tick on request.

## Monthly order (what worked in Sep 2026)
1. **Cards** (7): give the user each card's expected statement date; convert + upload via API (no
   BankStatementImport.csv needed); open recs; code lines with `card_coding.py` (suggest → user approves → post). DHL bill from 4002 → `dhl_bill.py --create`, paid by Amex 2106.
2. **Banks**: BMO CAD/USD, Umpqua 1140, Wise CAD/EUR/GBP, PayPal 1143, SC Cash 1121 — statements up, recs open.
3. **Payouts**: Shopify SC + Consolidated (`shopify_deposits.py`, then `--retry` after fixing missing orders),
   Stripe, Afterpay, PayPal (`paypal_deposits.py`), Amazon (workbook, `amazon_sheet_exports.py <from> <to>`).
4. **Bills**: Ceridian (`ceridian_bills.py`), Formula (`formula_bills.py`), others via `bills.py`.
   **Landed cost**: when the user adds carrier files (DHL 4002 + `E10*`, FedEx A2, Livingston, UPS, Scan Global),
   triage **every** charge: inbound import → match to a supplier bill by customs value = bill total and add to item
   cost (`xoro_cdp/landed_cost_bill.js` on a bill, `landed_cost.js` on a receipt; accrues 2145; carrier card line → 2145,
   not 7070/7020); outbound / EU-UK VAT → normal expense or `dhl_bill.py`; inbound with no matching bill → flag to the
   user. GST stays an ITC. 2145 must net to 0. USD carriers (Livingston, Scan Global → 2146) not scripted yet: say so.
   See AUTOMATIONS.md *Landed cost*.
5. **Recs**: user ticks in Xoro; help find matches with `xoro_ye_recon.fetch()` / `outstanding()`.
6. **SMWCO** in QuickBooks (`qbo_api.py`): reconcile 1142 Checking (1448) → P&L Net Operating Income →
   fulfillment worksheet (`Accounting Docs/Fulfillment Fees Worksheet - bill to Corp from Company.xlsx`,
   tab `FY <fy>`, col B) → QBO JE Dr 2810 / Cr 6015 (memo "Intercompany Fulfillment Income - <Month Year>")
   → Xoro JE Dr 7190 / Cr 1260 → 2810 and 1260 balances into cols H/G; they must net to 0.

## Recurring items and how they are booked
- **Umpqua → BMO wires lose $25**: Fund Transfer at the amount sent + JE Dr 7450 / Cr receiving bank $25.
  Umpqua USD → BMO CAD wires: transfer in USD at the rate printed on the wire (e.g. `97129CAD1.3766`).
- **"BOB INTL WIRES"** on Umpqua = transfer to **BMO USD 1170**; the rate-coded lines (e.g. `100910CAD1.4238`) = transfer
  to **BMO CAD 1160** at that rate (Todoist comments on Umpqua Corp 1140). Book both once the BMO statement confirms the amount.
- **"FUNDS TRANSFER TO DEP XXXXXX7206 FROM UACHPL"** on Umpqua = Umpqua ACH bill pay (vendor payments). The payee is
  in Umpqua online banking → ACH payments list (e.g. Oct 2026: Scan Global $270 → 7060, Matix Labs $500 → 7235). Ask which GL.
- **Rec off by fractions of a cent** (4-decimal Shopify FX lines) or an old penny: post a JE to 7450, upload a one-line
  statement for the same amount (`create_bank_statement` with `FAccountingId`), tick, finish (Umpqua Oct 2026, JE017581).
- **"DEP 5041721448" book transfers**: SMWCO's QBO Checking (1448); Xoro side is 1260 Intercompany.
- **Branch deposits at BMO CAD**: till cash = Cr 1121 Cash–Service Centre; Simon's own cash = Cr 2900 Shareholder Loan.
- **Redo** (since Nov 2026): Shopify `x-redo` line → item `x-redo` → Cr 4950 Redo Coverage Fees. Redo's monthly
  bill: coverage → Dr 4950 (nets to ~0), return labels we pay → Dr 7062 Return Shipping. Xoro won't map an item's
  income to a liability, hence 4950 instead of a clearing account. Older Redo charges sit in MISC income.
- **BMO CAD "DEFT SETTLEMENT"**: exactly **$5,900 = rent** → Dr 7680. Any other DEFT amount bundles several payments —
  the user looks up the breakdown in BMO first; don't code it. **"CUST # PP2…"** debits = Ceridian payroll → pay that
  pay period's Ceridian bill from 1160 (Cash), dated the bill date (Xoro refuses payment before the bill date).
- **BMO CAD "Interest"** (overdraft interest) → **7580 Interest Expense** (user, Nov 2026); the O/D facility fee stays 7450.
- **Manulife on BMO CAD**: the varying **BPY/FAC** debit = group benefits → **7840 Employee Benefits** (user, Nov 2026; Jul–Sep 2026
  went to 2900 by mistake); the fixed MSP/DIV ones (~$584 / $514) = Simon → 2900.
- **Time Token = "Dong Guan Zhen Shang"** on wires (Time Token's Dongguan factory): book Dongguan Zhenshang wire
  prepayments under vendor **TIME TOKEN COMPANY LIMITED** (341) so they can be applied to Time Token bills.
- **NordVPN** (Simon's VPN + antivirus, annual, US$149.88, auto-renews ~Jan 15 on **Amex Blue 1005**) = business
  software → **7520 Dues, Memberships and Subscriptions**, not 2900 (Simon, 2026-12-17).
- **Livingston** debits are duties (7020); a large Livingston *credit* is a tariff (IEEPA) refund → Cr 7020.
- **Restaurants on any card → 7320 Meals and Entertainment** (user, 2026-11-19): business expense, not 2900.
- **Property tax** (1140 W 7th Ave, City of Vancouver): accrue monthly Dr 7690 / Cr 2120 (vendor City of Vancouver)
  $2,215.50 = 2026 tax est. 26,586 / 12 (FY2027 from Aug 2026, JE017583–585). Feb advance + July balance payments clear 2120.
- **CAD deposits use rate 1** (Service Centre). A USD rate on a CAD deposit inflates it and blocks the rec.
- **Item receipts → bills**: `python3 receipt_bills.py` (dry run) → `--send`. API only, no Chrome: converts in place
  via `updateBill` (TypeId 20), bill date = receipt date. Xoro ignores `SimulatationFlag` there. Then apply vendor
  prepayments (1321) on Bill Payment. (17 receipts converted 2026-12-17.)

## Lessons from Sep 2026 (check these first next time)
- Before booking a vendor payment, look for an existing bill/prepayment under the vendor's exact name
  (e.g. "Formula Resource Group **Ltd.**") — duplicates were found for Formula and Evertime.
- A reconciled bill payment cannot be edited; use a vendor credit instead.
- Xoro recalculates line tax unrounded; add a ±0.01 GST tax adjustment to match an invoice total.
- Capture-only runs must block XHR/fetch writes, not just stub `execAjx` — a test save of CA-B002055 got through
  (Nov 2026, undone). `WebMethodClient` now borrows the debug Chrome's Xoro session (`xoro_cdp/cookies.mjs`), so API scripts no longer log the
  browser out (Nov 2026); it only logs in itself when the debug Chrome isn't logged in.
- QuickBooks: bank feed "For Review" and Reconcile are UI-only. Get the 9/30 bank balance from the user
  (Banking tile shows today's balance — back out later activity).
