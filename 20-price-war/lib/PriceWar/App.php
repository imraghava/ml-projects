<?php
declare(strict_types=1);

namespace PriceWar;

/**
 * What the page calls. JavaScript sends one JSON request and draws the JSON answer; all the economics and the
 * learning happen here, in PHP. A live training session is kept between calls in a file (serialize()), because each
 * call is a fresh PHP request.
 */
final class App
{
    private static ?Market $market = null;

    public static function market(): Market
    {
        return self::$market ??= new Market(15);
    }

    public static function handle(array $req, string $dir): array
    {
        $file = "$dir/pricewar-session.ser";
        $mk = self::market();
        return match ($req['op'] ?? '') {
            'market' => $mk->summary(),
            'train_start' => self::trainStart($req, $file),
            'train_step' => self::trainStep($req, $file),
            'impulse' => self::impulseOf(self::load($file)),
            'play' => self::play($req, $dir),
            'quote' => self::quote((int) $req['own'], (int) $req['rival']),
            default => throw new \InvalidArgumentException('unknown op'),
        };
    }

    private static function trainStart(array $req, string $file): array
    {
        $alpha = max(0.01, min(0.5, (float) ($req['alpha'] ?? 0.15)));
        $beta = max(2e-6, min(1e-4, (float) ($req['beta'] ?? 1e-5)));
        $memory = (int) ($req['memory'] ?? 1) ? 1 : 0;
        $s = new Session(self::market(), (int) ($req['seed'] ?? 1), $alpha, $beta, 0.95, $memory);
        file_put_contents($file, serialize($s));
        return ['t' => 0, 'alpha' => $alpha, 'beta' => $beta, 'memory' => $memory];
    }

    private static function load(string $file): Session
    {
        $s = unserialize(file_get_contents($file), ['allowed_classes' => [Session::class, Market::class]]);
        if (!$s instanceof Session) {
            throw new \RuntimeException('no training session');
        }
        return $s;
    }

    private static function trainStep(array $req, string $file): array
    {
        $s = self::load($file);
        $s->train(max(1000, min(500000, (int) ($req['n'] ?? 50000))));
        file_put_contents($file, serialize($s));
        $since = (int) ($req['since'] ?? 0);
        $out = [
            't' => $s->t, 'eps' => $s->eps, 'stable' => $s->stable, 'converged' => $s->converged, 'done' => $s->done(),
            'trace' => array_slice($s->trace, $since), 'last' => $s->last,
        ];
        if ($s->done()) {
            $out['outcome'] = Json::round($s->outcome());
            $out['impulse'] = self::impulseOf($s);
        }
        return $out;
    }

    private static function impulseOf(Session $s): array
    {
        return Json::round($s->impulse());
    }

    /** One round against a trained shop: it sees the last two prices and picks its price; you pick yours at the same time. */
    private static function play(array $req, string $dir): array
    {
        $mk = self::market();
        $m = $mk->m;
        $agents = json_decode(file_get_contents("$dir/agents.json"), true, flags: JSON_THROW_ON_ERROR)['agents'];
        $agent = $agents[(int) ($req['agent'] ?? 0)] ?? $agents[0];
        $aiLast = (int) $req['ai_last'];
        $youLast = (int) $req['you_last'];
        $you = max(0, min($m - 1, (int) $req['you']));
        $ai = $agent['greedy'][0][$aiLast * $m + $youLast];
        return [
            'ai' => $ai, 'you' => $you,
            'ai_price' => round($mk->prices[$ai], 3), 'you_price' => round($mk->prices[$you], 3),
            'ai_profit' => round($mk->profit[$ai * $m + $you], 4), 'you_profit' => round($mk->profit[$you * $m + $ai], 4),
            'ai_share' => round($mk->demand($mk->prices[$ai], $mk->prices[$you]), 4),
            'you_share' => round($mk->demand($mk->prices[$you], $mk->prices[$ai]), 4),
        ];
    }

    private static function quote(int $own, int $rival): array
    {
        $mk = self::market();
        return ['profit' => round($mk->profit[$own * $mk->m + $rival], 4), 'best' => $mk->bestResponse[$rival]];
    }
}
