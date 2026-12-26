# Trains Story Spinner's five style models, chooses the model size on the dev set, scores the test set once, and
# writes the results and the model file the web page loads.
#
#   ruby train/train.rb [data_dir] [reports_dir] [model_file]
#   defaults: data/gutenberg reports build/models.bin
#
# Everything is deterministic (fixed seeds, sorted keys), so a re-run gives the same numbers.
require_relative "../lib/story"
require "set"

DATA = ARGV[0] || "data/gutenberg"
REPORTS = ARGV[1] || "reports"
MODEL_FILE = ARGV[2] || "build/models.bin"
SIZE_BUDGET = 8_000_000 # bytes for all five models together: the page has to download them
ORDERS = [2, 3, 4, 5].freeze
MIN_COUNTS = [1, 2, 3].freeze
STORIES = 40
STORY_LEN = 80
TEMPERATURE = 0.8
COPY_N = 8
PASSAGE_LENS = [100, 25].freeze

def log(msg) = $stderr.puts("[#{Time.now.strftime('%H:%M:%S')}] #{msg}")
def r(x, d = 2) = x.round(d)

t_start = Time.now
corpus = Story::Corpus.load(DATA)
ids = Story::STYLES.map { |s| s[:id] }
vocab = Story::Vocab.build(corpus.values.flat_map { |v| v[:train] })
enc = corpus.transform_values { |v| v.transform_values { |runs| runs.map { |t| vocab.ids(t) } } }
sizes = corpus.transform_values { |v| v.transform_values { |runs| runs.sum(&:size) } }
log "vocab #{vocab.size}; tokens #{sizes}"

def ppl(model, runs) = Story.perplexity(runs.flat_map { |ids| model.log_probs(ids) })

# 1. Baselines: add-one unigram and bigram.
baselines = {}
[1, 2].each do |o|
  ms = ids.to_h { |id| [id, Story::AddOne.new(order: o, vocab_size: vocab.size).train(enc[id][:train])] }
  baselines[o] = ms
end

# 2. Choose order and pruning on the dev set, within the size budget.
grid = []
trained = {}
ORDERS.each do |o|
  MIN_COUNTS.each do |mc|
    next if o < 3 && mc > 1 # pruning only applies at orders 3 and up
    ms = ids.to_h { |id| [id, Story::KneserNey.new(order: o, vocab_size: vocab.size, min_count: mc).train(enc[id][:train])] }
    dev = ids.to_h { |id| [id, ppl(ms[id], enc[id][:dev])] }
    bytes = Marshal.dump(ms).bytesize
    # (Marshal's byte count can wobble by a few bytes between runs, as Ruby may share identical strings, so the
    # results keep megabytes to two decimals.)
    grid << { order: o, min_count: mc, dev: dev.transform_values { |x| r(x, 1) }, mean_dev: r(dev.values.sum / dev.size, 2),
              mb: r(bytes / 1e6, 2), fits: bytes <= SIZE_BUDGET }
    trained[[o, mc]] = ms
    log "order #{o} min_count #{mc}: mean dev perplexity #{grid.last[:mean_dev]}, #{grid.last[:mb]} MB"
  end
end
best = grid.select { |g| g[:fits] }.min_by { |g| [g[:mean_dev], g[:mb]] }
unpruned_best = grid.select { |g| g[:min_count] == 1 }.min_by { |g| g[:mean_dev] }
models = trained[[best[:order], best[:min_count]]]
(trained.keys - [[best[:order], best[:min_count]], [unpruned_best[:order], 1]]).each { |k| trained.delete(k) }
log "chose order #{best[:order]}, min_count #{best[:min_count]}"

# 3. Test perplexity, scored once.
test = ids.to_h do |id|
  [id, {
    tokens: sizes[id][:test],
    unk_rate: r(enc[id][:test].flatten.count(vocab.unk).fdiv(sizes[id][:test]) * 100, 2),
    unigram: r(ppl(baselines[1][id], enc[id][:test]), 1),
    bigram_add_one: r(ppl(baselines[2][id], enc[id][:test]), 1),
    model: r(ppl(models[id], enc[id][:test]), 1),
    unpruned: r(ppl(trained[[unpruned_best[:order], 1]][id], enc[id][:test]), 1),
  }]
end
mean = ->(k) { r(test.values.sum { |v| v[k] } / test.size, 1) }
log "test perplexity #{test.transform_values { |v| v[:model] }}"

# 4. Who wrote this? Non-overlapping passages from each style's test runs.
spinner = Story::Spinner.new(vocab, models)
uni_spinner = Story::Spinner.new(vocab, baselines[1])
attrib = {}
PASSAGE_LENS.each do |len|
  per = {}
  confusion = ids.to_h { |a| [a, ids.to_h { |b| [b, 0] }] }
  ids.each do |id|
    passages = corpus[id][:test].flat_map { |toks| toks.each_slice(len).select { |s| s.size == len } }
    right = 0
    right_uni = 0
    passages.each do |toks|
      guess, = spinner.who_wrote(toks)
      confusion[id][guess] += 1
      right += 1 if guess == id
      ll = uni_spinner.score(toks)
      right_uni += 1 if ll.max_by { |_, v| v[:log_lik] }[0] == id
    end
    per[id] = { passages: passages.size, model: r(right.fdiv(passages.size) * 100, 1), unigram: r(right_uni.fdiv(passages.size) * 100, 1) }
  end
  attrib[len] = { per_style: per, model: r(per.values.sum { |v| v[:model] } / per.size, 1),
                  unigram: r(per.values.sum { |v| v[:unigram] } / per.size, 1), chance: r(100.0 / ids.size, 1),
                  passages: per.values.sum { |v| v[:passages] }, confusion: confusion }
  log "who wrote #{len}-token passages: model #{attrib[len][:model]}% vs unigram #{attrib[len][:unigram]}%"
end

# 5. Does it copy? Share of 8-token runs in generated stories that appear word for word in the training books,
# next to the same share for the held-out test text (people reuse phrases too).
copy = {}
ids.each do |id|
  train_grams = Set.new
  enc[id][:train].each { |s| (0..s.size - COPY_N).each { |i| train_grams << s[i, COPY_N].pack("n*") } }
  share = lambda do |seqs|
    tot = hit = 0
    seqs.each do |s|
      (0..s.size - COPY_N).each do |i|
        tot += 1
        hit += 1 if train_grams.include?(s[i, COPY_N].pack("n*"))
      end
    end
    tot.zero? ? 0.0 : hit.fdiv(tot) * 100
  end
  style = Story::STYLES.find { |s| s[:id] == id }
  t0 = Time.now
  stories = (1..STORIES).map do |seed|
    out = spinner.spin(style[:opening], style: id, length: STORY_LEN, temperature: TEMPERATURE, seed: seed)
    vocab.ids(out[:tokens].map { |t| t[:word] })
  end
  secs = (Time.now - t0) / STORIES
  hot = (1..STORIES).map do |seed|
    out = spinner.spin(style[:opening], style: id, length: STORY_LEN, temperature: 1.0, seed: seed)
    vocab.ids(out[:tokens].map { |t| t[:word] })
  end
  copy[id] = { generated: r(share.(stories), 1), generated_t1: r(share.(hot), 1), test_text: r(share.(enc[id][:test]), 1),
               seconds_per_story: r(secs, 3) }
  log "copy #{id}: #{copy[id]}"
end

# 6. Held-out passages for the page's "Who wrote this?" buttons: the first two test paragraphs of 40-90 tokens.
samples = ids.flat_map do |id|
  corpus[id][:test].flat_map { |toks| toks.slice_after(Story::PARA).to_a }
                   .select { |p| p.size.between?(41, 91) && p.count('"') < 3 }
                   .first(2).map { |p| { style: id, text: Story::Text.detokenize(p) } }
end

# 7. Example stories (seed 1) for the README.
examples = ids.to_h do |id|
  style = Story::STYLES.find { |s| s[:id] == id }
  out = spinner.spin(style[:opening], style: id, length: 50, temperature: TEMPERATURE, seed: 1)
  [id, Story::Text.detokenize(out[:prompt] + out[:tokens].map { |t| t[:word] })]
end

results = {
  data: { styles: Story::STYLES.map { |s| s.slice(:id, :name, :by, :books) }, tokens: sizes, vocab: vocab.size,
          split: "each book cut into #{Story::BLOCKS} runs: runs #{Story::DEV_BLOCKS.join(' and ')} dev, #{Story::TEST_BLOCKS.join(' and ')} test, the rest training" },
  selection: { size_budget_bytes: SIZE_BUDGET, grid: grid, chosen: best.slice(:order, :min_count, :mean_dev, :mb),
               best_unpruned: unpruned_best.slice(:order, :min_count, :mean_dev, :mb) },
  test: { per_style: test, mean: { unigram: mean.(:unigram), bigram_add_one: mean.(:bigram_add_one), model: mean.(:model), unpruned: mean.(:unpruned) } },
  who_wrote: attrib.transform_keys(&:to_s),
  copying: { n: COPY_N, stories: STORIES, length: STORY_LEN, temperature: TEMPERATURE, per_style: copy,
             mean_generated: r(copy.values.sum { |v| v[:generated] } / copy.size, 1),
             mean_generated_t1: r(copy.values.sum { |v| v[:generated_t1] } / copy.size, 1),
             mean_test_text: r(copy.values.sum { |v| v[:test_text] } / copy.size, 1) },
  samples: samples,
  examples: examples,
}

Dir.mkdir(REPORTS) unless Dir.exist?(REPORTS)
File.write(File.join(REPORTS, "results.json"), Story::JSONOut.dump(results) + "\n")

names = Story::STYLES.to_h { |s| [s[:id], s[:name]] }
md = +"# Story Spinner: results\n\nWritten by `train/train.rb`; every number below comes from that run.\n\n"
md << "## Data\n\n#{results[:data][:split]}. Shared vocabulary: #{vocab.size} words (seen at least twice in training).\n\n"
md << "| Style | Books | Train tokens | Dev tokens | Test tokens |\n|---|---|---|---|---|\n"
Story::STYLES.each { |s| md << "| #{s[:name]} | #{s[:by]} | #{sizes[s[:id]][:train]} | #{sizes[s[:id]][:dev]} | #{sizes[s[:id]][:test]} |\n" }
md << "\n## Choosing the model (dev set only)\n\nBudget: #{SIZE_BUDGET / 1_000_000} MB for all five models. Mean dev perplexity over the five styles (lower is better).\n\n"
md << "| Order | Prune counts below | Mean dev perplexity | Size (MB) | Fits |\n|---|---|---|---|---|\n"
grid.each { |g| md << "| #{g[:order]} | #{g[:min_count]} | #{g[:mean_dev]} | #{g[:mb]} | #{g[:fits] ? 'yes' : 'no'} |\n" }
md << "\nChosen: order #{best[:order]}, pruning counts below #{best[:min_count]} at orders 3 and up.\n\n"
md << "## Test perplexity (scored once)\n\n| Style | Unigram (add-one) | Bigram (add-one) | **Kneser-Ney, chosen** | Unpruned order #{unpruned_best[:order]} (reference) | Unknown words |\n|---|---|---|---|---|---|\n"
ids.each { |id| t = test[id]; md << "| #{names[id]} | #{t[:unigram]} | #{t[:bigram_add_one]} | **#{t[:model]}** | #{t[:unpruned]} | #{t[:unk_rate]}% |\n" }
m = results[:test][:mean]
md << "| **Mean** | #{m[:unigram]} | #{m[:bigram_add_one]} | **#{m[:model]}** | #{m[:unpruned]} | |\n"
md << "\n## Who wrote this? (test passages)\n\n| Passage length | Passages | **Kneser-Ney** | Unigram (bag of words) | Chance |\n|---|---|---|---|---|\n"
attrib.each { |len, a| md << "| #{len} tokens | #{a[:passages]} | **#{a[:model]}%** | #{a[:unigram]}% | #{a[:chance]}% |\n" }
md << "\nAccuracy is the mean over the five styles (each style counts the same).\n\n| Style | Passages (100 tokens) | Kneser-Ney | Unigram |\n|---|---|---|---|\n"
attrib[100][:per_style].each { |id, v| md << "| #{names[id]} | #{v[:passages]} | #{v[:model]}% | #{v[:unigram]}% |\n" }
md << "\n## Does it copy the books?\n\n#{STORIES} stories of #{STORY_LEN} tokens per style. Share of #{COPY_N}-token runs found word for word in that style's training text.\n\n"
md << "| Style | Stories, temperature #{TEMPERATURE} | Stories, temperature 1.0 | Held-out book text | Seconds per story (native Ruby) |\n|---|---|---|---|---|\n"
copy.each { |id, v| md << "| #{names[id]} | #{v[:generated]}% | #{v[:generated_t1]}% | #{v[:test_text]}% | #{v[:seconds_per_story]} |\n" }
c = results[:copying]
md << "| **Mean** | #{c[:mean_generated]}% | #{c[:mean_generated_t1]}% | #{c[:mean_test_text]}% | |\n"
md << "\n## Example stories (seed 1, temperature #{TEMPERATURE})\n\n"
examples.each { |id, txt| md << "**#{names[id]}:** #{txt.gsub("\n\n", ' / ')}\n\n" }
File.write(File.join(REPORTS, "RESULTS.md"), md)

dir = File.dirname(MODEL_FILE)
Dir.mkdir(dir) unless Dir.exist?(dir)
File.binwrite(MODEL_FILE, Marshal.dump({ styles: Story::STYLES, vocab: vocab, models: models,
                                         config: best.slice(:order, :min_count) }))
log "wrote #{REPORTS}/results.json, RESULTS.md and #{MODEL_FILE} (#{File.size(MODEL_FILE)} bytes) in #{(Time.now - t_start).round}s"
