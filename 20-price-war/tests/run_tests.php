<?php
declare(strict_types=1);

/**
 * The tests, with no framework so they run the same in native PHP and in php-wasm (what the browser runs):
 *     php tests/run_tests.php
 *     node scripts/php.mjs tests/run_tests.php
 */

require __DIR__ . '/../lib/PriceWar/autoload.php';

use PriceWar\{App, Bots, Market, Session};

$tests = [];
function test(string $name, callable $fn): void { $GLOBALS['tests'][$name] = $fn; }
function check(bool $ok, string $msg = ''): void { if (!$ok) throw new RuntimeException($msg ?: 'check failed'); }
function near(float $a, float $b, float $tol, string $what): void { check(abs($a - $b) <= $tol, "$what: $a vs $b"); }

$mk = new Market(15);

test('competitive and monopoly prices match the published values for this market', function () use ($mk) {
    // Calvano et al. (2020), baseline: c = 1, a = 2, a0 = 0, mu = 1/4 -> p_N = 1.473, p_M = 1.925.
    near($mk->nashPrice, 1.4729, 1e-4, 'Nash price');
    near($mk->monopolyPrice, 1.9250, 1e-4, 'monopoly price');
    check($mk->monopolyProfit > $mk->nashProfit);
});

test('at the competitive price neither shop can do better alone (Nash)', function () use ($mk) {
    near($mk->bestResponseTo($mk->nashPrice), $mk->nashPrice, 1e-9, 'best response at Nash');
    foreach ([-0.05, -0.01, 0.01, 0.05] as $d) {
        check($mk->profitAt($mk->nashPrice + $d, $mk->nashPrice) < $mk->nashProfit, "deviation $d pays");
    }
    // ...but both charging the monopoly price is better for both.
    check($mk->profitAt($mk->monopolyPrice, $mk->monopolyPrice) > $mk->nashProfit);
});

test('price grid spans a little below Nash to a little above monopoly', function () use ($mk) {
    check(count($mk->prices) === 15);
    $gap = $mk->monopolyPrice - $mk->nashPrice;
    near($mk->prices[0], $mk->nashPrice - 0.1 * $gap, 1e-12, 'lowest price');
    near($mk->prices[14], $mk->monopolyPrice + 0.1 * $gap, 1e-12, 'highest price');
    foreach ($mk->prices as $i => $p) {
        foreach ($mk->prices as $j => $r) {
            near($mk->profit[$i * 15 + $j], $mk->profitAt($p, $r), 1e-9, "profit $i,$j");
        }
    }
    near($mk->gain($mk->nashProfit), 0.0, 1e-12, 'gain at Nash');
    near($mk->gain($mk->monopolyProfit), 1.0, 1e-12, 'gain at monopoly');
});

test('demand shares add up with the outside option', function () use ($mk) {
    $p = 1.6; $r = 1.8;
    $out = exp(0) / (exp((2 - $p) / 0.25) + exp((2 - $r) / 0.25) + exp(0));
    near($mk->demand($p, $r) + $mk->demand($r, $p) + $out, 1.0, 1e-12, 'shares');
    check($mk->demand($p, $r) > $mk->demand($r, $p), 'cheaper shop sells more');
});

test('random numbers: the Park-Miller minimal standard generator gives its published check value', function () use ($mk) {
    $s = new Session($mk, 1);
    $s->rng = 1;
    for ($k = 0; $k < 10000; $k++) $x = $s->rand();
    check($x === 399268537, "got $x"); // std::minstd_rand, 10,000th value from seed 1
});

test('one Q-learning update matches the formula by hand', function () use ($mk) {
    $s = new Session($mk, 7, 0.5, 1e-5, 0.9, 1, maxSteps: 1);
    [$a0, $a1] = $s->last;
    $before = [$s->q[0], $s->q[1]];
    $rng = $s->rng;
    $s->train(1);
    // Replay the round by hand.
    $s2 = new Session($mk, 7);
    $s2->rng = $rng;
    $x = $s2->rand();
    check($x < Session::MOD, 'rng range');
    $changed = 0;
    foreach ([0, 1] as $i) {
        foreach ($before[$i] as $k => $v) {
            if (abs($s->q[$i][$k] - $v) > 0) $changed++;
        }
    }
    check($changed >= 1 && $changed <= 2, "changed $changed cells");
    [$b0, $b1] = $s->last;
    $st = $a0 * 15 + $a1;
    $nx = $b0 * 15 + $b1;
    $expect = 0.5 * $before[0][$st * 15 + $b0] + 0.5 * ($mk->profit[$b0 * 15 + $b1] + 0.9 * max(array_slice($before[0], $nx * 15, 15)));
    near($s->q[0][$st * 15 + $b0], $expect, 1e-12, 'Q update');
});

test('the greedy table always holds the best price of each state', function () use ($mk) {
    $s = new Session($mk, 3, 0.15, 2e-5);
    $s->train(150000);
    foreach ([0, 1] as $i) {
        for ($st = 0; $st < 225; $st++) {
            $row = array_slice($s->q[$i], $st * 15, 15);
            check($row[$s->greedy[$i][$st]] === max($row), "shop $i state $st");
        }
    }
});

test('pausing, saving and resuming gives exactly the same training', function () use ($mk) {
    $a = new Session($mk, 1001, 0.10, 5e-6);
    $a->train(300000);
    $b = new Session($mk, 1001, 0.10, 5e-6);
    for ($k = 0; $k < 3; $k++) {
        $b->train(100000);
        $b = unserialize(serialize($b));
    }
    $c = Session::fromArray($mk, json_decode(json_encode($b->toArray()), true));
    check($a->greedy === $b->greedy && $a->rng === $b->rng && $a->t === $b->t, 'serialize');
    check($c->greedy === $a->greedy && $c->t === $a->t, 'toArray/fromArray');
    // The same numbers in native PHP and in php-wasm: a fingerprint of the learned tables.
    check(md5(json_encode($a->greedy)) === '204677eca65fb72653972cb60b19de0d', 'fingerprint ' . md5(json_encode($a->greedy)));
});

test('learning shops end above the competitive price; best-response bots do not', function () use ($mk) {
    $s = new Session($mk, 1, 0.15, 2e-5);
    while (!$s->done()) $s->train(200000);
    check($s->converged, 'converged');
    $o = $s->outcome();
    check($o['gain'] > 0.3, 'Q-learning gain ' . $o['gain']);
    check($o['length'] >= 1 && $o['length'] <= 20);
    $br = Bots::bestResponsePair($mk, 1);
    check($br['gain'] < 0.3, 'best response gain ' . $br['gain']);
    $imp = $s->impulse();
    check(count($imp['path']) === 17, 'impulse length');
    $r1 = $s->act(1, $o['cycle'][0][1], $o['cycle'][0][0]);
    check($imp['cut'] === $mk->bestResponse[$r1], 'the cut is the one-round best response');
});

test('memoryless shops have one state', function () use ($mk) {
    $s = new Session($mk, 2, memory: 0);
    check($s->states() === 1 && count($s->q[0]) === 15 && $s->stateOf(5, 9) === 0);
    $s->train(50000);
    check(count($s->trace) === 10, 'trace blocks');
});

test('fixed-rule rivals behave as named', function () use ($mk) {
    $nash = $mk->nearest($mk->nashPrice);
    check(Bots::act($mk, 'nash', 3, 9) === $nash);
    check(Bots::act($mk, 'undercut', 3, 9) === 8);
    check(Bots::act($mk, 'undercut', 3, 0) === $nash);
    check(Bots::act($mk, 'copycat', 3, 9) === 9);
    check(Bots::act($mk, 'best', 3, 9) === $mk->bestResponse[9]);
    [$a, $b] = Bots::nashDuel($mk, 'nash', 10);
    near($a, $mk->profit[$nash * 15 + $nash], 1e-12, 'Nash vs Nash');
});

test('the page API: market, live training, the undercut test, playing a trained shop', function () use ($mk) {
    $dir = sys_get_temp_dir() . '/pricewar-test-' . getmypid();
    @mkdir($dir);
    $m = App::handle(['op' => 'market'], $dir);
    check(count($m['prices']) === 15 && $m['nash_price'] === 1.4729);
    App::handle(['op' => 'train_start', 'seed' => 5, 'alpha' => 0.2, 'beta' => 4e-5], $dir);
    $since = 0;
    do {
        $r = App::handle(['op' => 'train_step', 'n' => 100000, 'since' => $since], $dir);
        $since += count($r['trace']);
    } while (!$r['done']);
    check(isset($r['outcome']['gain'], $r['impulse']['path']) && $since === intdiv($r['t'], 5000));
    $agents = __DIR__ . '/../build/agents.json';
    if (is_file($agents)) {
        copy($agents, "$dir/agents.json");
        $p = App::handle(['op' => 'play', 'agent' => 0, 'ai_last' => 10, 'you_last' => 10, 'you' => 2], $dir);
        check($p['you'] === 2 && $p['ai'] >= 0 && $p['ai'] < 15);
        near($p['you_profit'], round($mk->profit[2 * 15 + $p['ai']], 4), 1e-9, 'your profit');
    }
    $threw = false;
    try { App::handle(['op' => 'nope'], $dir); } catch (InvalidArgumentException) { $threw = true; }
    check($threw, 'unknown op');
    array_map('unlink', glob("$dir/*"));
    rmdir($dir);
});

test('shipped trained shops (after training): valid tables, and they punish a cut', function () {
    $f = __DIR__ . '/../build/agents.json';
    if (!is_file($f)) { echo "   (skipped: run train/train.php first)\n"; return; }
    $d = json_decode(file_get_contents($f), true);
    check(count($d['agents']) === 6);
    foreach ($d['agents'] as $a) {
        check(count($a['greedy'][0]) === 225 && min($a['greedy'][0]) >= 0 && max($a['greedy'][1]) <= 14);
        check($a['impulse']['punished'] === true && $a['gain'] > 0.5);
    }
});

$fails = 0;
$t0 = microtime(true);
foreach ($tests as $name => $fn) {
    try {
        $fn();
        echo "ok   $name\n";
    } catch (Throwable $e) {
        $fails++;
        echo "FAIL $name: {$e->getMessage()}\n";
    }
}
printf("%d tests, %d failed (%.1f s, PHP %s)\n", count($tests), $fails, microtime(true) - $t0, PHP_VERSION);
exit($fails ? 1 : 0);
