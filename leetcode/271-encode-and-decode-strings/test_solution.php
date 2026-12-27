<?php
declare(strict_types=1);

require __DIR__ . '/Solution.php';

$codec = new Codec();
$fails = 0;
$cases = 0;
function same(array $strs, string $name): void
{
    global $codec, $fails, $cases;
    $cases++;
    $got = $codec->decode($codec->encode($strs));
    if ($got !== $strs) {
        $fails++;
        echo "FAIL $name: " . json_encode($strs) . ' -> ' . json_encode($got) . "\n";
    }
}

same(['neet', 'code', 'love', 'you'], 'example 1');
same(['we', 'say', ':', 'yes'], 'example 2');
same([], 'empty list');
same([''], 'one empty string');
same(['', '', ''], 'three empty strings');
same(['#', '##', '3#abc', '12#', '0#'], 'separators and digits inside the strings');
same(['a#b', "line\nbreak", "tab\there", "\0nul"], 'control characters');
same(['naïve', 'café', '日本語', '🙂🙃'], 'multi-byte UTF-8 (lengths are in bytes)');
same([str_repeat('x', 200), str_repeat('#9', 100)], 'the longest strings (200 characters)');

// The encoding is unambiguous: a few hand-checked strings.
$cases++;
if ($codec->encode(['ab', '', '#1']) !== '2#ab0#2##1') {
    $fails++;
    echo "FAIL encode format: " . $codec->encode(['ab', '', '#1']) . "\n";
}

// 2,000 random lists over a nasty alphabet, checked by round trip.
mt_srand(271);
$alphabet = ['a', 'z', '0', '9', '#', ' ', ',', "\n", 'é', '🙂'];
for ($k = 0; $k < 2000; $k++) {
    $strs = [];
    for ($i = mt_rand(0, 12); $i > 0; $i--) {
        $s = '';
        for ($j = mt_rand(0, 15); $j > 0; $j--) {
            $s .= $alphabet[mt_rand(0, count($alphabet) - 1)];
        }
        $strs[] = $s;
    }
    same($strs, "random list $k");
}

// The largest input: 200 strings of 200 characters.
same(array_fill(0, 200, str_repeat('#', 200)), 'largest input');

echo "$cases cases, $fails failed\n";
exit($fails ? 1 : 0);
