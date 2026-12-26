# Turning book text into tokens and tokens back into readable text.
#
# A token is a word (letters, with inner apostrophes or hyphens: "don't", "rabbit-hole"), a number, or one
# punctuation mark. Paragraph breaks become the token "<p>", so the model learns where paragraphs end too.
# Case is kept: the model learns that "Alice" is a name and that sentences start with a capital.
module Story
  PARA = "<p>".freeze
  UNK = "<unk>".freeze

  module Text
    module_function

    WORD = /[A-Za-z]+(?:['\-][A-Za-z]+)*|[0-9]+(?:[.,][0-9]+)*/
    TOKEN = /#{WORD}|--|[.,;:!?"'()]/
    HEADING = /\A(CHAPTER|VOLUME|BOOK|PART|STAVE|ETYMOLOGY|EXTRACTS)\b/i

    # Straight quotes and plain ASCII, so the same story never has two spellings.
    def normalize(s)
      s = s.dup.force_encoding("UTF-8")
      s = s.encode("UTF-8", invalid: :replace, undef: :replace, replace: " ") unless s.valid_encoding?
      s.tr("\u2018\u2019\u201C\u201D\u2014\u2013", "''\"\"--").gsub("\r", "").gsub("_", "")
    end

    # Paragraphs of a Project Gutenberg book, without the title line, chapter headings or all-caps lines.
    def paragraphs(raw)
      text = normalize(raw).sub(/\A\s*\[[^\]]*\]\s*/, "")
      text.split(/\n[ \t]*\n+/).map { |p| p.split.join(" ") }.reject do |p|
        p.empty? || p.count("a-z").zero? || (p =~ HEADING && p.split.size < 14) || p.start_with?("[Illustration")
      end
    end

    def tokenize(s)
      normalize(s).scan(TOKEN).map { |t| t == "--" ? "--" : t }
    end

    # All the tokens of a book: each paragraph's tokens followed by a paragraph mark.
    def book_tokens(raw)
      paragraphs(raw).flat_map { |p| tokenize(p) + [PARA] }
    end

    NO_SPACE_BEFORE = %w[. , ; : ! ? ) --].freeze
    CLOSERS = %w[. , ; : ! ? --].freeze

    # Tokens back to text: no space before punctuation, quote marks open and close in turn.
    def detokenize(tokens)
      seps = separators(tokens)
      tokens.each_with_index.map { |t, i| seps[i] + (t == PARA ? "\n\n" : t) }.join.strip
    end

    # What goes before each token when the tokens are printed: "", " " (a paragraph mark prints as two newlines).
    def separators(tokens)
      seps = []
      open = { '"' => false, "'" => false }
      prev = nil
      tokens.each_with_index do |t, i|
        if t == PARA
          seps << ""
          open.each_key { |k| open[k] = false }
          prev = nil
          next
        end
        space = !(prev.nil? || NO_SPACE_BEFORE.include?(t) || prev == "(" || prev == "--")
        if open.key?(t)
          # A quote mark closes if one is open, or if it follows punctuation and isn't followed by a capital
          # (generated text often drops the opening mark); otherwise it opens.
          nxt = tokens[i + 1]
          closing = open[t] || (CLOSERS.include?(prev) && !(nxt.is_a?(String) && nxt.match?(/\A[A-Z]/)))
          space = false if closing || (prev && open.key?(prev) && open[prev])
          seps << (space ? " " : "")
          open[t] = !closing
          prev = closing ? "close" : t
          next
        end
        space = false if prev && open.key?(prev) && open[prev]
        seps << (space ? " " : "")
        prev = t
      end
      seps
    end
  end
end
