# Story Spinner tests. Plain Ruby with a tiny test runner (ruby.wasm has no stdlib, so no minitest), so the same
# file runs in native Ruby and in ruby.wasm under Node:
#   ruby tests/run_tests.rb
#   node scripts/ruby.mjs tests/run_tests.rb
require_relative "../lib/story"

$tests = []
def test(name, &blk) = $tests << [name, blk]

class AssertionFailed < StandardError; end

def check(cond, msg = "check failed") = (raise AssertionFailed, msg unless cond)
def near(a, b, tol, msg = nil) = check((a - b).abs <= tol, msg || "#{a} is not within #{tol} of #{b}")

FAIRY = <<~TXT
  [A Tiny Book by Nobody 2026]

  CHAPTER I.

  Once upon a time there was a little red hen. The little red hen found a grain of wheat.

  "Who will plant this wheat?" said the little red hen. "Not I," said the duck. "Not I," said the cat.

  "Then I will," said the little red hen. And she did.
TXT

SEA = <<~TXT
  The whale rose from the sea, and the men in the boat cried out. The captain stood at the bow with his harpoon.

  Call me a sailor, for the sea is my home. The ship sailed on into the grey morning, and the whale was gone.
TXT

def tiny_spinner(order: 3, min_count: 1)
  fairy = Story::Text.book_tokens(FAIRY)
  sea = Story::Text.book_tokens(SEA)
  vocab = Story::Vocab.build([fairy, sea], min_count: 1)
  models = { "fairy" => fairy, "sea" => sea }.transform_values do |t|
    Story::KneserNey.new(order: order, vocab_size: vocab.size, min_count: min_count).train([vocab.ids(t)])
  end
  [Story::Spinner.new(vocab, models), vocab, models]
end

test "tokenizer keeps words, apostrophes, hyphens and punctuation apart" do
  t = Story::Text.tokenize("\u201CDon't go,\u201D said the March-Hare -- quietly.")
  check t == ['"', "Don't", "go", ",", '"', "said", "the", "March-Hare", "--", "quietly", "."], t.inspect
end

test "paragraphs drop the title line, chapter headings and all-caps lines" do
  ps = Story::Text.paragraphs(FAIRY + "\nTHE END\n")
  check ps.size == 3, ps.inspect
  check ps[0].start_with?("Once upon a time")
end

test "detokenize puts spaces back the way books print them" do
  toks = Story::Text.tokenize('"Not I," said the duck. "Then I will!" (She did.)')
  check Story::Text.detokenize(toks) == '"Not I," said the duck. "Then I will!" (She did.)', Story::Text.detokenize(toks)
  check Story::Text.detokenize(%w[a b] + [Story::PARA] + %w[c .]) == "a b\n\nc."
end

test "vocabulary: rare words become <unk>, ids are stable" do
  v = Story::Vocab.build([%w[a a b c c c]], min_count: 2)
  check v.words == ["<unk>", "<p>", "c", "a"], v.words.inspect
  check v.ids(%w[c b a zebra]) == [2, 0, 3, 0]
  check Marshal.load(Marshal.dump(v)).ids(%w[a]) == [3]
end

test "Kneser-Ney gives a proper distribution for every context, order and pruning" do
  [1, 2, 3, 4].each do |order|
    [1, 2].each do |mc|
      _, vocab, models = tiny_spinner(order: order, min_count: mc)
      m = models["fairy"]
      ["", "the little", "said the", "Not I ,", "zebra whale"].each do |h|
        hist = vocab.ids(h.split)
        total = (0...vocab.size).sum { |w| m.prob(w, hist) }
        near total, 1.0, 1e-9, "order #{order} min_count #{mc} context #{h.inspect}: sums to #{total}"
        check (0...vocab.size).all? { |w| m.prob(w, hist).positive? }, "a zero probability"
      end
    end
  end
end

test "Kneser-Ney unigram level matches the formula by hand" do
  vocab = Story::Vocab.new(["<unk>", "<p>", "a", "b"])
  m = Story::KneserNey.new(order: 2, vocab_size: 4).train([[2, 3, 2, 2]])
  # bigrams (with one <p> of padding): <p> a, a b, b a, a a -> continuation counts: a: 3 (after <p>, b, a), b: 1
  d = m.discounts[1]
  e = m.tables[1][""]
  check e[0] == 4, e.inspect
  near m.prob_from([nil, e, nil], 3), (1 - d[0] + e[1] * 0.25) / 4, 1e-12
  near m.prob_from([nil, e, nil], 0), e[1] * 0.25 / 4, 1e-12
end

test "longer contexts predict the books better than add-one baselines" do
  fairy = Story::Text.book_tokens(FAIRY * 3)
  vocab = Story::Vocab.build([fairy], min_count: 1)
  ids = vocab.ids(fairy)
  kn = Story::KneserNey.new(order: 3, vocab_size: vocab.size).train([ids])
  uni = Story::AddOne.new(order: 1, vocab_size: vocab.size).train([ids])
  bi = Story::AddOne.new(order: 2, vocab_size: vocab.size).train([ids])
  pk, pu, pb = [kn, uni, bi].map { |m| Story.perplexity(m.log_probs(ids)) }
  check pk < pb && pk < pu, "kn #{pk} bigram #{pb} unigram #{pu}"
  [1, 2].each do |o|
    m = Story::AddOne.new(order: o, vocab_size: vocab.size).train([ids])
    hist = o == 1 ? [] : [vocab.id("little")]
    total = (0...vocab.size).sum { |w| Math.exp(m.log_probs(hist + [w]).last) }
    near total, 1.0, 1e-9
  end
end

test "pruning keeps the model a distribution and makes it smaller" do
  _, vocab, full = tiny_spinner(order: 4, min_count: 1)
  _, _, pruned = tiny_spinner(order: 4, min_count: 2)
  check pruned["fairy"].size < full["fairy"].size
  hist = vocab.ids(%w[said the little])
  near (0...vocab.size).sum { |w| pruned["fairy"].prob(w, hist) }, 1.0, 1e-9
end

test "the corpus split holds out whole runs and loses nothing" do
  book = (1..200).map { |i| "Paragraph number #{i} has a few words in it." }.join("\n\n")
  parts = Story::Corpus.split_book(book)
  check parts[:train].size == 16 && parts[:dev].size == 2 && parts[:test].size == 2, parts.transform_values(&:size).inspect
  all = (parts[:train] + parts[:dev] + parts[:test]).sum(&:size)
  check all == Story::Text.book_tokens(book).size
  check parts[:test].last.join(" ").include?("200"), "the last run is a test run"
end

test "spinning: same seed same story, other seed other story, never <unk>" do
  sp, = tiny_spinner
  a = sp.spin("Once upon a time", style: "fairy", length: 30, seed: 7)
  b = sp.spin("Once upon a time", style: "fairy", length: 30, seed: 7)
  c = sp.spin("Once upon a time", style: "fairy", length: 30, seed: 8)
  words = ->(r) { r[:tokens].map { |t| t[:word] } }
  check words.(a) == words.(b)
  check words.(a) != words.(c)
  check words.(a).size >= 30 && words.(a).size <= 70
  check !words.(a).include?(Story::UNK)
  a[:tokens].each do |t|
    near t[:alts].sum { |_, q| q }, 1.0, 1.0 - 1e-9 # top-5 shares are at most 1
    check t[:matched].between?(0, 2)
  end
end

test "a cold temperature picks the top word, a hot one wanders" do
  sp, = tiny_spinner
  cold = sp.spin("the little", style: "fairy", length: 40, temperature: 0.05, seed: 3)[:tokens]
  hot = sp.spin("the little", style: "fairy", length: 40, temperature: 1.5, seed: 3)[:tokens]
  check cold.count { |t| t[:rank] == 1 } >= cold.size - 1, cold.map { |t| t[:rank] }.inspect
  check hot.count { |t| t[:rank] > 1 } > cold.count { |t| t[:rank] > 1 }
end

test "blending: weight 1 is the style alone, weight 0 the other style" do
  sp, vocab = tiny_spinner
  hist = vocab.ids(%w[the])
  alone, = sp.next_words(hist, "fairy")
  same, = sp.next_words(hist, "fairy", blend: "sea", weight: 1.0)
  check alone == same
  other, = sp.next_words(hist, "sea")
  flipped, = sp.next_words(hist, "fairy", blend: "sea", weight: 0.0)
  check other.to_h.keys.all? { |w| flipped.to_h.key?(w) }
  check other.first(3).map(&:first) == flipped.first(3).map(&:first)
end

test "who wrote this: picks the right tiny book, posteriors add up to 1" do
  sp, = tiny_spinner
  best, s = sp.who_wrote(Story::Text.tokenize('"Not I," said the cat. The little red hen found a grain.'))
  check best == "fairy", s.inspect
  near s.values.sum { |v| v[:posterior] }, 1.0, 1e-9
  best, = sp.who_wrote(Story::Text.tokenize("The whale rose from the grey sea and the ship sailed on."))
  check best == "sea"
end

test "JSON writer escapes strings and writes numbers" do
  j = Story::JSONOut.dump(a: "say \"hi\"\n", b: [1, 2.5, nil, true], c: 1.0 / 3, d: { "x" => "\u00e9" })
  check j == '{"a":"say \"hi\"\n","b":[1,2.5,null,true],"c":0.333333,"d":{"x":"' + "\u00e9" + '"}}', j
end

test "the page API: load models, spin, who wrote" do
  sp, vocab, models = tiny_spinner
  styles = [{ id: "fairy", name: "Fairy", by: "x", opening: "Once" }, { id: "sea", name: "Sea", by: "y", opening: "Call me" }]
  info = Story::App.load_models(Marshal.dump({ styles: styles, vocab: vocab, models: models, config: { order: 3 } }))
  check info.include?('"name":"Fairy"'), info
  out = Story::App.spin(prompt: "Once upon a time", style: "fairy", blend: "sea", weight: 0.5, length: 20, seed: 2)
  check out.include?('"done":true') && out.include?('"text":"Once upon a time'), out[0, 200]
  check out.include?('"tokens":[{"s":')
  # writing a story a few words at a time gives the same story as writing it in one go
  whole = sp.spin("Once upon a time", style: "fairy", blend: "sea", weight: 0.5, length: 20, seed: 2)[:tokens].map { |t| t[:word] }
  Story::App.start_story(prompt: "Once upon a time", style: "fairy", blend: "sea", weight: 0.5, length: 20, seed: 2)
  parts = []
  loop do
    o = Story::App.continue_story(3)
    parts << o
    break if o.include?('"done":true')
  end
  check parts.size > 3
  check parts.last.include?(Story::JSONOut.dump(Story::Text.detokenize(Story::Text.tokenize("Once upon a time") + whole))), parts.last
  who = Story::App.who_wrote("The whale rose from the sea, and the men in the boat cried out.")
  check who.include?('"best":"sea"'), who
  check Story::App.who_wrote("too short").include?("error")
end

if File.exist?(File.join(__dir__, "..", "build", "models.bin"))
  test "the trained models: load, spin every style, and find held-out passages' authors" do
    info = Story::App.load_models(File.binread(File.join(__dir__, "..", "build", "models.bin")))
    check info.include?('"Jane Austen"')
    %w[fairy carroll austen chesterton melville].each do |id|
      out = Story::App.spin(prompt: "The", style: id, length: 15, seed: 1)
      check out.include?('"tokens":[{"s":'), out[0, 200]
    end
    check Story::App.who_wrote("Mr. Knightley and Emma were walking at Hartfield, and Mrs. Weston said that Harriet " \
                               "was very fond of Mr. Elton, which Emma thought a great deal too much.").include?('"best":"austen"')
    check Story::App.who_wrote("The harpooneers stood in the boats while the white whale sounded and Ahab cried to " \
                               "Starbuck and Stubb to pull for the ship.").include?('"best":"melville"')
  end
end

failed = 0
$tests.each do |name, blk|
  begin
    blk.call
    puts "ok   #{name}"
  rescue StandardError => e
    failed += 1
    puts "FAIL #{name}: #{e.class}: #{e.message}"
    puts e.backtrace.first(3).map { |l| "     #{l}" }.join("\n")
  end
end
puts "#{$tests.size - failed}/#{$tests.size} tests passed"
exit(failed.zero? ? 0 : 1)
