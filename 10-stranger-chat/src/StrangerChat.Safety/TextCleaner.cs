using System.Text.RegularExpressions;

namespace StrangerChat.Safety;

/// <summary>
/// Prepares text for the model, exactly the same way in training and in the live chat.
///
/// Emoji, links, emails and phone numbers are removed, so the model judges only the words.
/// Two lessons from testing led to this:
/// - In the tweet data, emoji appear mostly in offensive tweets, so a model that saw them learned
///   "emoji = abuse" and blocked "hey! Toronto 🇨🇦".
/// - Links and contact details are better handled by simple rules (see <see cref="PrivacyGuard"/>).
/// </summary>
public static partial class TextCleaner
{
    // Emoji and pictographs: anything outside the basic plane (surrogate pairs), dingbats, symbols,
    // variation selectors and zero-width joiners.
    [GeneratedRegex(@"[\p{Cs}←-⯿️‍]")]
    private static partial Regex Symbols();

    [GeneratedRegex(@"\s+")]
    private static partial Regex Spaces();

    public static string ForModel(string text)
    {
        text = PrivacyGuard.EmailPattern.Replace(text, " ");
        text = PrivacyGuard.LinkPattern.Replace(text, " ");
        text = PrivacyGuard.PhonePattern.Replace(text, m => m.Value.Count(char.IsDigit) >= 7 ? " " : m.Value);
        text = Symbols().Replace(text, " ");
        return Spaces().Replace(text, " ").Trim();
    }
}
