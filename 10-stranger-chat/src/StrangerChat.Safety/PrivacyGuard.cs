using System.Text.RegularExpressions;

namespace StrangerChat.Safety;

/// <summary>
/// Hides links, email addresses and phone numbers, so strangers can't trade contact details
/// or send someone to a phishing page. Simple rules are the right tool here: no ML needed.
/// </summary>
public static partial class PrivacyGuard
{
    public const string Hidden = "[hidden]";
    public const string LinkHidden = "[link hidden]";

    [GeneratedRegex(@"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|co|me|ly|gg|xyz|info|biz|link|app)\b(?:/\S*)?", RegexOptions.IgnoreCase)]
    private static partial Regex Link();

    [GeneratedRegex(@"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")]
    private static partial Regex Email();

    [GeneratedRegex(@"\+?\d[\d\s().-]{5,}\d")]
    private static partial Regex Phone();

    internal static Regex LinkPattern => Link();
    internal static Regex EmailPattern => Email();
    internal static Regex PhonePattern => Phone();

    /// <summary>Returns the message with contact details replaced, and whether anything was hidden.</summary>
    public static (string Text, bool Changed) Mask(string text)
    {
        var masked = Email().Replace(text, Hidden);
        masked = Link().Replace(masked, LinkHidden);
        masked = Phone().Replace(masked, m => m.Value.Count(char.IsDigit) >= 7 ? Hidden : m.Value);
        return (masked, masked != text);
    }
}
