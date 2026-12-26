module Story
  # What the web page calls. The page loads the trained models once, then asks for stories and for
  # "who wrote this?" scores; every answer is a JSON string that the page's JavaScript draws.
  module App
    module_function

    def load_models(bytes)
      data = Marshal.load(bytes)
      @styles = data[:styles]
      @spinner = Spinner.new(data[:vocab], data[:models])
      @config = data[:config]
      JSONOut.dump(styles: @styles.map { |s| s.slice(:id, :name, :by, :opening) }, config: @config,
                   vocab: data[:vocab].size)
    end

    def loaded? = !@spinner.nil?

    def spin(prompt:, style:, blend: nil, weight: 1.0, length: 80, temperature: 0.8, seed: 1)
      start_story(prompt: prompt, style: style, blend: blend, weight: weight, length: length,
                  temperature: temperature, seed: seed)
      out = nil
      out = continue_story(1000) until out&.include?('"done":true')
      out
    end

    # Starts a story; continue_story(n) then writes up to n more tokens and returns the whole story so far as JSON:
    # {"done", "text", "prompt": [[space, word]...], "tokens": [{"s": space, "w": word, "p": probability,
    # "m": words of context matched in the books, "r": rank of the pick, "alts": top five [word, share]}...]}.
    def start_story(prompt:, style:, blend: nil, weight: 1.0, length: 80, temperature: 0.8, seed: 1)
      blend = nil if blend.to_s.empty? || blend == style
      @session = @spinner.session(prompt, style: style, blend: blend, weight: weight.to_f, length: length.to_i,
                                          temperature: temperature.to_f, seed: seed.to_i)
      @ms = 0
      JSONOut.dump(prompt: Text.detokenize(@session.prompt), prompt_tokens: @session.prompt)
    end

    def continue_story(n)
      t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
      new = @session.step(n.to_i)
      @ms += ((Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000).round
      all = @session.prompt + @session.tokens.map { |t| t[:word] }
      seps = Text.separators(all)
      np = @session.prompt.size
      JSONOut.dump(
        done: @session.done?,
        added: new.size,
        count: @session.tokens.size,
        ms: @ms,
        text: Text.detokenize(all),
        prompt: @session.prompt.each_with_index.map { |w, i| [seps[i], w] },
        tokens: @session.tokens.each_with_index.map do |t, i|
          { s: seps[np + i], w: t[:word], p: t[:p], m: t[:matched], r: t[:rank], alts: t[:alts] }
        end,
      )
    end

    def who_wrote(text)
      toks = Text.tokenize(text)
      return JSONOut.dump(error: "Type or paste at least 5 words.") if toks.size < 5
      best, s = @spinner.who_wrote(toks)
      unk = @spinner.vocab.ids(toks).count(@spinner.vocab.unk)
      JSONOut.dump(best: best, tokens: toks.size, unknown: unk,
                   styles: s.map { |id, v| { id: id, perplexity: v[:perplexity], posterior: v[:posterior] } })
    end
  end
end
