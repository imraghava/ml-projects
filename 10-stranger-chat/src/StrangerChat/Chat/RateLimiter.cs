using System.Collections.Concurrent;

namespace StrangerChat.Chat;

/// <summary>Stops message flooding: at most <c>maxMessages</c> per person in any <c>window</c>.</summary>
public sealed class RateLimiter(int maxMessages, TimeSpan window, TimeProvider clock)
{
    private readonly ConcurrentDictionary<string, Queue<DateTimeOffset>> _sent = new();

    public RateLimiter() : this(5, TimeSpan.FromSeconds(5), TimeProvider.System) { }

    public bool TryAcquire(string id)
    {
        var now = clock.GetUtcNow();
        var times = _sent.GetOrAdd(id, _ => new Queue<DateTimeOffset>());
        lock (times)
        {
            while (times.Count > 0 && now - times.Peek() >= window) times.Dequeue();
            if (times.Count >= maxMessages) return false;
            times.Enqueue(now);
            return true;
        }
    }

    public void Forget(string id) => _sent.TryRemove(id, out _);
}

/// <summary>How many people have the page open right now.</summary>
public sealed class OnlineCounter
{
    private int _count;
    public int Increment() => Interlocked.Increment(ref _count);
    public int Decrement() => Interlocked.Decrement(ref _count);
    public int Current => Volatile.Read(ref _count);
}
