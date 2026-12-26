module Story
  # The five styles and their public-domain books (Project Gutenberg texts, as packaged in the NLTK data
  # "gutenberg" corpus).
  STYLES = [
    { id: "fairy", name: "Fairy tales", by: "Sara Cone Bryant and Thornton W. Burgess",
      books: %w[bryant-stories burgess-busterbrown], opening: "Once upon a time" },
    { id: "carroll", name: "Lewis Carroll", by: "Alice's Adventures in Wonderland",
      books: %w[carroll-alice], opening: "Alice was" },
    { id: "austen", name: "Jane Austen", by: "Emma, Persuasion, Sense and Sensibility",
      books: %w[austen-emma austen-persuasion austen-sense], opening: "It was a truth" },
    { id: "chesterton", name: "G. K. Chesterton", by: "The Ball and the Cross, The Innocence of Father Brown, The Man Who Was Thursday",
      books: %w[chesterton-ball chesterton-brown chesterton-thursday], opening: "Father Brown" },
    { id: "melville", name: "Herman Melville", by: "Moby Dick",
      books: %w[melville-moby_dick], opening: "Call me" },
  ].freeze

  # Each book is cut into 20 runs of paragraphs of about the same length. Runs 5 and 15 are the dev set (used to
  # choose the model), runs 9 and 19 the test set (scored once, at the end); the other 16 are for training. Whole
  # runs are held out, so no test sentence has its neighbours in the training text.
  BLOCKS = 20
  DEV_BLOCKS = [5, 15].freeze
  TEST_BLOCKS = [9, 19].freeze

  module Corpus
    module_function

    # {train: [tokens...], dev: [...], test: [...]} for one book: lists of token arrays, one per run.
    def split_book(raw)
      paras = Text.paragraphs(raw).map { |p| Text.tokenize(p) + [PARA] }
      total = paras.sum(&:size)
      runs = Array.new(BLOCKS) { [] }
      seen = 0
      paras.each do |toks|
        b = [(seen * BLOCKS / total), BLOCKS - 1].min
        runs[b].concat(toks)
        seen += toks.size
      end
      parts = { train: [], dev: [], test: [] }
      runs.each_with_index do |toks, i|
        part = DEV_BLOCKS.include?(i) ? :dev : (TEST_BLOCKS.include?(i) ? :test : :train)
        parts[part] << toks unless toks.empty?
      end
      parts
    end

    # {style_id => {train:, dev:, test:}} with every book of the style.
    def load(dir)
      STYLES.to_h do |s|
        parts = { train: [], dev: [], test: [] }
        s[:books].each do |b|
          sp = split_book(File.read(File.join(dir, "#{b}.txt"), encoding: "UTF-8"))
          sp.each { |k, v| parts[k].concat(v) }
        end
        [s[:id], parts]
      end
    end
  end
end
