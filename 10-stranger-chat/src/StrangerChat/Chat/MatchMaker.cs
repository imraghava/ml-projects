namespace StrangerChat.Chat;

/// <summary>
/// Pairs strangers up. People wait in a first-come, first-served line; when a second person
/// arrives, the two at the front are paired. Everything lives in memory: no accounts, no history.
/// </summary>
public sealed class MatchMaker
{
    private readonly Lock _gate = new();
    private readonly LinkedList<string> _waiting = new();
    private readonly Dictionary<string, string> _partners = new();

    /// <summary>Puts <paramref name="id"/> in line. Returns the partner's id if a match was made, otherwise null.</summary>
    public string? Join(string id)
    {
        lock (_gate)
        {
            if (_partners.TryGetValue(id, out var current)) return current;
            _waiting.Remove(id);
            var other = _waiting.First;
            if (other is null)
            {
                _waiting.AddLast(id);
                return null;
            }
            _waiting.RemoveFirst();
            _partners[id] = other.Value;
            _partners[other.Value] = id;
            return other.Value;
        }
    }

    /// <summary>Takes <paramref name="id"/> out of line or out of its chat. Returns the partner left behind, if any.</summary>
    public string? Leave(string id)
    {
        lock (_gate)
        {
            _waiting.Remove(id);
            if (!_partners.Remove(id, out var partner)) return null;
            _partners.Remove(partner);
            return partner;
        }
    }

    public string? PartnerOf(string id)
    {
        lock (_gate)
        {
            return _partners.GetValueOrDefault(id);
        }
    }

    public int Waiting
    {
        get { lock (_gate) { return _waiting.Count; } }
    }

    public int Chatting
    {
        get { lock (_gate) { return _partners.Count; } }
    }
}
