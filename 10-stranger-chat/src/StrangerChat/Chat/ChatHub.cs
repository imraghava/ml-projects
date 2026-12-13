using Microsoft.AspNetCore.SignalR;
using StrangerChat.Safety;

namespace StrangerChat.Chat;

/// <summary>
/// The real-time chat, built on SignalR (WebSockets). Each browser tab is one connection.
///
/// Browser calls the server:  FindStranger, SendMessage, Typing, Leave, Report
/// Server calls the browser:  Waiting, Matched, ReceiveMessage, MessageSent, MessageBlocked,
///                            StrangerTyping, StrangerLeft, Notice, OnlineCount
/// </summary>
public sealed class ChatHub(
    MatchMaker matches,
    RateLimiter limiter,
    SafetyFilter safety,
    OnlineCounter online,
    ILogger<ChatHub> log) : Hub
{
    public const int MaxLength = 500;

    private string Me => Context.ConnectionId;

    public override async Task OnConnectedAsync()
    {
        await Clients.All.SendAsync("OnlineCount", online.Increment());
        await base.OnConnectedAsync();
    }

    public override async Task OnDisconnectedAsync(Exception? exception)
    {
        await LeaveCurrentChat();
        limiter.Forget(Me);
        await Clients.All.SendAsync("OnlineCount", online.Decrement());
        await base.OnDisconnectedAsync(exception);
    }

    /// <summary>Start a chat with a random stranger (also used for "Next").</summary>
    public async Task FindStranger()
    {
        await LeaveCurrentChat();
        var partner = matches.Join(Me);
        if (partner is null)
        {
            await Clients.Caller.SendAsync("Waiting");
            return;
        }
        await Clients.Client(partner).SendAsync("Matched");
        await Clients.Caller.SendAsync("Matched");
    }

    public async Task SendMessage(string text)
    {
        text = (text ?? "").Trim();
        if (text.Length == 0) return;

        var partner = matches.PartnerOf(Me);
        if (partner is null)
        {
            await Clients.Caller.SendAsync("Notice", "You're not chatting with anyone yet.");
            return;
        }
        if (text.Length > MaxLength)
        {
            await Clients.Caller.SendAsync("MessageBlocked", text[..MaxLength], $"Messages can be up to {MaxLength} characters.", 0f);
            return;
        }
        if (!limiter.TryAcquire(Me))
        {
            await Clients.Caller.SendAsync("MessageBlocked", text, "You're sending messages too fast. Wait a moment.", 0f);
            return;
        }

        // 1. The ML.NET model checks the message before the other person can see it.
        var verdict = safety.Check(text);
        if (!verdict.Allowed)
        {
            // Log the decision, never the message itself: chats stay private.
            log.LogInformation("Blocked a message as {Label} (risk {Risk:P0})", verdict.Label, verdict.Risk);
            await Clients.Caller.SendAsync("MessageBlocked", text, verdict.Reason, verdict.Risk);
            return;
        }

        // 2. Simple rules hide links, emails and phone numbers.
        var (safeText, hidden) = PrivacyGuard.Mask(text);
        await Clients.Client(partner).SendAsync("ReceiveMessage", safeText);
        await Clients.Caller.SendAsync("MessageSent", safeText, hidden);
    }

    public async Task Typing()
    {
        var partner = matches.PartnerOf(Me);
        if (partner is not null) await Clients.Client(partner).SendAsync("StrangerTyping");
    }

    public Task Leave() => LeaveCurrentChat();

    public async Task Report()
    {
        log.LogWarning("A user reported their chat partner");
        await LeaveCurrentChat();
        await Clients.Caller.SendAsync("Notice", "Thanks for reporting. That chat has been ended.");
    }

    private async Task LeaveCurrentChat()
    {
        var partner = matches.Leave(Me);
        if (partner is not null) await Clients.Client(partner).SendAsync("StrangerLeft");
    }
}
