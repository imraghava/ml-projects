module Story
  # The shared word list. Every style's model uses the same one, so their probabilities can be compared fairly
  # (the "Who wrote this?" check depends on that). Words seen fewer than min_count times become <unk>.
  class Vocab
    attr_reader :words

    def self.build(token_lists, min_count: 2)
      counts = Hash.new(0)
      token_lists.each { |toks| toks.each { |t| counts[t] += 1 } }
      keep = counts.select { |t, c| c >= min_count && t != UNK && t != PARA }.keys.sort_by { |t| [-counts[t], t] }
      new([UNK, PARA] + keep)
    end

    def initialize(words)
      raise ArgumentError, "vocabulary too big for 2-byte ids" if words.size > 65_535
      @words = words
      @index = {}
      words.each_with_index { |w, i| @index[w] = i }
    end

    def size = @words.size
    def unk = 0
    def para = 1
    def id(word) = @index.fetch(word, 0)
    def ids(tokens) = tokens.map { |t| @index.fetch(t, 0) }
    def word(id) = @words[id]
    def include?(word) = @index.key?(word)

    def marshal_dump = @words
    def marshal_load(words) = initialize(words)
  end
end
