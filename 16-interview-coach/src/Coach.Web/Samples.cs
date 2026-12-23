namespace InterviewCoach.Web;

/// <summary>Example answers to try (written for the demo; not part of the training, dev or test data).</summary>
public static class Samples
{
    public static readonly (string Name, string Question, string Text)[] All =
    {
        ("Strong answer", "Tell me about a time you solved a difficult problem.",
            "Last spring I was a backend developer at a small travel company. Our booking site slowed to a crawl every Monday morning, when most customers logged in. " +
            "My job was to find the cause and fix it before the summer rush. " +
            "I started by recording every slow request for a week. I found that one search query was scanning the whole bookings table, so I added an index and rewrote the query. " +
            "I also set up an alert that warned us when pages took longer than two seconds. " +
            "As a result, the average page load went from eight seconds to under one second, and Monday complaints stopped completely."),
        ("No result", "Describe a time you improved a process.",
            "At my last job, expense reports took weeks to get approved. " +
            "I was asked to make the process faster. " +
            "I interviewed the managers who approved the reports and mapped every step. " +
            "Then I suggested a simple online form that sent each report straight to the right manager."),
        ("Too much \"we\"", "Tell me about a project you're proud of.",
            "Our team was building a new mobile app for a grocery chain. " +
            "We had to launch it in time for the holiday season. " +
            "We planned the features together and we split the work into two-week sprints. " +
            "We tested it with fifty customers and we fixed the biggest problems. " +
            "We launched on time and the app got over ten thousand downloads in the first month."),
        ("Long background", "Tell me about a time you handled a conflict.",
            "So, this was at a marketing agency where I worked for about three years. " +
            "It was a busy place with a lot of clients and a lot of deadlines. " +
            "Our team had six people, and we all sat in the same room. " +
            "Two of my teammates disagreed about who owned the client reports, and the meetings were getting tense. " +
            "I asked them both to lunch and we agreed on who would own each report. " +
            "After that the meetings were calm again."),
    };
}
