# Local investigation agent and memory evaluation

[Project guide](projects.md) · [Memory research](memory-research.md) · [Recorded synthetic run](../web/src/memory-run.json)

## Choose the conversation boundary

**New chat** starts a blank conversation outside projects, from either the sidebar or the reply area. It clears the previous thread, attachments, draft and method. Opening the base URL also starts here. Standalone history is local to the preview analyst. A saved thread can be reopened or refreshed at `#new/<chat-id>`. An empty composer creates no chat record.

**New chat in project** starts another thread in the current project. Clicking the project name also opens its composer and library. **Use in new chat** on a saved project plan explicitly reuses that plan inside its project. File and plan references cannot cross into standalone chats. The pilot offers no move or merge action.

The separate `/api/chats/` route uses a private internal scope for the one preview analyst. It reuses the existing role checks, planning methods and directory adapter under `.local/projects/standalone/local/local-analyst/`. It is absent from the project list, cannot be selected through the project API and rejects project settings, file upload, retrieval, source pins and validation memory. A hosted version must derive the personal scope from a verified actor and enforce per-user isolation. The local preview has no hosted identity. All saved content is plaintext.

## Try the agent

1. Choose **New chat**. Check the composer first. **Rules** works offline. **GPT-6.1 Terra** bills the connected account when used. See [personal and visitor access](identity-and-access.md). Use Shift+Enter for new lines. For example, try this fictional mixed pack.

   ```text
   Is every capsule in this mixed pack decaffeinated?
   Product: Night Trio
   Market: UK
   Need: Only decaf capsules
   ```

2. Inspect the hypothesis, evidence check and hypothetical exclusion. Open **How this plan was prepared** to inspect the planner inputs. Switch back to Rules for a deterministic follow-up. The active connection determines billing for the next turn, even on a reopened chat.
3. For a project investigation, open the project, choose **Find context** and inspect the sources before attaching one. The selected live model receives the structured planning inputs, the method and any outstanding planner questions. Those inputs can include the original request, labelled assumptions and restrictions from pinned files and saved plans. The app excludes transcripts, raw attachments, other chats and evaluation labels from planning fields. Never put secrets in messages or files.

The planner keeps the original request, controls readiness and verifies the method against current grants. The [local agent](../assurance_lab/harness/application.py) proposes a hypothesis and counterexample as text. It picks a key from a [fixed list of evidence checks](../assurance_lab/commerce/domain/routing.py). Bootstrap injects those checks. The server supplies the actual check wording and copies stated constraints directly from the inputs. Only the chat stores the proposal. A proposed check cannot execute a tool, observe a live platform, change the plan, approve a fact or modify the client's policy.

In a first synthetic test the free-form model suggested an unprovided merchant. The revised check selector returned `bundle_contents`, asking for every item in the pack to be verified. Generated hypotheses and counterexamples can still be inaccurate. Review them before collecting evidence. The model has no live merchant or answer-engine connection.

## Synthetic memory study setup and controls

Rules and the recorded report work without a running model. For the separate synthetic memory comparison the [Ollama adapter](../assurance_lab/harness/adapters/ollama.py) expects an installed `gemma3:4b` at `127.0.0.1:11434`. It uses [structured outputs](https://docs.ollama.com/capabilities/structured-outputs) with server validation, a 4,096-token context setting, temperature zero, seed 17 and a 75-second socket timeout. It accepts one generation at a time per process. There is no model download, network fallback, API key or external tool. A failed or malformed response leaves the turn unsaved. Shorten inputs over 3,100 UTF-8 bytes or switch to Rules.

GEPA is optional. The experiment uses [GEPA](https://github.com/gepa-ai/gepa) 0.1.4 with an explicit local reflection callable. Use the same Python environment for installation and the server.

```sh
uv pip install --python .venv/bin/python 'gepa==0.1.4'
make workspace PYTHON=.venv/bin/python
```

For a headless run choose one mode. The model and GEPA modes below require local Ollama. The separate [OpenAI study](openai-memory-study.md) uses an explicit CLI command. Redirect the JSON report to a file to retain it. Optimisation logs go to standard error.

```sh
.venv/bin/python -B -m assurance_lab --memory rules
.venv/bin/python -B -m assurance_lab --memory model
.venv/bin/python -B -m assurance_lab --memory gepa
```

## Controlled memory evaluation

Open [Evaluations → Which memories support the answer?](http://127.0.0.1:8765/#lab/memory). Switch between the [two OpenAI recordings](openai-memory-study.md) and the earlier Gemma run. Expand **Run an offline comparison** for the local controls. Inspect the passages, decisions and selected instruction, then export the results before leaving. A run can take a few minutes and continues on the server if the view closes.

The question is whether a reader should use a retrieved passage to answer a specific question. The earlier `make check-memory` probe separately tests document discovery. This experiment freezes the first SQLite result for each question. The deterministic comparison accepts any hit. The selected model reads the question and passage and returns USE or SKIP. The third arm uses the policy retained by GEPA. The optimiser can change only that reading instruction.

Each split has its own fictional corpus. Four training examples supply reflection feedback. Four validation examples select a candidate. Eight different questions are scored after selection. Gold labels remain with the evaluator. Reader inputs contain only the question and top passage, and the reflector sees training feedback. The endpoint accepts only a mode, creates a temporary database and has no project store input. The optimiser uses Pareto selection, a two-proposal limit and a 32-metric-call stopping threshold. A separate guard limits reader calls to 52 and reflections to two. Identical instruction and question pairs share one response within a run.

### First run

The local model was Gemma 3 4B, Ollama ID `a2af6cc3eb7f`. Both proposals scored 2/4 on the training batch, tying the seed. Strict improvement was required. The seed remained the only retained policy and scored 3/4 on validation. The run used 20 optimisation evaluations, 24 distinct reader calls across the whole run and two reflections.

| Reader | Correct decisions | Unsupported uses | Missed supported evidence |
| --- | ---: | ---: | ---: |
| Accept the top hit | 4/8 | 4/4 | 0/4 |
| Gemma with seed instruction | 6/8 | 1/4 | 1/4 |
| GEPA selection, same seed | 6/8 | 1/4 | 1/4 |

Gemma used an availability statement to answer a price question and skipped evidence that a case fitting screens up to 15 inches could fit a 14-inch screen. The GEPA arm reused the unchanged seed's decisions. There is no independent replication or measured improvement from GEPA. These eight examples are diagnostic. They do not estimate merchant outcomes, answer accuracy or the quality of the interactive draft agent. Runtime, hardware or model changes may alter results.

**Follow-up proposed after the Gemma run.** Add independent numerical and unsupported-claim examples, freeze fresh holdouts before further prompt changes, and compare a stronger deterministic support rule under the same retrieval budget. Evaluate investigation drafts separately for preservation of constraints and invented suppliers. Keep policy release under human review.
