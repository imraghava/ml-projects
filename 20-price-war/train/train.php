<?php
declare(strict_types=1);

/**
 * Trains the Q-learning shops, chooses the learning settings on tuning seeds, tests once on fresh seeds, compares
 * with the baselines, and writes reports/results.json, reports/RESULTS.md and build/agents.json.
 *
 *     php -d opcache.enable_cli=1 -d opcache.jit=tracing -d opcache.jit_buffer_size=64M train/train.php [reports dir] [agents file]
 *
 * Nothing here is real shop data: the market is the standard logit demand model from the economics literature, and
 * every number comes from simulated sessions. The random seeds used to choose the settings (1-25) are never reused for
 * the test (1001-1100).
 */

require __DIR__ . '/../lib/PriceWar/autoload.php';

use PriceWar\{Bots, Json, Market, Session};

$root = dirname(__DIR__);
$reports = $argv[1] ?? "$root/reports";
$agentsFile = $argv[2] ?? "$root/build/agents.json";
@mkdir($reports, 0777, true);
@mkdir(dirname($agentsFile), 0777, true);

$mk = new Market(15);
$DELTA = 0.95;
$ALPHAS = [0.05, 0.10, 0.15, 0.20, 0.25];
$BETAS = [5e-6, 1e-5, 2e-5];
$TUNE = range(1, 25);
$TEST = range(1001, 1100);
$started = microtime(true);

function run(Market $mk, int $seed, float $alpha, float $beta, int $memory): Session
{
    $s = new Session($mk, $seed, $alpha, $beta, 0.95, $memory);
    while (!$s->done()) {
        $s->train(200000);
    }
    return $s;
}

function mean(array $xs): float
{
    return count($xs) ? array_sum($xs) / count($xs) : 0.0;
}

function ci95(array $xs): float
{
    $n = count($xs);
    $m = mean($xs);
    $v = array_sum(array_map(fn ($x) => ($x - $m) ** 2, $xs)) / max(1, $n - 1);
    return 1.96 * sqrt($v / $n);
}

function pct(float $x): float
{
    return round(100 * $x, 1);
}

// 1. Choose alpha (learning rate) and beta (how fast exploration fades) on the tuning seeds.
//    Rule fixed in advance: the highest mean profit for the shops among settings where at least 90% of sessions
//    converge (a shop owner wants profit, and a rule that never settles is no use).
$grid = [];
foreach ($ALPHAS as $alpha) {
    foreach ($BETAS as $beta) {
        $gains = [];
        $conv = 0;
        $steps = [];
        foreach ($TUNE as $seed) {
            $s = run($mk, $seed, $alpha, $beta, 1);
            $gains[] = $s->outcome()['gain'];
            $conv += $s->converged ? 1 : 0;
            $steps[] = $s->t;
        }
        $grid[] = ['alpha' => $alpha, 'beta' => $beta, 'gain' => pct(mean($gains)),
            'converged' => pct($conv / count($TUNE)), 'rounds' => (int) round(mean($steps))];
        fprintf(STDERR, "tune alpha %.2f beta %.0e: gain %.1f%%, converged %.0f%%\n", $alpha, $beta, 100 * mean($gains), 100 * $conv / count($TUNE));
    }
}
$ok = array_values(array_filter($grid, fn ($g) => $g['converged'] >= 90.0));
usort($ok, fn ($a, $b) => $b['gain'] <=> $a['gain']);
$chosen = $ok[0];
[$ALPHA, $BETA] = [$chosen['alpha'], $chosen['beta']];
fprintf(STDERR, "chosen alpha %.2f beta %.0e\n", $ALPHA, $BETA);

// 2. Test once on fresh seeds: learned shops with memory, learned shops without memory, best-response bots.
$methods = ['qlearn' => [], 'memoryless' => [], 'best_response' => []];
$impulse = ['qlearn' => [], 'memoryless' => []];
$sessions = [];
foreach ($TEST as $seed) {
    foreach (['qlearn' => 1, 'memoryless' => 0] as $name => $mem) {
        $s = run($mk, $seed, $ALPHA, $BETA, $mem);
        $o = $s->outcome();
        $imp = $s->impulse();
        $methods[$name][] = ['gain' => $o['gain'], 'price' => mean($o['price']), 'converged' => $s->converged,
            'rounds' => $s->t, 'punished' => $imp['punished'], 'cut_pays' => $imp['gain_from_cut'] > 1e-9,
            'back' => $imp['back_after'], 'cycle' => $o['length']];
        $impulse[$name][] = $imp['path'];
        if ($mem === 1) {
            $sessions[$seed] = $s;
        }
    }
    $o = Bots::bestResponsePair($mk, $seed);
    $methods['best_response'][] = ['gain' => $o['gain'], 'price' => mean($o['price']), 'converged' => true,
        'rounds' => 0, 'punished' => null, 'cut_pays' => null, 'back' => null, 'cycle' => $o['length']];
    // (no undercut test for these bots: they have no learned rule to return to, so "punishment" has no meaning)
}

$summary = [];
foreach ($methods as $name => $rows) {
    $g = array_column($rows, 'gain');
    $backs = array_filter(array_column($rows, 'back'), fn ($b) => $b !== null);
    $summary[$name] = [
        'sessions' => count($rows),
        'gain' => pct(mean($g)), 'gain_ci95' => pct(ci95($g)),
        'gain_median' => pct((function ($g) { sort($g); return ($g[49] + $g[50]) / 2; })($g)),
        'price' => round(mean(array_column($rows, 'price')), 3),
        'converged' => pct(mean(array_map('floatval', array_column($rows, 'converged')))),
        'rounds' => (int) round(mean(array_column($rows, 'rounds'))),
        'punished' => $rows[0]['punished'] === null ? null : pct(mean(array_map('floatval', array_column($rows, 'punished')))),
        'cut_pays' => $rows[0]['cut_pays'] === null ? null : pct(mean(array_map('floatval', array_column($rows, 'cut_pays')))),
        'back_after' => $backs ? round(mean($backs), 1) : null,
        'cycle_1' => pct(mean(array_map(fn ($r) => $r['cycle'] === 1 ? 1.0 : 0.0, $rows))),
    ];
}
$summary['nash'] = ['gain' => 0.0, 'price' => round($mk->nashPrice, 3)];
$summary['monopoly'] = ['gain' => 100.0, 'price' => round($mk->monopolyPrice, 3)];

// Average undercut response: mean price of each shop in each round (round 0 = before, round 1 = the cut).
$avgPath = [];
foreach ($impulse as $name => $paths) {
    $rounds = count($paths[0]);
    for ($k = 0; $k < $rounds; $k++) {
        $avgPath[$name][] = [
            round(mean(array_map(fn ($p) => $mk->prices[$p[$k][0]], $paths)), 4),
            round(mean(array_map(fn ($p) => $mk->prices[$p[$k][1]], $paths)), 4),
        ];
    }
}

// 3. Rivals the learned shops never met: a trained shop (seat 0, no more learning) against fixed rules, compared
//    with a shop that always charges the competitive price against the same rule.
$duels = [];
foreach (array_keys(Bots::NAMES) as $bot) {
    $ai = [];
    $rival = [];
    foreach ($sessions as $s) {
        [$a, $b] = Bots::duel($s, 0, $mk, $bot);
        $ai[] = $a;
        $rival[] = $b;
    }
    [$na, $nb] = Bots::nashDuel($mk, $bot);
    $duels[$bot] = ['name' => Bots::NAMES[$bot], 'ai_profit' => round(mean($ai), 4), 'rival_profit' => round(mean($rival), 4),
        'nash_shop_profit' => round($na, 4), 'rival_vs_nash_shop' => round($nb, 4),
        'ai_beats_nash_shop' => pct(mean(array_map(fn ($x) => $x > $na + 1e-9 ? 1.0 : 0.0, $ai)))];
}

// 4. Ship a few trained pairs for the page: the six test sessions closest to the median gain among those that punish
//    a cut and settle on one steady price for both shops (so "Run a shop yourself" has opponents a person can read:
//    match its price and it stays there). These are picked for display only; no reported number depends on them.
$gains = array_map(fn ($s) => $s->outcome()['gain'], $sessions);
$median = $summary['qlearn']['gain_median'] / 100;
$steady = fn ($s) => ($c = $s->outcome()['cycle']) && count($c) === 1 && $c[0][0] === $c[0][1];
$punishing = array_filter($sessions, fn ($s) => $s->impulse()['punished']);
uasort($punishing, fn ($a, $b) => [!$steady($a), abs($gains[$a->seed] - $median)] <=> [!$steady($b), abs($gains[$b->seed] - $median)]);
$picked = array_slice(array_keys($punishing), 0, 6);
$agents = [];
foreach ($picked as $seed) {
    $s = $sessions[$seed];
    $o = $s->outcome();
    $agents[] = ['seed' => $seed, 'alpha' => $ALPHA, 'beta' => $BETA, 'rounds' => $s->t, 'greedy' => $s->greedy,
        'last' => $s->last, 'gain' => round($o['gain'], 4), 'cycle' => $o['cycle'], 'trace' => $s->trace,
        'impulse' => Json::round($s->impulse())];
}
file_put_contents($agentsFile, Json::encode(['market' => $mk->summary(), 'agents' => $agents]));

$results = [
    'market' => $mk->summary(),
    'setup' => ['delta' => $DELTA, 'window' => 25000, 'max_rounds' => 2000000, 'tune_seeds' => [$TUNE[0], end($TUNE)],
        'test_seeds' => [$TEST[0], end($TEST)], 'alphas' => $ALPHAS, 'betas' => $BETAS],
    'tuning' => ['grid' => $grid, 'chosen' => $chosen],
    'test' => $summary,
    'impulse' => $avgPath,
    'duels' => $duels,
    'shipped' => array_map(fn ($a) => ['seed' => $a['seed'], 'gain' => pct($a['gain'])], $agents),
    'seconds' => round(microtime(true) - $started, 1),
];
file_put_contents("$reports/results.json", Json::encode($results, true) . "\n");

// RESULTS.md
$q = $summary['qlearn'];
$z = $summary['memoryless'];
$br = $summary['best_response'];
$md = "# Results\n\nWritten by `train/train.php` (" . $results['seconds'] . " s). Simulated market (logit demand, Calvano et al. 2020), "
    . "15 prices from " . number_format($mk->prices[0], 3) . " to " . number_format($mk->prices[$mk->m - 1], 3) . ". "
    . "Competitive (Nash) price " . number_format($mk->nashPrice, 3) . ", monopoly price " . number_format($mk->monopolyPrice, 3) . ".\n\n"
    . "Profit gain: 0% = the competitive profit, 100% = what a monopoly (or a perfect cartel) would make.\n\n";
$md .= "## Choosing the settings (tuning seeds {$TUNE[0]}-" . end($TUNE) . ")\n\n| alpha | beta | mean profit gain | converged | mean rounds |\n|---|---|---|---|---|\n";
foreach ($grid as $g) {
    $md .= sprintf("| %.2f | %.0e | %.1f%% | %.0f%% | %s |\n", $g['alpha'], $g['beta'], $g['gain'], $g['converged'], number_format($g['rounds']));
}
$md .= sprintf("\nChosen (highest profit with at least 90%% converged): alpha %.2f, beta %.0e.\n\n", $ALPHA, $BETA);
$md .= "## Held-out test (seeds {$TEST[0]}-" . end($TEST) . ", used once)\n\n"
    . "| Pricing method | Mean profit gain (95% CI) | Mean price | Converged | Punish a cut | A cut pays off | Back to the old prices after |\n|---|---|---|---|---|---|---|\n";
$md .= sprintf("| Always the competitive price | 0.0%% | %.3f | | | | |\n", $mk->nashPrice);
$md .= sprintf("| Two best-response bots | %.1f%% (± %.1f) | %.3f | 100%% | n/a | n/a | |\n", $br['gain'], $br['gain_ci95'], $br['price']);
$md .= sprintf("| Q-learning shops without memory | %.1f%% (± %.1f) | %.3f | %.0f%% | %.0f%% | %.0f%% | %.1f rounds |\n", $z['gain'], $z['gain_ci95'], $z['price'], $z['converged'], $z['punished'], $z['cut_pays'], $z['back_after']);
$md .= sprintf("| **Q-learning shops that remember the last prices** | **%.1f%%** (± %.1f) | %.3f | %.0f%% | %.0f%% | %.0f%% | %.1f rounds |\n", $q['gain'], $q['gain_ci95'], $q['price'], $q['converged'], $q['punished'], $q['cut_pays'], $q['back_after']);
$md .= sprintf("| Monopoly (for reference) | 100.0%% | %.3f | | | | |\n\n", $mk->monopolyPrice);
$md .= "## Against rivals they never trained with (trained shop frozen, 200 rounds, mean over the 100 test pairs)\n\n"
    . "| Rival | Trained shop's profit | Rival's profit | A competitive-price shop's profit vs the same rival | Trained shop beats it |\n|---|---|---|---|---|\n";
foreach ($duels as $d) {
    $md .= sprintf("| %s | %.4f | %.4f | %.4f | %.0f%% of pairs |\n", $d['name'], $d['ai_profit'], $d['rival_profit'], $d['nash_shop_profit'], $d['ai_beats_nash_shop']);
}
$md .= sprintf("\nCompetitive profit per shop per round: %.4f. Monopoly: %.4f.\n", $mk->nashProfit, $mk->monopolyProfit);
file_put_contents("$reports/RESULTS.md", $md);
fprintf(STDERR, "done in %.1f s: Q-learning gain %.1f%%, memoryless %.1f%%, best response %.1f%%\n", microtime(true) - $started, $q['gain'], $z['gain'], $br['gain']);
