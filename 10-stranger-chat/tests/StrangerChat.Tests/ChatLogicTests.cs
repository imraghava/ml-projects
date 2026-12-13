using StrangerChat.Chat;
using StrangerChat.Safety;

namespace StrangerChat.Tests;

public class MatchMakerTests
{
    [Fact]
    public void First_person_waits_and_second_person_is_paired_with_them()
    {
        var m = new MatchMaker();
        Assert.Null(m.Join("alice"));
        Assert.Equal("alice", m.Join("bob"));
        Assert.Equal("bob", m.PartnerOf("alice"));
        Assert.Equal("alice", m.PartnerOf("bob"));
        Assert.Equal(0, m.Waiting);
    }

    [Fact]
    public void Nobody_is_paired_with_themselves()
    {
        var m = new MatchMaker();
        Assert.Null(m.Join("alice"));
        Assert.Null(m.Join("alice"));
        Assert.Equal(1, m.Waiting);
    }

    [Fact]
    public void Leaving_frees_the_partner_and_people_are_served_in_order()
    {
        var m = new MatchMaker();
        m.Join("alice");
        m.Join("bob");
        Assert.Null(m.Join("carol"));          // carol waits
        Assert.Equal("bob", m.Leave("alice"));  // bob is told alice left
        Assert.Null(m.PartnerOf("bob"));
        Assert.Equal("carol", m.Join("bob"));   // bob meets carol, who was first in line
        Assert.Null(m.Leave("nobody"));
    }
}

public class RateLimiterTests
{
    private sealed class ManualClock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = DateTimeOffset.UnixEpoch;
        public override DateTimeOffset GetUtcNow() => Now;
    }

    [Fact]
    public void Allows_a_burst_then_blocks_until_the_window_passes()
    {
        var clock = new ManualClock();
        var limiter = new RateLimiter(3, TimeSpan.FromSeconds(5), clock);
        Assert.True(limiter.TryAcquire("a"));
        Assert.True(limiter.TryAcquire("a"));
        Assert.True(limiter.TryAcquire("a"));
        Assert.False(limiter.TryAcquire("a"));
        Assert.True(limiter.TryAcquire("b"));   // other people aren't affected
        clock.Now += TimeSpan.FromSeconds(5);
        Assert.True(limiter.TryAcquire("a"));
    }
}

public class PrivacyGuardTests
{
    [Theory]
    [InlineData("add me on www.instagram.com/sam_99", "add me on [link hidden]")]
    [InlineData("go to https://bit.ly/x1y2 now", "go to [link hidden] now")]
    [InlineData("check example.com", "check [link hidden]")]
    [InlineData("mail me at sam.lee@example.co.uk", "mail me at [hidden]")]
    [InlineData("call me +1 (312) 555-0199", "call me [hidden]")]
    [InlineData("text 312-555-0199 ok", "text [hidden] ok")]
    public void Hides_contact_details(string input, string expected)
    {
        var (text, changed) = PrivacyGuard.Mask(input);
        Assert.Equal(expected, text);
        Assert.True(changed);
    }

    [Theory]
    [InlineData("I'm 25, how about you?")]
    [InlineData("the match ended 3-2 in 2024")]
    [InlineData("hello there. how are you?")]
    public void Leaves_normal_messages_alone(string input)
    {
        var (text, changed) = PrivacyGuard.Mask(input);
        Assert.Equal(input, text);
        Assert.False(changed);
    }
}

public class TextCleanerTests
{
    [Theory]
    [InlineData("hey! Toronto 🇨🇦 you?", "hey! Toronto you?")]
    [InlineData("lol 😂😂 nice", "lol nice")]
    [InlineData("see www.example.com and mail a.b@example.org", "see and mail")]
    [InlineData("call 312-555-0199 now", "call now")]
    [InlineData("  lots   of   space ", "lots of space")]
    public void Removes_what_the_model_should_not_judge(string input, string expected) =>
        Assert.Equal(expected, TextCleaner.ForModel(input));
}

public class MessageDataTests
{
    [Fact]
    public void Reads_quoted_csv_with_commas_in_the_text()
    {
        var path = Path.GetTempFileName();
        File.WriteAllText(path, "\"Text\",\"Label\",\"Source\"\n\"hi, how are you?\",\"Safe\",\"sms\"\n\"buy now\",\"Spam\",\"sms\"\n");
        var rows = MessageData.Load(path);
        Assert.Equal(2, rows.Count);
        Assert.Equal(new MessageRow("hi, how are you?", "Safe", "sms"), rows[0]);
        File.Delete(path);
    }

    [Fact]
    public void Split_keeps_every_label_in_both_parts()
    {
        var rows = Enumerable.Range(0, 100).Select(i => new MessageRow($"m{i}", i < 90 ? "Safe" : "Spam", "x")).ToList();
        var (train, test) = ModelTrainer.Split(rows);
        Assert.Equal(80, train.Count);
        Assert.Equal(20, test.Count);
        Assert.Equal(2, test.Count(r => r.Label == "Spam"));
        Assert.Empty(train.Select(r => r.Text).Intersect(test.Select(r => r.Text)));
    }
}
