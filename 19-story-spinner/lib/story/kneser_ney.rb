module Story
  # An n-gram Markov-chain language model with interpolated modified Kneser-Ney smoothing (Chen & Goodman, 1998),
  # written from scratch.
  #
  # A Markov chain of order n guesses the next word from the previous n-1 words. Counting how often each word
  # followed each run of n-1 words in the books gives the raw guess; Kneser-Ney then takes a little probability away
  # from every seen word (the discount) and hands it to a shorter context, all the way down to "how many different
  # words does this word follow", so a run of words the books never had still gets a sensible probability.
  #
  # tables[k] (k = 1..order) maps a context of k-1 word ids, packed as a binary string, to
  #   [total, backoff, {word_id => count}]
  # where count is the raw count at the top order and the continuation count (number of different words seen just
  # before) below it, total is the sum of the counts and backoff the mass handed to the shorter context
  # (D1*n1 + D2*n2 + D3*n3+). Pruning drops entries with a count below min_count at orders 3 and up and adds what
  # they held to the backoff mass, so every level is still a proper probability distribution.
  class KneserNey
    attr_reader :order, :vocab_size, :discounts, :tables, :min_count

    def self.key(ids) = ids.pack("n*")

    def initialize(order:, vocab_size:, min_count: 1)
      @order = order
      @vocab_size = vocab_size
      @min_count = min_count
    end

    # streams: arrays of word ids. Each stream is padded on the left with paragraph marks (id 1) so its first words
    # have a context to start from.
    def train(streams)
      raw = Array.new(@order + 1) { Hash.new(0) }
      streams.each do |ids|
        seq = [1] * (@order - 1) + ids
        (@order - 1...seq.size).each do |i|
          (1..@order).each do |k|
            next if i - k + 1 < 0
            raw[k][seq[i - k + 1, k].pack("n*")] += 1
          end
        end
      end
      # Continuation counts: for order k < top, how many different words came just before this k-gram.
      counts = Array.new(@order + 1)
      counts[@order] = raw[@order]
      (1...@order).each do |k|
        cont = Hash.new(0)
        raw[k + 1].each_key { |g| cont[g.byteslice(2, 2 * k)] += 1 }
        counts[k] = cont
      end
      raw = nil
      @discounts = Array.new(@order + 1)
      @tables = Array.new(@order + 1)
      (1..@order).each do |k|
        @discounts[k] = self.class.modified_discounts(counts[k])
        d = @discounts[k]
        table = {}
        cut = k >= 3 ? @min_count : 1
        counts[k].each do |g, c|
          ctx = g.byteslice(0, 2 * (k - 1))
          e = (table[ctx] ||= [0, 0.0, {}])
          e[0] += c
          dc = c == 1 ? d[0] : (c == 2 ? d[1] : d[2])
          if c < cut
            e[1] += c # a pruned word's whole count goes to the shorter context
          else
            e[1] += dc
            e[2][g.byteslice(2 * (k - 1), 2).unpack1("n")] = c
          end
        end
        table.delete_if { |_, e| e[2].empty? }
        @tables[k] = table
      end
      self
    end

    # D1, D2, D3+ from the counts of counts (Chen & Goodman's estimates).
    def self.modified_discounts(counts)
      n = [0, 0, 0, 0, 0]
      counts.each_value { |c| n[c] += 1 if c <= 4 }
      return [0.5, 0.75, 0.9] if n[1].zero? || n[2].zero?
      y = n[1].to_f / (n[1] + 2 * n[2])
      d = [1 - 2 * y * n[2] / n[1], 2 - 3 * y * n[3] / [n[2], 1].max, 3 - 4 * y * n[4] / [n[3], 1].max]
      d.map { |x| x.clamp(0.05, 2.95) }
    end

    # The table entries for each order, for the last words of `history` (an array of ids).
    def entries(history)
      out = Array.new(@order + 1)
      (1..@order).each do |k|
        need = k - 1
        ctx = need.zero? ? "" : (history.size >= need ? history[-need, need] : [1] * (need - history.size) + history)
        out[k] = @tables[k][need.zero? ? "" : ctx.pack("n*")]
      end
      out
    end

    # P(word | history) from precomputed entries.
    def prob_from(entries, w)
      p = 1.0 / @vocab_size
      (1..@order).each do |k|
        e = entries[k]
        next unless e
        c = e[2][w]
        p = if c
              d = @discounts[k]
              (c - (c == 1 ? d[0] : (c == 2 ? d[1] : d[2])) + e[1] * p) / e[0]
            else
              e[1] * p / e[0]
            end
      end
      p
    end

    def prob(w, history) = prob_from(entries(history), w)

    # P(word | history) for many words at once (the same arithmetic as prob_from, in one pass per order).
    def probs_for(entries, words)
      ps = Array.new(words.size, 1.0 / @vocab_size)
      (1..@order).each do |k|
        e = entries[k]
        next unless e
        total = e[0]
        back = e[1]
        h = e[2]
        d0, d1, d2 = @discounts[k]
        i = 0
        n = words.size
        while i < n
          c = h[words[i]]
          ps[i] = c ? (c - (c == 1 ? d0 : (c == 2 ? d1 : d2)) + back * ps[i]) / total : back * ps[i] / total
          i += 1
        end
      end
      ps
    end

    # The longest context (in words, 0..order-1) after which the books had this exact word: 3 means the last three
    # words and this one appear together in the books.
    def matched(entries, w)
      @order.downto(2) { |k| return k - 1 if entries[k] && entries[k][2].key?(w) }
      0
    end

    # Words worth considering next: every word seen after the last two or more words, plus the BIGRAM_TOP words
    # most often seen after the last word. (After "the" the books have thousands of words; scoring all of them for
    # every word of a story is too slow in the browser, and the ones outside the top few hundred carry little
    # probability.) The top lists are sorted once per context and kept.
    BIGRAM_TOP = 150

    def candidates(entries, into = {})
      (3..@order).each { |k| entries[k]&.[](2)&.each_key { |w| into[w] = true } }
      e = entries[2]
      if e
        words = e[2]
        if words.size <= BIGRAM_TOP
          words.each_key { |w| into[w] = true }
        else
          @top ||= {}
          (@top[e.object_id] ||= words.max_by(BIGRAM_TOP) { |w, c| [c, -w] }.map(&:first)).each { |w| into[w] = true }
        end
      end
      into
    end

    # Only the counts are saved; the cached top lists are rebuilt as needed.
    def marshal_dump = [@order, @vocab_size, @min_count, @discounts, @tables]

    def marshal_load(a)
      @order, @vocab_size, @min_count, @discounts, @tables = a
    end

    def size
      (1..@order).sum { |k| @tables[k].sum { |_, e| e[2].size } }
    end

    # Log probability (natural log) of every token of a stream, each given the ones before.
    def log_probs(ids)
      hist = []
      ids.map do |w|
        lp = Math.log(prob(w, hist))
        hist << w
        hist.shift if hist.size > @order
        lp
      end
    end
  end

  # The textbook baselines: add-one (Laplace) smoothing of unigram or bigram counts.
  class AddOne
    attr_reader :order

    def initialize(order:, vocab_size:)
      @order = order
      @vocab_size = vocab_size
    end

    def train(streams)
      @counts = Hash.new(0)
      @ctx = Hash.new(0)
      streams.each do |ids|
        prev = 1
        ids.each do |w|
          if @order == 1
            @counts[w] += 1
            @ctx[nil] += 1
          else
            @counts[[prev, w]] += 1
            @ctx[prev] += 1
          end
          prev = w
        end
      end
      self
    end

    def log_probs(ids)
      prev = 1
      ids.map do |w|
        p = if @order == 1
              (@counts[w] + 1.0) / (@ctx[nil] + @vocab_size)
            else
              (@counts[[prev, w]] + 1.0) / (@ctx[prev] + @vocab_size)
            end
        prev = w
        Math.log(p)
      end
    end
  end

  module_function

  def perplexity(log_probs) = Math.exp(-log_probs.sum / log_probs.size)
end
