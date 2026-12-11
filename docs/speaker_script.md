# Speaker script: 15-minute slot (Dec 11, 2026)

Read it aloud a couple of times, then talk from the bold line on each slide. The script is about 950 words:
roughly 7 minutes of speech, and 9–10 minutes with pauses, slide changes and the 18-second demo run. That
leaves 5–6 minutes for questions. The per-slide times are upper limits. **[Bracketed]** lines are actions, not speech.

---

### 1 · Cover (0:20, ends 0:20)
**When an agent's tools fail, a deterministic supervisor that types the failure, guards the writes and can pull back does better than blind retries, in one invoice workflow.**
Hi, I'm Mayank Garg. My project is self-healing AI agents: fault-tolerant tool use with adaptive error recovery.

### 2 · The problem (1:00, ends 1:20)
**A plain retry fixes only some failures.**
Tool-using agents fail in three different ways. Some failures are transient: a tool times out or returns
broken JSON. Trying again usually works, and modern models already do that by themselves. Some failures
are bad data: the line items don't add up to the total. Retrying repeats the same mistake; something has
to go back and re-read the source. And some are side effects: a write times out *after* it already
saved. A blind retry then saves the record twice, so the fix becomes the damage. Retry-everything treats
all three the same way. That's the gap.

### 3 · Research questions (0:45, ends 2:05)
**Three questions, each with a hypothesis we could get wrong.**
RQ1: does the full supervisor package, which we call C, beat fixed retries? C bundles typed recovery,
guardrails and the pullback policy, so the core experiment measures the package, not typed recovery
alone. We expected a gain mainly on bad data. RQ2: should a
deterministic supervisor or the agent itself trigger the pullback? We expected the supervisor to be
faster and cheaper. RQ3: do guardrails stop unsafe writes without blocking good ones? The scope is one
invoice workflow, one model, and faults we inject.

### 4 · Architecture (1:00, ends 3:05)
**The supervisor, not the model, decides the recovery.**
There's one LLM agent, Claude Haiku, which calls tools on an MCP server. The faults are injected inside
those tool handlers, so the agent sees them exactly as it would see real failures. Every tool result goes
through a supervisor that classifies it into a typed event: timeout, parse error, schema error,
arithmetic error, consistency error, budget, or no progress. When several fire at once, a fixed precedence
picks one, and the supervisor decides the recovery right there; it's a fixed rule outside the model, not
a separate monitoring service. Writes go to SQLite through guardrails, and runs that end terminated are
escalated to a human review queue.

### 5 · Recovery map (0:45, ends 3:50)
**Each event type gets its own bounded recovery.**
A timeout gets backoff and up to three retries. A parse error gets one retry, then one re-prompt. Bad
arithmetic means re-read the source and extract again. Budget exhaustion or no progress means an
emergency pullback: cancel the attempt, re-run once, and then terminate and escalate. Every recovery has
a hard cap, so the agent can never loop forever, and every decision is logged.

### 6 · Experiment design (0:40, ends 4:30)
**3,330 runs against a real model.**
We compare three configurations. A has no supervisor recovery, B does fixed retries on any error, and C
is the full package: typed recovery, guardrails and supervisor pullback. The core experiment is 50 invoices, four fault scenarios and three
seeds, with each run paired across A, B and C on the same invoice and the same fault. Ablations and a
checkpoint stress test bring the total to 3,330 runs, for about four and a half dollars of API spend.

### 7 · RQ1 results (1:00, ends 5:30)
**C lifts safe success from 66.5% to 98.2%, but one run in five needs a human reviewer.**
Our primary metric is safe success: the right record is saved and nothing unsafe is written. Two
numbers matter here. With a reviewer approving held records, C reaches 98.2%. With no human at all, C
commits a safe record directly in 472 of 600 runs, 78.7%. The 19.5-point gap is review work: 117 runs
held for a person, all over the $5,000 threshold. A and B hold nothing and reach 66.5%. On the same 600
paired runs C won 190 and B won none. This is the effect of the whole C package against B. The gain has
two sources. On inconsistent data, A and B get 0% and C gets 93%, because only C re-reads the source. On
timeouts, all three end with the right record, but A and B also save a duplicate in a third of runs, so
those aren't safe. Malformed JSON the model fixes by itself. In the experiments the reviewer is an oracle, so
98.2% assumes a perfect, instant human.

### 8 · RQ2 results (0:35, ends 6:05)
**The supervisor pulls back twice as fast, at half the cost.**
With persistent faults, among the runs that pulled back, the supervisor did so after 3 tool calls and the
agent after 6.9. Counting every server call and all tokens, the agent-triggered runs use 12.6 calls and
14.5k tokens, against 7.8 calls and 7.0k for the supervisor, and triple the worst-case latency.

### 9 · Attribution (0:35, ends 6:40)
**In our 2×2 ablation, guardrails account for the duplicates and recovery for the bad-data gain.** (Mixed code versions, so observational, not a clean causal split.)
The core comparison tells us the package works; it can't say which part does what, because C changes
recovery and guardrails at once. So we ran the 2×2, on different code versions, so treat it as
observational. Turning guardrails on removes all 51
duplicate writes, whatever the recovery. Typed recovery takes bad-data success from 0 to 84–93%, whatever
the guardrails.

### 10 · Real receipts (0:45, ends 7:25)
**On real receipts the effects hold, but recovery wins less often.**
Synthetic data is a fair criticism, so we repeated the comparison on 53 real scanned receipts from the
CORD dataset, with real OCR text and human labels. Both effects hold. On bad data, C recovers on 42% of
receipts against 4% for A and B, and the guardrails still block every duplicate. But 42% is much lower
than 93%: on real receipts the model often spots the bad total itself and quietly stops, before the
supervisor ever sees an error.

### 11 · Live demo (2:20, ends 9:45)
**A tool that never answers; watch the supervisor contain it.**
**[Switch to the terminal.]**
Picture an accounts-payable team using an agent to enter invoices. The task is to save this one invoice
correctly. Here a tool never answers, and the expected result is that the supervisor contains the
failure and hands it to a person, instead of looping or saving a wrong record. **[Type `make demo`.]**
- **[Timeouts appear]** The tool misses its one-second deadline. The supervisor retries with backoff:
  a quarter second, then half a second.
- **[NO_PROGRESS + pullback #1]** Three identical failures in a row is no progress, so the supervisor
  pulls back and cancels the attempt. The model didn't decide this; the supervisor did.
- **[Re-run, pullback #2, terminated]** It gets one clean re-run. The fault persists, so after a second
  pullback the run is terminated instead of looping.
- **[Review prompt]** And it lands in the human review queue. I'll approve it. **[Type `a`, Enter.]**
  That's the full path: detect, recover, give up safely, hand over to a person.

*If the API fails: run `make demo-mock` ("same supervisor, scripted model"). If that fails too, play the
backup clip and say "this is a recording from December 11".*

### 12 · Limitations (0:30, ends 10:15)
**What these results do not show.**
This is evidence for one constrained workflow, not general production reliability. One model; injected
faults, with the transient ones hitting only the first call; 50 synthetic invoices and a filtered 53 of
100 real receipts with an added header, run once each; and no direct test of the model's sampling noise.
The reviewer is an oracle. And when we forced a checkpoint conflict, the model refused to overwrite a
fresh read: the safe outcome, but not a successful one.

### 13 · Takeaways (0:20, ends 10:35)
**Type the failure, let a rule outside the model trigger the pullback, and guard the writes.**
Those are the three things I'd keep. The code and all results are on GitHub. Thank you; I'm happy to take
questions.

---

## Rehearsal checklist
- [ ] Two read-throughs with a timer. Mark any slide that overruns by 10 seconds or more and cut a sentence.
- [ ] One full run with the live demo, timed. Target: under 11 minutes.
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
