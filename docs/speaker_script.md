# Speaker script: 15-minute slot (Dec 11, 2026)

*Updated Dec 12, after the talk, with the follow-up runs ([extra_experiments.md](extra_experiments.md)).*

Read it aloud a couple of times until it sounds like you, then talk from the cue line on each slide rather
than reading word for word. Times are upper limits; together they come to about 11 minutes with the demo
(about 1,450 spoken words), which leaves about 4 minutes for questions. **[Bracketed]** lines are actions, not speech.

---

### 1 · Cover (0:25, ends 0:25)
**Cue: open with the 2 a.m. story, then the one-line promise.**

Good afternoon, everyone. I'm Mayank Garg.

Picture this. You've built an AI agent that enters your company's invoices. It's 2 a.m., and the
database stops answering. What does your agent do? Almost every agent today does the same thing: it
tries again. And that is exactly how one invoice ends up saved twice.

My project, Self-Healing AI Agents, is about teaching agents to fail smarter.

### 2 · The problem (1:00, ends 1:25)
**Cue: a plain retry fixes only some failures.**

That 2 a.m. story is really one of three ways tools fail. Agents call databases, APIs and file systems
all the time, and the usual fix when one fails is "try again." Sometimes that's fine. If a tool times out,
or sends back garbled JSON, a retry usually works, and today's models already do that on their own.

But there are two other kinds of failure where retrying doesn't help. One is bad data. Say the line items
on an invoice don't add up to the total. Retrying just reads the same wrong numbers again; something has
to go back and re-read the source.

The other is sneakier: side effects. Imagine a save that times out, but it actually went through. The
agent doesn't know that, so it retries, and now the record is saved twice. The fix has become the damage.

So "just retry" treats three very different problems the same way. That's the gap I looked at.

### 3 · Research questions (0:50, ends 2:15)
**Cue: three questions, each with a guess I wrote down before running anything.**

I asked three questions, and for each one I wrote down what I expected beforehand, so the results could
prove me wrong.

First: does the full supervisor package, which I'll call config C, beat plain retries? C bundles a few
things together, so this tests the package as a whole. My guess was that it would help mostly on bad data.

Second: when it's time to stop and restart, who should make that call, a fixed rule or the model itself?
I expected the rule to be faster and cheaper.

Third: can guardrails block unsafe writes without getting in the way of good ones?

And to set expectations: this is one invoice workflow, one model, and failures that I inject myself.

### 4 · Architecture (1:00, ends 3:15)
**Cue: the supervisor, not the model, decides the recovery.**

Here's how it fits together. On the left is the agent, Claude Haiku. It calls tools that live on an MCP
server: read the invoice, validate it, save the record. I inject the failures inside those tools, so to
the model they look exactly like real failures.

The key piece is in the middle: the supervisor. Every tool call passes through it. When something goes
wrong, it gives the failure a label: a timeout, a parse error, a schema error, bad arithmetic, a conflict
with the trusted copy, an exhausted budget, or no progress. If more than one applies, a fixed order picks
one. Then the supervisor chooses the recovery. Not the model; a plain rule.

Records go into a small SQLite database through guardrails, and anything the supervisor gives up on goes
to a human review queue.

### 5 · Recovery map (0:45, ends 4:00)
**Cue: each failure type gets its own fix, and every fix has a limit.**

This slide is basically the supervisor's rulebook. A timeout: wait a little longer and retry, up to three
times. Broken JSON: retry once, then ask the model once to fix it. Numbers that don't add up: go back and
re-read the invoice. And if we've run out of budget, or the same call keeps failing, we pull the emergency
brake: cancel, restart once, and if that fails too, stop and hand it to a person.

The important part is that every one of these has a hard limit, so the agent can never loop forever. And
every decision is logged, so any run can be checked afterwards.

### 6 · Experiment design (0:40, ends 4:40)
**Cue: 3,330 runs against the real model, each invoice tried by A, B and C.**

I compared three setups. A has no supervisor recovery at all. B retries any error up to three times,
which is the standard approach. And C is the full package.

The main experiment is 50 invoices, four failure scenarios, and three repeats. Every invoice gets exactly
the same failure under A, B and C, so it's a fair side-by-side comparison. With the extra ablations and a
stress test, that's 3,330 runs against the real model, and the whole thing cost about four and a half
dollars.

### 7 · RQ1 results (1:25, ends 6:05)
**Cue: 66.5% to 98.2%, but one run in five needs a person.**

So, does it work? The measure I care about is safe success: the right record gets saved, and nothing bad
is saved alongside it. No wrong records, no duplicates.

A and B both land at 66.5%. C gets 98.2%. But I want to be upfront about that number. It includes records
that C held back for review, invoices over five thousand dollars, and in the experiments the reviewer is
an automatic stand-in that approves a record only if it's exactly right. So it's a best case. Take the
human out completely and C saves the right record on its own in 472 of 600 runs, 78.7%. Roughly one run
in five needs a person.

Where does the gain come from? Two places. On bad data, A and B get zero, because they keep retrying the
same wrong numbers, while C gets 93%, because it goes back and re-reads the invoice. On timeouts, all
three end up with the right record, but A and B also save a duplicate about a third of the time, so those
don't count as safe. Broken JSON the model fixes on its own.

And looking only at the runs where C and B disagreed, C won 190 and B won none.

### 8 · RQ2 results (0:35, ends 6:40)
**Cue: the rule pulls back twice as fast, at half the cost.**

Second question: who should decide to pull back? Here the tool is broken for good, so nothing can really
succeed; the question is how quickly and cheaply we give up. The supervisor pulled back after 3 tool
calls. The model, left to decide, took about 7. Over the whole run that's about twice the tokens, 14.5
thousand against 7, and the slowest runs took three times as long. A simple rule knows when to stop better
than the model does.

### 9 · Attribution (0:35, ends 7:15)
**Cue: guardrails stop the duplicates; recovery fixes the bad data.**

A fair question is: which part of C is doing the work? C changes the recovery and adds guardrails at the
same time. So I pulled them apart with a two-by-two. Turning guardrails on removed all 51 duplicate
writes, whichever recovery was used. Typed recovery took bad-data success from zero to between 84 and
93%, with or without guardrails. Those four versions first ran on slightly different code, so I reran the
two-by-two on one version, 50 invoices each, and saw the same pattern: duplicates from 17 to zero, and
bad-data success from zero to 43 or 44 out of 50.

### 10 · Real receipts (0:40, ends 7:55)
**Cue: on real receipts the effects hold, but recovery wins less often.**

The other obvious criticism is that synthetic invoices are too clean. So I reran the comparison on 53
real scanned receipts from the CORD dataset, with real OCR text and human labels.

The good news: both effects hold. On bad data, C recovers 42% against 4% for A and B, and the guardrails
still block every duplicate. The honest news: 42 is a lot lower than 93. On real receipts the model often
spots the bad total itself and quietly stops, before the supervisor ever sees an error it could act on.

### 11 · Live demo (2:20, ends 10:15)
**Cue: a tool that never answers; watch the supervisor contain it.**

Let me show you what this looks like live. **[Switch to the terminal.]**

Picture an accounts-payable team that uses an agent to enter invoices. The task is simple: save this one
invoice correctly. But I've rigged one tool so it never answers. What I expect is that the supervisor
contains the problem and hands it to a person, instead of looping forever or saving something wrong.
**[Type `make demo`.]**

- **[Timeouts appear]** You can see the tool missing its one-second deadline. The supervisor waits a
  quarter of a second, then half a second, and tries again.
- **[NO_PROGRESS + pullback #1]** Three identical failures in a row is no progress, so the supervisor
  pulls back and cancels the attempt. Notice the model didn't decide that; the supervisor did.
- **[Re-run, pullback #2, terminated]** It gets one clean restart. The same thing happens, so after the
  second pullback it stops, rather than going round in circles.
- **[Review prompt]** And now it's in the review queue, with the record the agent prepared and the trace
  of everything that happened. As the reviewer I'd check it against the invoice, and approve it.
  **[Type `a`, Enter.]**

So that's the whole path: notice the failure, try the right fix, give up safely, and hand it to a person.

*If the API fails: run `make demo-mock` and say "same supervisor, with a scripted model". If that fails
too, play the backup clip and say "this is a recording from December 11".*

### 12 · Limitations (0:40, ends 10:55)
**Cue: what these results don't show.**

I want to be clear about what this doesn't show. It's one constrained workflow, not proof that agents are
reliable in general. One model. Failures I injected myself, and the one-time ones only hit the first
call. Fifty synthetic invoices, and 53 real receipts that I filtered and added a header to. The model is
random too: when I ran C twice on the same bad-data cases, it scored 43 of 50 both times, but 12 invoices
changed outcome. The reviewer is an oracle. And in the
stress test where the invoice changed mid-run, the model refused to overwrite what it had just read. That's
safe, but it isn't success.

### 13 · Takeaways (0:20, ends 11:15)
**Cue: type the failure, let a rule decide when to stop, guard the writes.**

So if you take three things away: work out what kind of failure you're dealing with; let a rule outside
the model decide when to stop; and protect the writes. The code and all the results are on GitHub.
Thank you, I'm happy to take questions.

---

## Likely questions, short answers

**"Can you trust the bad-data rate when 12 of 50 outcomes flipped?"** Only as an estimate. Two draws both
gave 43 of 50, but that is one replication, and the 95% interval on 43 of 50 is still about 74 to 93%.
The large gap, zero against 43, is safe to state; a difference of a few invoices is not.

**"What is your unit of replication: run, seed or invoice?"** The invoice. Seeds only change the fault
plan, so the three runs of an invoice are not independent, and a run-level McNemar test overstates the
evidence. So I also collapse to one result per invoice: C beats B on all 50 (sign test, p about 2e-15),
and the bootstrap resamples whole invoices. That handles repeated invoices. It does not show the result
carries over to other invoices, models or tasks.

**"Are the traces for every reported run available?"** Yes, as archives in the results folders, including
the follow-up runs. The exception is the 1,029 attempts that failed on a usage limit; their traces were
overwritten by the re-runs, and they are in no metric.

**"Why not just let the model decide how to recover?"** Two reasons. Rules in a prompt aren't enforced,
but rules in the supervisor and the tools always are. And when I tested it, the model took about twice
the calls and tokens to stop, and its slowest runs took three times as long.

**"Isn't 98.2% inflated by a perfect reviewer?"** It's a best case, and I say so. That's why I also
report the no-human number, 78.7%, which is still well above A and B at 66.5%.

**"Why did B beat C in the checkpoint test?"** Luck of timing. B's save went through before it ever
re-read the changed invoice, so it never saw the change. C noticed and stopped safely, with zero wrong
saves. The fix is to send those conflicts to a person.

**"Does this work in the real world?"** I checked it on real receipts, not just synthetic data, but it's
still one task and one model, so I can't claim it works everywhere. Other models and tasks are next.

**"What stops the model from changing the idempotency key?"** In principle, nothing: a save without a key
is rejected, but the model could change it. In practice it never did, and duplicates went from 51 to 0.
A stronger fix is for the supervisor to attach the key itself.

**"Isn't handing work to a person just pushing the problem back?"** Only the hard cases go to a person.
With no human at all, C still finishes 78.7% safely. The rest are high-value invoices or tools that never
recover, where you'd want a person anyway. Better to ask than to save something wrong.

**"What would you do next?"** Three things. Send any run that ends with nothing saved to a person, which
fixes the silent stops, and do the same for checkpoint conflicts. Test on more real data. And try other
models.

---

## Rehearsal checklist
- [ ] Two read-throughs with a timer. Mark any slide that overruns by 10 seconds or more and cut a sentence.
- [ ] One full run with the live demo, timed. Target: about 11 minutes.
- [ ] Practise the fallback switch once: `make demo-mock`, then the backup clip.
- [ ] Record the backup (see below).

## Recording the labelled backup (demo only, about 2 minutes)
The course allows "a recording of the actual working system as a backup if technical issues interrupt
the live demo", clearly identified as recorded. It covers the demo only; the slides are presented live.
1. Open the deck at the **Backup recording** slide and a terminal in the repo. Press **Cmd-Shift-5**,
   choose **Record Entire Screen**, pick your microphone under *Options*, and click **Record**.
2. On the label slide, say: "This is a backup recording of the demo, made on December 11, 2026."
3. Switch to the terminal and give section 11 as written, but type `make demo-record` instead of
   `make demo`. It prints a **BACKUP RECORDING** banner with the date before and after the run.
4. Approve the held record (`a`, Enter), then stop with the stop button in the menu bar.
   Rename the file to `backup_demo_2026-12-11.mov`.
5. In the talk, play it only if both `make demo` and `make demo-mock` fail, and say it's a recording.
