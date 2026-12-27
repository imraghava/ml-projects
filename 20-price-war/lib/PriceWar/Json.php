<?php
declare(strict_types=1);

namespace PriceWar;

final class Json
{
    /** Rounds floats so the files are small and diff cleanly. */
    public static function round(mixed $v, int $digits = 4): mixed
    {
        if (is_float($v)) {
            return round($v, $digits);
        }
        if (is_array($v)) {
            return array_map(fn ($x) => self::round($x, $digits), $v);
        }
        return $v;
    }

    public static function encode(mixed $v, bool $pretty = false): string
    {
        $flags = JSON_UNESCAPED_SLASHES | JSON_PRESERVE_ZERO_FRACTION | JSON_THROW_ON_ERROR;
        return json_encode($v, $pretty ? $flags | JSON_PRETTY_PRINT : $flags);
    }
}
