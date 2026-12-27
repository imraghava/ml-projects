<?php
declare(strict_types=1);

/**
 * 271. Encode and Decode Strings: turn a list of strings into one string and back, for any characters at all.
 *
 * Length-prefix ("chunked") encoding: write each string as its byte length, a '#', then the string itself.
 * The decoder reads digits up to the '#', then takes exactly that many bytes, so a '#' or a digit inside a string
 * can never be mistaken for a separator.
 */
final class Codec
{
    /** @param string[] $strs */
    public function encode(array $strs): string
    {
        $out = '';
        foreach ($strs as $s) {
            $out .= strlen($s) . '#' . $s;
        }
        return $out;
    }

    /** @return string[] */
    public function decode(string $s): array
    {
        $out = [];
        $i = 0;
        $n = strlen($s);
        while ($i < $n) {
            $hash = strpos($s, '#', $i);
            $len = (int) substr($s, $i, $hash - $i);
            $out[] = substr($s, $hash + 1, $len);
            $i = $hash + 1 + $len;
        }
        return $out;
    }
}
