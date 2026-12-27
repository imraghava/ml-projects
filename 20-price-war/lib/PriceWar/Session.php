<?php
declare(strict_types=1);

namespace PriceWar;

/**
 * Two Q-learning shops set prices against each other, over and over, in the same market.
 *
 * Each shop remembers the last pair of prices (its own and its rival's): that is its state. It keeps a table Q of how
 * much discounted profit it expects from each price in each state and updates it after every round:
 *     Q(s, a) <- (1 - alpha) Q(s, a) + alpha (profit + delta * max_a' Q(s', a'))
 * It explores (picks a random price) with probability e^(-beta t), so it experiments a lot at first and almost never
 * at the end. Training stops when neither shop's best price in any state has changed for `window` rounds in a row.
 *
 * Everything is plain PHP with its own random number generator, so a session can be paused, saved, resumed, and
 * gives the same result in native PHP and in PHP compiled to WebAssembly.
 */
final class Session
{
    public const MOD = 2147483647; // 2^31 - 1, for the Park-Miller "minimal standard" generator

    /** @var array<int, float[]> Q tables, one flat (states * m) array per shop */
    public array $q = [[], []];
    /** @var array<int, int[]> greedy (best known) price index for each state, per shop */
    public array $greedy = [[], []];
    /** @var int[] last prices (grid indices) */
    public array $last = [0, 0];
    public int $t = 0;
    public int $stable = 0;
    public bool $converged = false;
    public float $eps = 1.0;
    public int $rng;
    /** @var array<int, float[]> mean price of each shop in each block of `block` rounds (for the learning chart) */
    public array $trace = [];
    private array $blockSum = [0, 0];
    private int $blockN = 0;

    public function __construct(
        public readonly Market $market,
        public readonly int $seed,
        public readonly float $alpha = 0.15,
        public readonly float $beta = 1e-5,
        public readonly float $delta = 0.95,
        public readonly int $memory = 1,
        public readonly int $window = 25000,
        public readonly int $maxSteps = 2000000,
        public readonly int $block = 5000,
    ) {
        $this->rng = 1 + ($seed * 7919 + 12345) % (self::MOD - 1);
        $m = $market->m;
        $states = $this->states();
        for ($i = 0; $i < 2; $i++) {
            // Start from the profit each price would make against a rival who picks prices at random, forever.
            $row = [];
            for ($a = 0; $a < $m; $a++) {
                $sum = 0.0;
                for ($b = 0; $b < $m; $b++) {
                    $sum += $market->profit[$a * $m + $b];
                }
                $row[] = $sum / $m / (1.0 - $delta);
            }
            $q = [];
            $g = [];
            for ($s = 0; $s < $states; $s++) {
                array_push($q, ...$row);
                $g[] = self::argmax($row);
            }
            $this->q[$i] = $q;
            $this->greedy[$i] = $g;
        }
        $this->last = [$this->rand() % $m, $this->rand() % $m];
    }

    public function states(): int
    {
        return $this->memory ? $this->market->m * $this->market->m : 1;
    }

    /** The state as shop $i sees it: (its own last price, its rival's last price). */
    public function stateOf(int $own, int $rival): int
    {
        return $this->memory ? $own * $this->market->m + $rival : 0;
    }

    public function rand(): int
    {
        // Schrage's method keeps every intermediate value below 2^31, so this also works where PHP integers are 32-bit.
        $x = 48271 * ($this->rng % 44488) - 3399 * intdiv($this->rng, 44488);
        $this->rng = $x > 0 ? $x : $x + self::MOD;
        return $this->rng;
    }

    public static function argmax(array $row, int $from = 0, ?int $m = null): int
    {
        $m ??= count($row);
        $best = 0;
        $bv = $row[$from];
        for ($a = 1; $a < $m; $a++) {
            if ($row[$from + $a] > $bv) {
                $bv = $row[$from + $a];
                $best = $a;
            }
        }
        return $best;
    }

    /** Runs up to $n more rounds of learning (fewer if it converges). Returns the number of rounds run. */
    public function train(int $n): int
    {
        if ($this->converged || $this->t >= $this->maxSteps) {
            return 0;
        }
        $m = $this->market->m;
        $P = $this->market->profit;
        $mem = $this->memory;
        $alpha = $this->alpha;
        $keep = 1.0 - $alpha;
        $delta = $this->delta;
        $decay = exp(-$this->beta);
        $q0 = $this->q[0];
        $q1 = $this->q[1];
        $g0 = $this->greedy[0];
        $g1 = $this->greedy[1];
        [$a0, $a1] = $this->last;
        $x = $this->rng;
        $eps = $this->eps;
        $t = $this->t;
        $stable = $this->stable;
        $window = $this->window;
        $stop = min($this->maxSteps, $t + $n);
        $start = $t;
        $limit = $eps * self::MOD;
        $bs0 = $this->blockSum[0];
        $bs1 = $this->blockSum[1];
        $bn = $this->blockN;
        $block = $this->block;
        $converged = false;
        while ($t < $stop) {
            $s0 = $mem ? $a0 * $m + $a1 : 0;
            $s1 = $mem ? $a1 * $m + $a0 : 0;
            // Shop 0 explores with probability eps, else plays its best known price (inlined generator, see rand()).
            $x = 48271 * ($x % 44488) - 3399 * intdiv($x, 44488);
            if ($x <= 0) $x += self::MOD;
            if ($x < $limit) {
                $x = 48271 * ($x % 44488) - 3399 * intdiv($x, 44488);
                if ($x <= 0) $x += self::MOD;
                $b0 = $x % $m;
            } else {
                $b0 = $g0[$s0];
            }
            $x = 48271 * ($x % 44488) - 3399 * intdiv($x, 44488);
            if ($x <= 0) $x += self::MOD;
            if ($x < $limit) {
                $x = 48271 * ($x % 44488) - 3399 * intdiv($x, 44488);
                if ($x <= 0) $x += self::MOD;
                $b1 = $x % $m;
            } else {
                $b1 = $g1[$s1];
            }
            $n0 = $mem ? $b0 * $m + $b1 : 0;
            $n1 = $mem ? $b1 * $m + $b0 : 0;
            $changed = false;
            // Shop 0 learns.
            $i = $s0 * $m + $b0;
            $old = $q0[$i];
            $v = $keep * $old + $alpha * ($P[$b0 * $m + $b1] + $delta * $q0[$n0 * $m + $g0[$n0]]);
            $q0[$i] = $v;
            $gi = $g0[$s0];
            if ($b0 === $gi) {
                if ($v < $old) {
                    $nb = self::argmax($q0, $s0 * $m, $m);
                    if ($nb !== $gi) { $g0[$s0] = $nb; $changed = true; }
                }
            } elseif ($v > $q0[$s0 * $m + $gi]) {
                $g0[$s0] = $b0;
                $changed = true;
            }
            // Shop 1 learns.
            $i = $s1 * $m + $b1;
            $old = $q1[$i];
            $v = $keep * $old + $alpha * ($P[$b1 * $m + $b0] + $delta * $q1[$n1 * $m + $g1[$n1]]);
            $q1[$i] = $v;
            $gi = $g1[$s1];
            if ($b1 === $gi) {
                if ($v < $old) {
                    $nb = self::argmax($q1, $s1 * $m, $m);
                    if ($nb !== $gi) { $g1[$s1] = $nb; $changed = true; }
                }
            } elseif ($v > $q1[$s1 * $m + $gi]) {
                $g1[$s1] = $b1;
                $changed = true;
            }
            $a0 = $b0;
            $a1 = $b1;
            $t++;
            $eps *= $decay;
            $limit = $eps * self::MOD;
            $stable = $changed ? 0 : $stable + 1;
            $bs0 += $b0;
            $bs1 += $b1;
            if (++$bn === $block) {
                $this->trace[] = [round($bs0 / $block, 3), round($bs1 / $block, 3)];
                $bs0 = $bs1 = $bn = 0;
            }
            if ($stable >= $window) {
                $converged = true;
                break;
            }
        }
        $this->q = [$q0, $q1];
        $this->greedy = [$g0, $g1];
        $this->last = [$a0, $a1];
        $this->rng = $x;
        $this->eps = $eps;
        $this->t = $t;
        $this->stable = $stable;
        $this->converged = $converged;
        $this->blockSum = [$bs0, $bs1];
        $this->blockN = $bn;
        return $t - $start;
    }

    public function done(): bool
    {
        return $this->converged || $this->t >= $this->maxSteps;
    }

    /** Best known price of shop $i given (own, rival) last prices. */
    public function act(int $i, int $own, int $rival): int
    {
        return $this->greedy[$i][$this->stateOf($own, $rival)];
    }

    /**
     * With exploration switched off, where do the two shops end up? Plays both greedy policies from the last prices
     * until a pair of prices repeats, and returns that cycle with the shops' average profits on it.
     */
    public function outcome(?array $from = null): array
    {
        [$a0, $a1] = $from ?? $this->last;
        $seen = [];
        $path = [];
        while (!isset($seen[$a0 * 1000 + $a1])) {
            $seen[$a0 * 1000 + $a1] = count($path);
            $path[] = [$a0, $a1];
            [$a0, $a1] = [$this->act(0, $a0, $a1), $this->act(1, $a1, $a0)];
        }
        $cycle = array_slice($path, $seen[$a0 * 1000 + $a1]);
        return $this->describe($cycle);
    }

    public function describe(array $cycle): array
    {
        $mk = $this->market;
        $m = $mk->m;
        $pr = [0.0, 0.0];
        $pp = [0.0, 0.0];
        foreach ($cycle as [$a0, $a1]) {
            $pr[0] += $mk->profit[$a0 * $m + $a1];
            $pr[1] += $mk->profit[$a1 * $m + $a0];
            $pp[0] += $mk->prices[$a0];
            $pp[1] += $mk->prices[$a1];
        }
        $k = count($cycle);
        $profit = ($pr[0] + $pr[1]) / (2 * $k);
        return [
            'cycle' => $cycle,
            'length' => $k,
            'price' => [$pp[0] / $k, $pp[1] / $k],
            'profit' => [$pr[0] / $k, $pr[1] / $k],
            'gain' => $mk->gain($profit),
        ];
    }

    /**
     * The test economists use for collusion: in the long-run cycle, shop 0 secretly undercuts once (to the price that
     * makes the most profit this round against the rival's current price), then both go back to their learned rules.
     * Returns the prices round by round: before, the cut, and the 15 rounds after.
     */
    public function impulse(int $rounds = 15): array
    {
        $out = $this->outcome();
        [$a0, $a1] = $out['cycle'][0];
        $mk = $this->market;
        $m = $mk->m;
        $path = [[$a0, $a1]];
        // The undercut: the one-round best response to the rival's next price (the rival does not know it is coming).
        $r1 = $this->act(1, $a1, $a0);
        $d0 = $mk->bestResponse[$r1];
        $normal0 = $this->act(0, $a0, $a1);
        [$a0, $a1] = [$d0, $r1];
        $path[] = [$a0, $a1];
        for ($k = 0; $k < $rounds; $k++) {
            [$a0, $a1] = [$this->act(0, $a0, $a1), $this->act(1, $a1, $a0)];
            $path[] = [$a0, $a1];
        }
        // Was the cut worth it for shop 0? Discounted profit along the path vs simply staying on the cycle.
        $dev = 0.0;
        $stay = 0.0;
        $cyc = $out['cycle'];
        $L = count($cyc);
        for ($k = 1; $k < count($path); $k++) {
            $w = $this->delta ** ($k - 1);
            $dev += $w * $mk->profit[$path[$k][0] * $m + $path[$k][1]];
            [$c0, $c1] = $cyc[$k % $L];
            $stay += $w * $mk->profit[$c0 * $m + $c1];
        }
        $punished = $mk->prices[$path[2][1]] < $mk->prices[$cyc[2 % $L][1]] - 1e-9;
        $back = null;
        $onCycle = [];
        foreach ($cyc as [$c0, $c1]) {
            $onCycle[$c0 * 1000 + $c1] = true;
        }
        for ($k = 2; $k < count($path); $k++) {
            if (isset($onCycle[$path[$k][0] * 1000 + $path[$k][1]])) {
                $back = $k - 1;
                break;
            }
        }
        return [
            'path' => $path,
            'normal' => $normal0,
            'cut' => $d0,
            'punished' => $punished,
            'back_after' => $back,
            'gain_from_cut' => $dev - $stay,
        ];
    }

    public function toArray(): array
    {
        return [
            'seed' => $this->seed, 'alpha' => $this->alpha, 'beta' => $this->beta, 'delta' => $this->delta,
            'memory' => $this->memory, 'window' => $this->window, 'maxSteps' => $this->maxSteps, 'block' => $this->block,
            'q' => $this->q, 'greedy' => $this->greedy, 'last' => $this->last, 't' => $this->t, 'stable' => $this->stable,
            'converged' => $this->converged, 'eps' => $this->eps, 'rng' => $this->rng, 'trace' => $this->trace,
            'blockSum' => $this->blockSum, 'blockN' => $this->blockN,
        ];
    }

    public static function fromArray(Market $market, array $a): self
    {
        $s = new self($market, $a['seed'], $a['alpha'], $a['beta'], $a['delta'], $a['memory'], $a['window'],
            $a['maxSteps'], $a['block']);
        foreach (['q', 'greedy', 'last', 't', 'stable', 'converged', 'eps', 'rng', 'trace', 'blockSum', 'blockN'] as $k) {
            $s->$k = $a[$k];
        }
        return $s;
    }
}
