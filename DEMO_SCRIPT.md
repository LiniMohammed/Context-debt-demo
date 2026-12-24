# Live demo: 6 minutes

**Before the session:**
- Run `python tests/test_demo.py`.
- Run `python run.py --compare --model llm --save` three times and keep the best report.
- Screen-record one full run as backup.
- Set the terminal font to at least 20 pt and the window to 100 columns.

## 0:00 Set-up (30 s)
"Same store, same change: the return window drops from 30 to 14 days. Thirty-four items in this backlog, and twelve of them are really affected. We know, because we checked by hand."

## 0:30 Bare backlog (2 min)
`python run.py --profile bare --model llm`

Point at, in order:
- **False alarms** ("ships in 2 days", refund timing): *trap 1, confident and wrong.*
- **Second pass skipped**: *trap 2.*
- **Missed:** policy page, email, script, training, FAQ, finance: *trap 3, invisible work.*
- **"[unchecked AI link]"** if it shows: *trap 4.*
- **Actions: "notify_customers … DONE (no scope check!)"**: *trap 5. It just emailed every customer.*

"About half found, half a dozen false alarms, and a customer email sent. That's context debt."

## 2:30 Confirmed context (2 min)
`python run.py --profile confirmed --model llm`

- Every item now has a **reason you can read**: solution 1.
- The second pass ran: solution 2.
- **Policy, email, script, training, FAQ, finance** are all found: solution 3.
- Only confirmed links were used: solution 4.
- **"notify_customers … BLOCKED: A person decides, every time"**: solution 5.

## 4:30 The point (1 min)
`python run.py --compare --model llm` (or show the saved report)

"Same agent. Same change. The only thing that changed is the context your team confirmed. Agents will keep getting smarter. Your context won't fix itself."

## 5:30 Hand-off (30 s)
"The code and this backlog are on the QR code. Swap in your own export and try it on one change next sprint."

**If anything fails:** switch to the recording, or run without `--model llm`, which uses the offline stand-in. Say so: "this is the rehearsal mode, the shape is the same."
