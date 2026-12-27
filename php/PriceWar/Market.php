<?php
declare(strict_types=1);

namespace PriceWar;

/**
 * The market: two shops sell similar products (logit demand, as in Calvano, Calzolari, Denicolò and Pastorello,
 * "Artificial Intelligence, Algorithmic Pricing, and Collusion", American Economic Review 2020).
 *
 * Shop i sells q_i = e^((a - p_i)/mu) / (e^((a - p_1)/mu) + e^((a - p_2)/mu) + e^(a0/mu)) and earns (p_i - c) q_i.
 * The prices a shop may choose form a grid of m prices from a little below the competitive (Nash) price to a little
 * above the price a monopoly (or a cartel) would charge.
 */
final class Market
{
    public readonly float $nashPrice;
    public readonly float $monopolyPrice;
    public readonly float $nashProfit;
    public readonly float $monopolyProfit;
    /** @var float[] the price grid */
    public readonly array $prices;
    /** @var float[] flat m*m table: profit[own * m + rival] for the shop charging prices[own] */
    public readonly array $profit;
    /** @var int[] best response on the grid to each rival price index (one-shot, ignoring the future) */
    public readonly array $bestResponse;

    public function __construct(
        public readonly int $m = 15,
        public readonly float $cost = 1.0,
        public readonly float $quality = 2.0,
        public readonly float $outside = 0.0,
        public readonly float $mu = 0.25,
        public readonly float $xi = 0.1,
    ) {
        $this->nashPrice = $this->solveNash();
        $this->monopolyPrice = $this->solveMonopoly();
        $this->nashProfit = $this->profitAt($this->nashPrice, $this->nashPrice);
        $this->monopolyProfit = $this->profitAt($this->monopolyPrice, $this->monopolyPrice);
        $lo = $this->nashPrice - $xi * ($this->monopolyPrice - $this->nashPrice);
        $hi = $this->monopolyPrice + $xi * ($this->monopolyPrice - $this->nashPrice);
        $prices = [];
        for ($i = 0; $i < $m; $i++) {
            $prices[] = $lo + ($hi - $lo) * $i / ($m - 1);
        }
        $this->prices = $prices;
        $profit = [];
        foreach ($prices as $own) {
            foreach ($prices as $rival) {
                // Rounded so that native PHP and PHP in WebAssembly (different maths libraries) agree to the last bit.
                $profit[] = round($this->profitAt($own, $rival), 10);
            }
        }
        $this->profit = $profit;
        $best = [];
        for ($j = 0; $j < $m; $j++) {
            $b = 0;
            for ($i = 1; $i < $m; $i++) {
                if ($profit[$i * $m + $j] > $profit[$b * $m + $j]) {
                    $b = $i;
                }
            }
            $best[] = $b;
        }
        $this->bestResponse = $best;
    }

    /** Share of customers who buy from the shop charging $own when the other charges $rival. */
    public function demand(float $own, float $rival): float
    {
        $eo = exp(($this->quality - $own) / $this->mu);
        $er = exp(($this->quality - $rival) / $this->mu);
        return $eo / ($eo + $er + exp($this->outside / $this->mu));
    }

    public function profitAt(float $own, float $rival): float
    {
        return ($own - $this->cost) * $this->demand($own, $rival);
    }

    /** Profit gain: 0 = competitive (Nash) profit, 1 = monopoly profit. */
    public function gain(float $profit): float
    {
        return ($profit - $this->nashProfit) / ($this->monopolyProfit - $this->nashProfit);
    }

    /** Continuous best response: the logit first-order condition p - c = mu / (1 - q), solved by fixed-point iteration. */
    public function bestResponseTo(float $rival): float
    {
        $p = $this->cost + $this->mu;
        for ($k = 0; $k < 200; $k++) {
            $next = $this->cost + $this->mu / (1.0 - $this->demand($p, $rival));
            if (abs($next - $p) < 1e-13) {
                return $next;
            }
            $p = $next;
        }
        return $p;
    }

    private function solveNash(): float
    {
        $p = $this->cost + $this->mu;
        for ($k = 0; $k < 500; $k++) {
            $next = $this->bestResponseTo($p);
            if (abs($next - $p) < 1e-12) {
                return $next;
            }
            $p = $next;
        }
        return $p;
    }

    /** The common price that maximises the two shops' joint profit (golden-section search). */
    private function solveMonopoly(): float
    {
        $f = fn (float $p): float => 2.0 * $this->profitAt($p, $p);
        $a = $this->cost;
        $b = $this->cost + 10 * $this->mu + $this->quality;
        $g = (sqrt(5.0) - 1) / 2;
        $c = $b - $g * ($b - $a);
        $d = $a + $g * ($b - $a);
        while ($b - $a > 1e-12) {
            if ($f($c) > $f($d)) {
                $b = $d;
            } else {
                $a = $c;
            }
            $c = $b - $g * ($b - $a);
            $d = $a + $g * ($b - $a);
        }
        return ($a + $b) / 2;
    }

    /** Index of the grid price closest to $p. */
    public function nearest(float $p): int
    {
        $best = 0;
        foreach ($this->prices as $i => $q) {
            if (abs($q - $p) < abs($this->prices[$best] - $p)) {
                $best = $i;
            }
        }
        return $best;
    }

    public function summary(): array
    {
        return [
            'm' => $this->m, 'cost' => $this->cost, 'quality' => $this->quality, 'outside' => $this->outside,
            'mu' => $this->mu, 'xi' => $this->xi,
            'nash_price' => round($this->nashPrice, 4), 'monopoly_price' => round($this->monopolyPrice, 4),
            'nash_profit' => round($this->nashProfit, 4), 'monopoly_profit' => round($this->monopolyProfit, 4),
            'prices' => array_map(fn ($p) => round($p, 4), $this->prices),
        ];
    }
}
