module Story
  # Writing a story one word at a time, and guessing who wrote a passage.
  class Spinner
    TOP_K = 40
    attr_reader :vocab, :models

    # models: {style_id => KneserNey}, all sharing `vocab`.
    def initialize(vocab, models)
      @vocab = vocab
      @models = models
    end

    # The next-word distribution for a (possibly blended) style: [[word_id, prob], ...] over the candidate words,
    # most likely first. The blend is a mixture: weight * P_style + (1 - weight) * P_blend.
    def next_words(history, style, blend: nil, weight: 1.0)
      parts = [[@models.fetch(style), weight]]
      parts << [@models.fetch(blend), 1.0 - weight] if blend && blend != style && weight < 1.0
      ents = parts.map { |m, _| m.entries(history) }
      cand = {}
      parts.each_with_index { |(m, _), i| m.candidates(ents[i], cand) }
      cand.delete(@vocab.unk)
      if cand.size < TOP_K # a context the books never had: fall back to the most common words
        (2...[@vocab.size, 2 + 4 * TOP_K].min).each { |w| cand[w] = true }
      end
      words = cand.keys
      probs = nil
      parts.each_with_index do |(m, wt), i|
        ps = m.probs_for(ents[i], words)
        probs = probs ? probs.each_with_index.map { |q, j| q + wt * ps[j] } : (wt == 1.0 ? ps : ps.map { |q| wt * q })
      end
      scored = words.each_with_index.map { |w, j| [w, probs[j]] }
      scored.sort_by! { |w, p| [-p, w] }
      [scored, ents, parts]
    end

    # Writes about `length` tokens after `prompt` and then finishes the sentence (up to 40 more tokens).
    # temperature: 1.0 samples from the model's own probabilities; lower is safer and more repetitive, higher wilder.
    # Returns the prompt tokens and, for each new token, its text, its probability, how many words of context
    # matched the books, and the top alternatives the model weighed.
    def spin(prompt, **opts)
      s = session(prompt, **opts)
      s.step(s.limit) until s.done?
      { prompt: s.prompt, tokens: s.tokens }
    end

    def session(prompt, style:, blend: nil, weight: 1.0, length: 80, temperature: 0.8, seed: 1)
      Session.new(self, prompt, style: style, blend: blend, weight: weight, length: length,
                                temperature: temperature, seed: seed)
    end

    # One story being written, a few words at a time (so the page can show it appear as it's written).
    class Session
      attr_reader :prompt, :tokens, :limit

      def initialize(spinner, prompt, style:, blend:, weight:, length:, temperature:, seed:)
        @sp = spinner
        @style, @blend, @weight, @length, @temperature = style, blend, weight, length, temperature
        @rng = Random.new(seed)
        @prompt = Text.tokenize(prompt.to_s)
        @history = [spinner.vocab.para] + spinner.vocab.ids(@prompt)
        @order = [spinner.models[style].order, blend ? spinner.models[blend].order : 0].max
        @tokens = []
        @limit = length + 40
        @done = false
      end

      def done? = @done

      # Adds up to n tokens; returns the new ones.
      def step(n)
        start = @tokens.size
        vocab = @sp.vocab
        n.times do
          break if @done
          scored, ents, parts = @sp.next_words(@history.last(@order), @style, blend: @blend, weight: @weight)
          top = scored.first(TOP_K)
          weights = top.map { |_, p| p**(1.0 / @temperature) }
          r = @rng.rand * weights.sum
          pick = top.size - 1
          acc = 0.0
          weights.each_with_index do |x, i|
            acc += x
            if r < acc
              pick = i
              break
            end
          end
          w, p = top[pick]
          mass = top.sum { |_, q| q }
          @tokens << {
            word: vocab.word(w), p: p, rank: pick + 1,
            matched: parts.map.with_index { |(m, _), i| m.matched(ents[i], w) }.max,
            alts: top.first(5).map { |a, q| [vocab.word(a), q / mass] },
          }
          @history << w
          @history.shift if @history.size > 8
          last = @tokens.last[:word]
          @done = true if @tokens.size >= @limit || (@tokens.size >= @length && (%w[. ! ?].include?(last) || last == PARA))
        end
        if @done
          @tokens.pop while @tokens.any? && @tokens.last[:word] == PARA
        end
        @tokens[start..] || []
      end
    end

    # Natural-log likelihood of a passage under each style, and its perplexity (lower: more like that style).
    def score(passage_tokens)
      ids = @vocab.ids(passage_tokens)
      @models.to_h do |id, m|
        lp = m.log_probs(ids)
        [id, { log_lik: lp.sum, perplexity: Story.perplexity(lp) }]
      end
    end

    # The style whose model gives the passage the highest likelihood, and the probability of each style given the
    # passage (Bayes' rule with equal priors).
    def who_wrote(passage_tokens)
      s = score(passage_tokens)
      best = s.values.map { |v| v[:log_lik] }.max
      z = s.values.sum { |v| Math.exp(v[:log_lik] - best) }
      s.each_value { |v| v[:posterior] = Math.exp(v[:log_lik] - best) / z }
      [s.max_by { |_, v| v[:log_lik] }[0], s]
    end
  end
end
