# 19 · Story Spinner (Ruby + ruby.wasm + a Markov-chain language model)

**Pick a style (fairy tales, Lewis Carroll, Jane Austen, G. K. Chesterton or Herman Melville), type the first few words, and a language model trained on ten public-domain books writes the rest, one word at a time. Tap any word to see the choices the model had, blend two authors, or paste a passage and let the five models guess who wrote it. The model is written from scratch in Ruby, and the same Ruby runs in your browser with ruby.wasm (Ruby compiled to WebAssembly).**

![Story Spinner demo](demo/demo.gif)

**📜 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/story-spinner)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/story-spinner-v1)

## The idea in plain English

A **Markov chain** writes the next word by looking only at the last few words. Read a book, count which words came after every run of three words (after "there was a": "little" so many times, "king" so many times, ...), and you can write new text by rolling a die weighted by those counts. That is a **4-gram language model**. It's the idea behind your phone's next-word suggestions, and a distant ancestor of today's chatbots, which look at thousands of words instead of three.

The catch: most runs of three words never appear in the books, and a plain count gives them zero chance. **Kneser-Ney smoothing** fixes that by taking a little probability from every word the books did have and handing it to a shorter context (the last two words, then the last one, then "how many different words does this word follow"). It's the method that held the record for this kind of model for years.

Train one model per author and you also get a classifier for free: the model that finds a passage least surprising is probably its author's.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/story-spinner](https://huggingface.co/spaces/imraghava/story-spinner). Ruby and the models (about 22 MB the first time) load in a few seconds. Choose a style, change the first words if you like, and press **Spin a story**; **Spin again** gives a different story. **Wildness** is the sampling temperature (low: safe and repetitive; high: stranger). **Blend with** mixes two authors' models. Words highlighted in yellow continue a 4-word run exactly as it appears in the books; dotted words are pairings the books never had. Tap a word to see the model's top five choices at that point. **Who wrote this?** scores any passage you paste; the ten passage buttons are held-out paragraphs the models never trained on. Nothing you type leaves your browser.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). After the first visit it works offline, Ruby included. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/story-spinner-v1).

**On your computer** (Ruby 3.3+ and Node 20+):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/19-story-spinner
npm ci                       # ruby.wasm (Ruby in WebAssembly) and Capacitor
scripts/test.sh --train      # get the books, train (about 3 minutes), run the 16 tests in Ruby and in ruby.wasm
python3 scripts/build_site.py && python3 -m http.server -d dist 8019   # then open http://localhost:8019
```

## How it works

All of it is plain Ruby with no gems ([`lib/story/`](lib/story)), so the same files run in native Ruby, in ruby.wasm under Node, and in the browser.

1. **Books → tokens** ([`text.rb`](lib/story/text.rb), [`corpus.rb`](lib/story/corpus.rb)). Ten Project Gutenberg texts as packaged in the NLTK data corpus (downloaded from GitHub with a checked SHA-256). Chapter headings and title lines are dropped; words, punctuation marks and paragraph breaks become tokens, and case is kept, so the model learns names and capitals. One shared vocabulary of 16,891 words (seen at least twice in training); rarer words become `<unk>`.
2. **Honest split.** Each book is cut into 20 runs of paragraphs: 16 for training, 2 for the dev set (used to choose the model) and 2 for the test set (scored once, at the end). Whole runs are held out, so a test sentence never has its neighbours in training.
3. **The model** ([`kneser_ney.rb`](lib/story/kneser_ney.rb)): interpolated **modified Kneser-Ney** (three discounts per order, estimated from the counts of counts), one model per style. Raw counts at the top order, continuation counts ("how many different words came just before") below it.
4. **Choosing the size on dev.** Orders 2 to 5, and pruning n-grams seen fewer than 1, 2 or 3 times at orders 3 and up (their probability goes to the shorter context, so every level stays a proper distribution). The rule, fixed before training: the lowest mean dev perplexity among settings whose five models fit in **8 MB**, because the page has to download them. Winner: **order 4, pruning counts below 2** (3.78 MB). The unpruned order 5 is 2.5% better on dev but 45 MB.
5. **Writing** ([`spinner.rb`](lib/story/spinner.rb)): score the words seen after the last three, two and one words (the 150 most common after the last word), keep the 40 most likely, sharpen or flatten them with the temperature and sample. Blending two styles mixes their probabilities. Each word records how much of its context the books had and the top five alternatives, which is what the page shows.
6. **Who wrote this?** Score the passage under each style's model; Bayes' rule with equal priors turns the five likelihoods into chances.

**Ruby in the browser.** The page runs ruby.wasm (Ruby 3.4, 16 MB, from its npm package, no CDN) in a Web Worker, loads the seven Ruby files, and passes the trained models in as a Marshal dump. Ruby returns JSON and JavaScript only draws it. Stories are written six tokens at a time, so the text appears as it's generated; a 100-word story takes well under a second in Chromium.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by [`train/train.rb`](train/train.rb). CI re-trains from scratch and checks the numbers match.

**Next-word prediction on the held-out test text.** Perplexity: how many words the model is effectively choosing between at each step (lower is better).

| Style | Word frequency only (add-one unigram) | Textbook bigram (add-one) | **Kneser-Ney 4-gram (shipped)** |
|---|---|---|---|
| Fairy tales | 497.8 | 2,855.0 | **144.8** |
| Lewis Carroll | 469.7 | 3,165.6 | **118.3** |
| Jane Austen | 449.2 | 1,206.4 | **114.1** |
| G. K. Chesterton | 524.0 | 1,948.3 | **182.7** |
| Herman Melville | 532.2 | 2,230.8 | **220.9** |
| **Mean** | 494.6 | 2,281.2 | **156.2** |

The add-one bigram is *worse* than plain word frequency: with a 16,891-word vocabulary, adding one to every unseen pair hands most of the probability to pairs that never happen. That is the textbook reason smoothing methods like Kneser-Ney exist.

**Who wrote this?** Non-overlapping passages from the test runs; accuracy is the mean over the five styles.

| Passage length | Passages | **Kneser-Ney models** | Word counts only (unigram) | Guessing |
|---|---|---|---|---|
| 100 tokens | 1,035 | **92.2%** | 90.6% | 20.0% |
| 25 tokens | 4,181 | **82.8%** | 80.2% | 20.0% |

**Does it copy the books?** Share of 8-token runs in generated stories (40 per style, 80 tokens each) that appear word for word in that style's training text.

| | Generated, wildness 0.8 | Generated, wildness 1.0 | Real held-out text by the same authors |
|---|---|---|---|
| Mean over styles | 1.3% | 0.4% | 0.3% |

- The 4-gram model cuts perplexity to about a third of word frequency alone (156 vs 495), on text it never saw.
- Word counts alone already identify the author well; word order adds 1.6 points on long passages and 2.6 on short ones. The hardest style is fairy tales (76% on 100-token passages): two authors, simple vocabulary.
- At the default wildness it reuses a few more stock phrases than real writing does (1.3% vs 0.3% of 8-word runs); the fairy-tale model, trained on the least text, copies most (see RESULTS.md).

## Honest limitations

- **Three words of memory.** Grammar holds for a few words at a time; there is no plot, and sentences drift. This is a 1990s-style language model on purpose: small, explainable, and fast enough for Ruby in a browser.
- **Pruned to fit.** The shipped models drop n-grams seen once at orders 3 and up; on the test set they are 2.6% worse than the unpruned 5-gram (156.2 vs 152.2), which was 45 MB.
- **Candidates are capped** for speed: each step scores words seen after the last two or three words plus the 150 most common after the last word, then keeps the top 40. Words outside that set can't be written, though the model would give them a little probability.
- **Small, old, unbalanced data.** About 840,000 training tokens across five styles; Carroll has only 27,527. "Fairy tales" mixes two authors. The test set is the same books' held-out paragraphs, so "Who wrote this?" is easier than telling apart new books by these authors would be.
- **Speed and size.** The first visit downloads about 22 MB (Ruby itself and the models), cached after that.

## How it's built

```
lib/story/             the app in plain Ruby (no gems): runs in native Ruby, in ruby.wasm under Node, and in the browser
├── text.rb            Gutenberg cleanup, tokenizer, detokenizer (spacing and quote marks)
├── vocab.rb           the shared vocabulary
├── kneser_ney.rb      modified Kneser-Ney n-gram model with pruning; the add-one baselines
├── corpus.rb          the five styles and the train / dev / test split
├── spinner.rb         sampling with temperature, blending, word-by-word sessions, author scoring
├── json.rb            a tiny JSON writer (ruby.wasm has no stdlib)
└── app.rb             what the page calls
train/train.rb         trains, chooses on dev, tests once, writes reports/ and build/models.bin
tests/run_tests.rb     16 tests (distributions sum to 1, hand-checked formula, split, sampling, blending, the page API)
web/                   page, Web Worker, styles, PWA manifest, service worker, icons
scripts/               ruby.mjs (run Ruby files with ruby.wasm in Node), data download, build, browser check, results check, icons
```

**CI.** GitHub Actions ([`story-spinner.yml`](../.github/workflows/story-spinner.yml)) runs the tests in native Ruby and in ruby.wasm, downloads the books, re-trains and checks the results match the committed ones, builds the site, opens it in Chromium (stories, a blend, the "why this word" panel, the ten held-out passages, How it works), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**Ruby 3.4 (no gems) · ruby.wasm (WebAssembly) · Web Worker · n-gram language model · modified Kneser-Ney smoothing · perplexity · temperature sampling · mixture models · author attribution (Bayes' rule) · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I wrote a 4-gram Kneser-Ney language model from scratch in Ruby, trained one per author on public-domain books and ran it in the browser with ruby.wasm; on held-out text it cuts perplexity from 495 (word frequency) to 156, the same models name the author of 100-token passages 92% of the time, and I measured how often it copies the books (1.3% of 8-word runs vs 0.3% for real text).
