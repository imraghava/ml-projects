namespace InterviewCoach;

/// <summary>Small deterministic random number generator (Mulberry32), so every training run gives the same numbers.</summary>
public sealed class Rng
{
    uint state;
    public Rng(uint seed) { state = seed; }

    public uint NextUInt()
    {
        state += 0x6D2B79F5u;
        uint z = state;
        z = (z ^ (z >> 15)) * (z | 1u);
        z ^= z + (z ^ (z >> 7)) * (z | 61u);
        return z ^ (z >> 14);
    }

    public double NextDouble() => NextUInt() / 4294967296.0;
    public int Next(int n) => (int)(NextDouble() * n);
    public bool Chance(double p) => NextDouble() < p;
    public T Pick<T>(IReadOnlyList<T> items) => items[Next(items.Count)];

    public void Shuffle<T>(IList<T> items)
    {
        for (int i = items.Count - 1; i > 0; i--)
        {
            int j = Next(i + 1);
            (items[i], items[j]) = (items[j], items[i]);
        }
    }
}
