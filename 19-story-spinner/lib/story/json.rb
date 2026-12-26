module Story
  # A tiny JSON writer (ruby.wasm ships without the json library). Floats keep 6 significant digits.
  module JSONOut
    module_function

    ESC = { '"' => '\\"', "\\" => "\\\\", "\n" => "\\n", "\r" => "\\r", "\t" => "\\t" }.freeze

    def dump(v)
      case v
      when nil then "null"
      when true then "true"
      when false then "false"
      when Integer then v.to_s
      when Float then v.finite? ? (v == v.round && v.abs < 1e15 ? v.round.to_s : format("%.6g", v)) : "null"
      when Symbol then dump(v.to_s)
      when String then '"' + v.gsub(/["\\\n\r\t]|[\x00-\x1f]/) { |c| ESC[c] || format("\\u%04x", c.ord) } + '"'
      when Array then "[" + v.map { |x| dump(x) }.join(",") + "]"
      when Hash then "{" + v.map { |k, x| dump(k.to_s) + ":" + dump(x) }.join(",") + "}"
      else raise ArgumentError, "can't write #{v.class} as JSON"
      end
    end
  end
end
