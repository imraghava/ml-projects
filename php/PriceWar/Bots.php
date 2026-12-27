<?php
declare(strict_types=1);

namespace PriceWar;

/**
 * Simple pricing rules, used as baselines and as rivals the learned shops never trained against.
 * Each takes (own last price, rival's last price) as grid indices and returns a price index.
 */
final class Bots
{
    public const NAMES = [
        'nash' => 'Always the competitive (Nash) price',
        'monopoly' => 'Always the monopoly price',
        'undercut' => 'Undercutter: one step below your last price (never below Nash)',
        'copycat' => 'Copycat: charges your last price',
        'best' => 'Best response: the most profit this round against your last price',
    ];

    public static function act(Market $mk, string $bot, int $own, int $rival): int
    {
        $nash = $mk->nearest($mk->nashPrice);
        return match ($bot) {
            'nash' => $nash,
            'monopoly' => $mk->nearest($mk->monopolyPrice),
            'undercut' => max($nash, $rival - 1),
            'copycat' => $rival,
            'best' => $mk->bestResponse[$rival],
            default => throw new \InvalidArgumentException("unknown bot $bot"),
        };
    }

    /**
     * Two best-response bots play each other from random prices (no learning, no memory beyond the last round):
     * the textbook route to the competitive price. Returns the long-run cycle like Session::outcome().
     */
    public static function bestResponsePair(Market $mk, int $seed): array
    {
        $rng = new Session($mk, $seed, memory: 0);
        [$a0, $a1] = [$rng->rand() % $mk->m, $rng->rand() % $mk->m];
        $seen = [];
        $path = [];
        while (!isset($seen[$a0 * 1000 + $a1])) {
            $seen[$a0 * 1000 + $a1] = count($path);
            $path[] = [$a0, $a1];
            [$a0, $a1] = [$mk->bestResponse[$a1], $mk->bestResponse[$a0]];
        }
        return $rng->describe(array_slice($path, $seen[$a0 * 1000 + $a1]));
    }

    /**
     * A trained shop (seat $seat of session $s, greedy, no more learning) against a fixed rule for $rounds rounds.
     * Returns the average profit of each side per round.
     */
    public static function duel(Session $s, int $seat, Market $mk, string $bot, int $rounds = 200): array
    {
        $m = $mk->m;
        [$ai, $rb] = [$mk->nearest($mk->nashPrice), $mk->nearest($mk->nashPrice)];
        $pa = $pb = 0.0;
        for ($k = 0; $k < $rounds; $k++) {
            [$ai, $rb] = [$s->act($seat, $ai, $rb), self::act($mk, $bot, $rb, $ai)];
            $pa += $mk->profit[$ai * $m + $rb];
            $pb += $mk->profit[$rb * $m + $ai];
        }
        return [$pa / $rounds, $pb / $rounds];
    }

    /** The same duel with a shop that always charges the competitive price in place of the trained shop. */
    public static function nashDuel(Market $mk, string $bot, int $rounds = 200): array
    {
        $m = $mk->m;
        $nash = $mk->nearest($mk->nashPrice);
        [$a, $b] = [$nash, $nash];
        $pa = $pb = 0.0;
        for ($k = 0; $k < $rounds; $k++) {
            [$a, $b] = [$nash, self::act($mk, $bot, $b, $a)];
            $pa += $mk->profit[$a * $m + $b];
            $pb += $mk->profit[$b * $m + $a];
        }
        return [$pa / $rounds, $pb / $rounds];
    }
}
