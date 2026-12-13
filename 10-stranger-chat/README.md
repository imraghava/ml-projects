# 10 · Stranger Chat (C# + ML.NET)

**Talk to a random stranger from anywhere in the world. Before any message reaches the other person, a machine-learning model built with ML.NET checks it and blocks insults, harassment and scams. Links, emails and phone numbers are hidden automatically.**

![Stranger Chat demo](demo/demo.gif)

**🤗 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/stranger-chat)**: open it in two windows, or send the link to a friend. · [Watch the full demo video (1:50)](demo/demo.mp4), recorded automatically by GitHub Actions with two real browsers. · [The model on Hugging Face](https://huggingface.co/imraghava/stranger-chat-safety-model)

## In plain English

1. Open the page, confirm you're 18 or older, and press **Start chatting**.
2. The server puts you in line and pairs you with the next person who arrives.
3. You chat live. You can see when the other person is typing.
4. Every message is checked by the ML model first. If it looks abusive or like a scam, **it is not sent**, and only you see why.
5. Emails, phone numbers and links are replaced with `[hidden]`, so strangers can't swap contact details or send phishing links.
6. Not enjoying it? **Next stranger** finds someone new, and **Report** ends the chat.

Nothing is stored. There are no accounts, no database and no chat history.

## Try it yourself (5 minutes)

You need the free [.NET 10 SDK](https://dotnet.microsoft.com/download).

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/10-stranger-chat
dotnet run --project src/StrangerChat
```

The first run trains the model from `data/messages.csv` (a minute or two), then saves it. Open **http://localhost:5000** in two browser windows (one normal, one private) and press **Start chatting** in both. You're now chatting with yourself.

Things to try:

| Type this | What happens |
|---|---|
| `hi! where are you from?` | Delivered instantly |
| `shut up you stupid idiot` | Blocked as abusive; the other person never sees it |
| `Congrats! You won a $1000 gift card, click here to claim your prize` | Blocked as spam |
| `my email is me@example.com` | Delivered as `my email is [hidden]` |
| Send 6 messages in 5 seconds | "You're sending messages too fast" |

### Chat with someone anywhere in the world

The app runs on your laptop. To let a friend in another city join, open a free, temporary tunnel with [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) (`winget install Cloudflare.cloudflared` on Windows, `brew install cloudflared` on Mac):

```bash
cloudflared tunnel --url http://localhost:5000
```

It prints a link like `https://some-random-words.trycloudflare.com`. Send it to your friend. Both of you open it and press Start. It works while your laptop and the tunnel are running, and anyone with the link can join, so share it only with people you choose.

On the same Wi-Fi you don't need a tunnel: run `dotnet run --project src/StrangerChat --urls http://0.0.0.0:5000` and open `http://<your-computer's-IP>:5000` on the other device.

### Try the model on its own

```bash
curl -X POST localhost:5000/api/check -H "content-type: application/json" -d '{"text":"shut up you stupid idiot"}'
# {"allowed":false,"label":"Abusive","risk":1,"scores":{...},"reason":"This looks hurtful or abusive, so it wasn't sent. Keep it friendly."}
```

### Tests and retraining

```bash
dotnet test StrangerChat.slnx                              # 32 tests, including two clients chatting in memory
dotnet run --project src/StrangerChat.Trainer              # compares settings, measures, saves the model + reports/
python data/prepare_data.py                                # rebuilds data/messages.csv from the five public sources
```

## Live on Hugging Face: the Python edition

Free Hugging Face Spaces run Python, so the live version at
[huggingface.co/spaces/imraghava/stranger-chat](https://huggingface.co/spaces/imraghava/stranger-chat)
is a Python edition of this app ([`hf-space/`](hf-space)):

- **Gradio** draws the page, and [`chat_core.py`](hf-space/chat_core.py) pairs strangers and delivers or blocks messages, mirroring the C# `ChatHub`.
- The ML runs in **[`StrangerChat.Scorer`](src/StrangerChat.Scorer/Program.cs)**, a small self-contained .NET program that loads the same trained ML.NET model and the same C# cleaning and privacy rules. Python sends it each message as one line of JSON and gets the verdict back.
- **CI proves they match:** the trainer writes the C# app's verdicts for 1,095 messages, and the Python edition must reproduce every label and risk exactly before anything is deployed.

Why not ONNX? ML.NET's ONNX converter can't export the text normalizer inside `FeaturizeText`. Rebuilding the pipeline from exportable parts would have changed the model, so the Space runs the real one instead.

Every push to `main` builds, trains, tests and then deploys the Space and [the model](https://huggingface.co/imraghava/stranger-chat-safety-model) from GitHub Actions, using the `HF_TOKEN` repository secret.

## How it works

```mermaid
flowchart LR
    A[Browser<br/>HTML + JavaScript] -- WebSocket --> B[ChatHub<br/>ASP.NET Core SignalR]
    B --> C[MatchMaker<br/>pairs two strangers]
    B --> D[Rate limit<br/>5 messages / 5 s]
    D --> E[Clean the text<br/>drop emoji, links,<br/>contact details]
    E --> F[ML.NET model<br/>Safe / Abusive / Spam]
    F -- risk below 0.73 --> G[Privacy rules<br/>hide emails, numbers, links]
    G --> H[Delivered to<br/>the stranger]
    F -- risk 0.73 or more --> I[Blocked<br/>only the sender is told why]
```

The server is one small ASP.NET Core app. [SignalR](https://learn.microsoft.com/aspnet/core/signalr/introduction) keeps a WebSocket open to each browser, so messages arrive instantly in both directions. `MatchMaker` keeps a first-come, first-served line and pairs people as they arrive. Everything lives in memory.

## The ML part

**The question the model answers:** is this message Safe, Abusive or Spam?

**Training data:** 52,091 short messages from five public, openly licensed datasets ([sources and licences](data/LICENSES.md)):

| Source | What it adds |
|---|---|
| Wikipedia talk-page comments (Jigsaw) | Personal attacks and insults, plus civil discussion |
| Tweets labelled for offensive language | Slang and swearing |
| Topical-Chat (Amazon) | 10,000 real, friendly chat messages |
| SMS Spam Collection | Classic text-message scams |
| YouTube Spam Collection | "Subscribe to my channel", "free followers" |

**The model** (`src/StrangerChat.Safety/ModelTrainer.cs`) is an ML.NET pipeline:

1. `FeaturizeText` turns each message into features: words, word pairs ("shut up") and 4-letter pieces ("idio"), which still match misspellings like "id1ot".
2. `LbfgsMaximumEntropy`, a multiclass logistic regression, learns one weight per feature. Rare labels get bigger weights, because spam is only 2% of the data.
3. The output is a probability for each label. **Risk** is the chance the message is not Safe.

**Choosing the trainer.** The trainer compares four settings on a separate validation set, never the test set:

| Setting | Balanced recall (validation) | Training time |
|---|---:|---:|
| SDCA, labels balanced | 65.8% | 21 s |
| SDCA, natural label mix | 58.8% | 18 s |
| **L-BFGS, labels balanced, light regularisation** (chosen) | **88.5%** | 29 s |
| L-BFGS, labels balanced, stronger regularisation | 87.9% | 14 s |

Training runs on a single thread, so the same data always produces exactly the same model and the same numbers.

**Choosing when to block.** Most real chat is friendly, so blocking needs strong evidence. The threshold isn't guessed: it's the lowest risk that blocks at most **2% of friendly messages** on the validation set. That came out at **0.73**, and it's saved next to the model.

## Results

Measured by GitHub Actions; full details in [`reports/RESULTS.md`](reports/RESULTS.md).

| Test set | Messages | Correct label | Harmful messages blocked | Friendly messages blocked by mistake |
|---|---:|---:|---:|---:|
| Held-out public data (never trained on) | 10,418 | **93.2%** | 83.6% | **1.9%** |
| Hand-written chat messages ([`data/chat_probe.csv`](data/chat_probe.csv)) | 95 | 86.3% | 73.3% | **0 of 50** |

On the hand-written chat messages, the model blocks **22 of 25 abusive messages** and **10 of 20 scams**. Checking one message takes **0.006 ms**.

**Honest limitations:**

- **Modern scams get through half the time:** fake jobs ("earn $500 a day from home"), crypto, parcel-delivery fees, account-suspension phishing. The spam data is from 2011–2015, and those scams use words it never saw. The fix is more recent spam examples, for example from the **Report** button.
- **Some veiled threats pass:** "I'll find you and beat you up" and "send nudes or leave" use no insulting words, and a word-based model needs those words. A transformer model would read the meaning; it's the natural next step.
- **Mild swearing can be flagged.** The tweet data treats swearing as offensive, so "damn, that's crazy" is close to the line.

## What testing taught me

1. **The first model caught only 18% of abuse.** ML.NET's SDCA trainer underfit this data. Rather than guess, I made the trainer compare four settings on a validation set; L-BFGS won by 23 points of balanced recall.
2. **The recorded demo blocked a friendly "hey! Toronto 🇨🇦 you?".** The accuracy scores hadn't shown it. Two causes: in the tweet data, emoji appear mostly in offensive tweets, so the model learned "emoji = abuse"; and "you" appears in almost half of all insults ("you idiot"), while the data had little real chat. The fixes: **one cleaning step shared by training and the live chat** (emoji, links and contact details removed before the model sees the text), 10,000 real chat messages from Topical-Chat, and a measured blocking threshold. Friendly chat messages blocked by mistake fell from 6% to 0%.
3. **Rules and ML each do what they're good at.** Spotting an email address is a job for a regular expression; deciding whether "you're a waste of oxygen" is an insult is a job for a model.

## Safety and privacy by design

- No accounts, no database and no chat history. Logs record the model's decisions, never the messages.
- An 18+ confirmation, a limit of 5 messages per 5 seconds and 500 characters per message, and **Next** and **Report** buttons.
- Messages are rendered with `textContent`, never as HTML, so nobody can inject code into the other person's page.

For a public launch I would add: HTTPS hosting (Azure App Service with Azure SignalR Service), human review of reports, bans by IP address, a CAPTCHA, and a stronger transformer model.

## Project structure

```
10-stranger-chat/
├── src/
│   ├── StrangerChat/                 # the web app: ASP.NET Core + SignalR
│   │   ├── Program.cs                #   startup, /chat hub, /api/check, /health
│   │   ├── Chat/ChatHub.cs           #   real-time chat: match, send, block, leave, report
│   │   ├── Chat/MatchMaker.cs        #   first-come, first-served pairing
│   │   ├── Chat/RateLimiter.cs       #   flood protection + online counter
│   │   └── wwwroot/                  #   the page: index.html, app.js, styles.css
│   ├── StrangerChat.Safety/          # the ML: ML.NET pipeline, cleaning, filter, privacy rules
│   ├── StrangerChat.Trainer/         # trains, compares settings, measures, writes reports/
│   └── StrangerChat.Scorer/          # bridge: the same model and rules over stdin/stdout, for Python
├── hf-space/                         # the Python/Gradio edition deployed to Hugging Face, with tests
├── tests/StrangerChat.Tests/         # 32 xUnit tests, including two clients chatting in memory
├── data/                             # messages.csv (training), chat_probe.csv (evaluation), prepare_data.py
├── reports/                          # RESULTS.md + metrics.json, written by the trainer in CI
└── demo/                             # Playwright recording script, video script, demo.mp4 / demo.gif
```

## Tech

**C# · .NET 10 · ASP.NET Core · SignalR (WebSockets) · ML.NET 6 (FeaturizeText, L-BFGS multiclass logistic regression) · xUnit · Python · Gradio · Hugging Face Spaces · GitHub Actions · Playwright · HTML/CSS/JavaScript**

**In one sentence, for interviews:** I built a real-time stranger chat in ASP.NET Core SignalR with an ML.NET text classifier that blocks abusive and spam messages before delivery, chose the trainer and blocking threshold on a validation set, and found and fixed a shortcut the model learned from emoji by testing it on a real two-browser recording.
