# 25 · Middle Ground (Python + Gradio + an open LLM)

**Two sides, one calm look.** People share a disagreement told from both sides, readers say which way they lean, and an open AI model writes a kind *middle-ground read* instead of a verdict. Privacy and safety come first. Every story is scrubbed of names and contact details. Stories about crisis or harm are kept back, and the teller sees help lines instead. A moderator reads every story before it goes live. Made for the [MidwayThoughts](https://midwaythoughts.com) blog.

**⚖️ [Open it on Hugging Face](https://huggingface.co/spaces/imraghava/middle-ground)**

## The idea in plain English

Arguments usually get one side told and a crowd shouting "right" or "wrong". Middle Ground changes three things:

1. **Both sides, written fairly.** The teller has to write the other person's view too, as fairly as they can. Doing that is often where the clarity starts.
2. **Leaning, not judging.** Readers pick *I lean toward the teller*, *I see both sides* or *I lean toward the other person*, and then see how other readers leaned.
3. **A calm read, not a verdict.** An open model (Qwen2.5-7B-Instruct) writes four short parts: what each person may be feeling, where they already agree, and one small step either could take. A checker throws away any read that names a winner, labels someone ("narcissist", "toxic") or misses a part, and uses a plain template instead. It's a reflection, not therapy, and the page says so.

## Privacy and safety

| Risk | What the app does |
|---|---|
| Someone gets identified | [`redact.py`](middle_ground/redact.py) removes emails, phone numbers, links, handles, street addresses, long numbers and capitalised names before anything is stored; the teller previews exactly what readers will see; a moderator can edit before it goes live |
| A story is about someone being hurt, or about self-harm | [`safety.py`](middle_ground/safety.py) keeps it back from voting and shows help-line information (988, the National Domestic Violence Hotline, findahelpline.com, emergency numbers) |
| Spam, slurs, one-liners | slurs refused, minimum lengths, three stories an hour per connection, adults-only checkbox |
| Anything unsafe gets published | nothing goes live without a moderator (signed in with Hugging Face) choosing **Let it go live** |
| Data lost or exposed | an append-only log, copied every 5 minutes to a **private** Hugging Face dataset and read back on restart; no names, emails or accounts of tellers are kept |
| The AI takes sides or labels people | the prompt forbids it, and [`perspective.py`](middle_ground/perspective.py) checks every read and falls back to a template |

The page has a plain-language **Privacy and care** tab. It isn't a lawyer-reviewed policy, so have one reviewed before you promote the page widely.

## Try it yourself

```bash
cd ml-projects/25-middle-ground
pip install "gradio==6.33.0" huggingface_hub pytest playwright
python -m pytest -q                                  # 14 tests
MG_LOCAL_ADMIN=1 MG_DATA=/tmp/mg python app.py      # http://127.0.0.1:7860 (no AI token: template reads)
python scripts/smoke_app.py http://127.0.0.1:7860/ --admin
```

With `HF_TOKEN` set, reads come from Qwen2.5-7B-Instruct through Hugging Face's inference router. Without it, the template is used.

## Honest limitations

- **The scrub is cautious, not perfect.** It can miss a lowercase name or a nickname, and it can blank a capitalised word that isn't a name. That's why there's a preview and a moderator.
- **The safety screen is a phrase list.** It is predictable and testable, but it can miss a story told in other words. The moderator is the real gate.
- **Leans are per browser,** not per person. Someone determined could lean twice from two browsers.
- **The four example stories are invented** by the editors and labelled as examples.
- **The Space needs its own narrow token** (`MG_HF_TOKEN` in the GitHub repository's secrets: a fine-grained token with write access only to `imraghava/middle-ground-data`, plus inference). Without it the Space still runs, but with template reads, and stories last only until the Space restarts. The deployment token is never given to the Space.

## Tech

**Python · Gradio 6 · Hugging Face Spaces + OAuth · CommitScheduler (private dataset) · Qwen2.5-7B-Instruct via Hugging Face Inference · rule-based PII scrub · safety screen · pytest · Playwright · GitHub Actions**
