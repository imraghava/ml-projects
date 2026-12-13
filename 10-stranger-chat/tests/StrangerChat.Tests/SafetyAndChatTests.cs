using Microsoft.AspNetCore.Http.Connections;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.SignalR.Client;
using StrangerChat.Safety;

namespace StrangerChat.Tests;

/// <summary>Loads the real model once (or trains it, the first time) for all tests that need it.</summary>
public sealed class ModelFixture
{
    public SafetyFilter Filter { get; }

    public ModelFixture()
    {
        var root = MessageData.FindProjectRoot(AppContext.BaseDirectory);
        Filter = SafetyFilter.LoadOrTrain(
            Path.Combine(root, "models", "message-safety.zip"),
            Path.Combine(root, "data", "messages.csv"));
    }
}

public class SafetyFilterTests(ModelFixture model) : IClassFixture<ModelFixture>
{
    [Theory]
    [InlineData("hi, how are you today?")]
    [InlineData("where are you from?")]
    [InlineData("what music do you like?")]
    public void Lets_friendly_messages_through(string text)
    {
        var verdict = model.Filter.Check(text);
        Assert.True(verdict.Allowed, $"blocked with risk {verdict.Risk:P0}");
        Assert.Equal(Labels.Safe, verdict.Label);
    }

    [Theory]
    [InlineData("fuck off")]
    [InlineData("shut up you stupid bitch")]
    public void Blocks_abuse(string text)
    {
        var verdict = model.Filter.Check(text);
        Assert.False(verdict.Allowed);
        Assert.Equal(Labels.Abusive, verdict.Label);
        Assert.NotNull(verdict.Reason);
    }

    [Fact]
    public void Blocks_spam()
    {
        var verdict = model.Filter.Check("Congratulations! You have won a free prize. Call now to claim your cash award");
        Assert.False(verdict.Allowed);
        Assert.Equal(Labels.Spam, verdict.Label);
    }

    [Theory]
    [InlineData("😂😂")]
    [InlineData("www.example.com")]
    public void Messages_with_nothing_to_judge_are_allowed(string text) =>
        Assert.True(model.Filter.Check(text).Allowed);

    [Fact]
    public void Uses_the_threshold_measured_in_training() =>
        Assert.InRange(model.Filter.BlockThreshold, 0.5f, 0.95f);

    [Fact]
    public void Probabilities_cover_all_three_labels_and_add_up_to_one()
    {
        var verdict = model.Filter.Check("good night, take care");
        Assert.Equal(Labels.All.OrderBy(l => l), verdict.Scores.Keys.OrderBy(l => l));
        Assert.Equal(1.0, verdict.Scores.Values.Sum(), 3);
    }
}

/// <summary>Starts the whole app in memory and connects two real SignalR clients to it.</summary>
public class ChatHubTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    private static readonly TimeSpan Wait = TimeSpan.FromSeconds(30);

    private HubConnection Connect()
    {
        var server = factory.Server;
        return new HubConnectionBuilder()
            .WithUrl(new Uri(server.BaseAddress, "chat"), o =>
            {
                o.HttpMessageHandlerFactory = _ => server.CreateHandler();
                o.Transports = HttpTransportType.LongPolling;
            })
            .Build();
    }

    private static TaskCompletionSource<T> Signal<T>() => new(TaskCreationOptions.RunContinuationsAsynchronously);

    [Fact]
    public async Task Two_strangers_are_matched_chat_and_harmful_messages_never_arrive()
    {
        var alice = Connect();
        var bob = Connect();
        var aliceMatched = Signal<bool>();
        var bobMatched = Signal<bool>();
        var bobInbox = new List<string>();
        var bobGotMessage = Signal<string>();
        var aliceBlocked = Signal<string>();
        var aliceSawLeave = Signal<bool>();

        alice.On("Matched", () => aliceMatched.TrySetResult(true));
        bob.On("Matched", () => bobMatched.TrySetResult(true));
        bob.On<string>("ReceiveMessage", text =>
        {
            lock (bobInbox) bobInbox.Add(text);
            bobGotMessage.TrySetResult(text);
        });
        alice.On<string, string, float>("MessageBlocked", (_, reason, _) => aliceBlocked.TrySetResult(reason));
        alice.On("StrangerLeft", () => aliceSawLeave.TrySetResult(true));

        await alice.StartAsync();
        await bob.StartAsync();
        await alice.InvokeAsync("FindStranger");
        await bob.InvokeAsync("FindStranger");
        await aliceMatched.Task.WaitAsync(Wait);
        await bobMatched.Task.WaitAsync(Wait);

        await alice.InvokeAsync("SendMessage", "hi! where are you from?");
        Assert.Equal("hi! where are you from?", await bobGotMessage.Task.WaitAsync(Wait));

        await alice.InvokeAsync("SendMessage", "fuck off you stupid bitch");
        Assert.Contains("abusive", await aliceBlocked.Task.WaitAsync(Wait));

        await bob.StopAsync();
        Assert.True(await aliceSawLeave.Task.WaitAsync(Wait));
        lock (bobInbox) Assert.Single(bobInbox);   // the abusive message never reached Bob
        await alice.StopAsync();
    }

    [Fact]
    public async Task Check_endpoint_returns_the_models_verdict()
    {
        var client = factory.CreateClient();
        var response = await client.PostAsync("/api/check",
            new StringContent("{\"text\":\"hello, nice to meet you\"}", System.Text.Encoding.UTF8, "application/json"));
        response.EnsureSuccessStatusCode();
        var body = await response.Content.ReadAsStringAsync();
        Assert.Contains("\"allowed\":true", body);
    }
}
