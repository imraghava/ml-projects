namespace InterviewCoach;

/// <summary>
/// Writes SYNTHETIC labelled interview answers for training: sentence templates for each STAR part, filled from
/// small lists of jobs, problems, actions and outcomes. Real answers are messier; the model is tested only on
/// hand-written answers (data/test_answers.txt) that share no sentences with these templates.
/// </summary>
public static class Generator
{
    sealed record Scene(string Role, string Place, string Problem, string Goal, string[] Actions, string Metric, string Who);

    static readonly Scene[] Scenes =
    {
        new("software engineer", "a fintech startup", "our payment service was timing out at peak hours", "bring the error rate down",
            new[] { "profiled the slowest database queries", "added a cache in front of the account lookups", "moved the reports to a nightly job", "wrote load tests that ran before each release" },
            "timeouts", "the payments team"),
        new("support lead", "a software company", "customers were waiting days for a reply", "cut our response time",
            new[] { "sorted a month of tickets by topic", "wrote templates for the ten most common questions", "set up a rotation so someone always watched the queue", "trained two new agents on the billing questions" },
            "response time", "our customers"),
        new("store manager", "a clothing store", "sales had been falling for two quarters", "turn sales around before the holidays",
            new[] { "talked to customers who left without buying", "rearranged the floor so new arrivals were at the front", "changed the staff schedule to match the busy hours", "started a weekly target for each shift" },
            "sales", "the district manager"),
        new("nurse", "a children's hospital", "medication errors were happening during shift changes", "make handovers safer",
            new[] { "observed several handovers to see where things went wrong", "created a one-page checklist for each patient", "asked the night team for feedback on the checklist", "ran short training sessions on the new process" },
            "medication errors", "the head nurse"),
        new("teacher", "a public middle school", "many students were reading below grade level", "raise reading scores this year",
            new[] { "tested every student to find their level", "set up small reading groups by level", "invited parents to a reading night", "tracked progress every two weeks" },
            "reading scores", "the principal"),
        new("data analyst", "an online retailer", "nobody trusted the weekly sales dashboard", "make the numbers reliable",
            new[] { "traced each number back to its source table", "fixed two joins that were double counting orders", "added automatic checks that flagged missing data", "documented every metric in plain language" },
            "data errors", "the leadership team"),
        new("project manager", "a construction firm", "the project was six weeks behind schedule", "finish on the original date",
            new[] { "met with each subcontractor to rebuild the schedule", "added a second crew for the weekend work", "set up a daily fifteen-minute check-in", "negotiated faster delivery with our main supplier" },
            "the delay", "the client"),
        new("sales representative", "a medical device company", "a key hospital account was about to cancel", "keep the account",
            new[] { "visited the hospital to understand their complaints", "arranged extra training for their staff", "worked out a new service plan with my manager", "followed up every week for two months" },
            "the contract value", "the hospital"),
        new("accountant", "a manufacturing company", "month-end close was taking twelve days", "shorten the close",
            new[] { "mapped every step of the close process", "automated the bank reconciliations", "moved some accruals earlier in the month", "set clear deadlines for each department" },
            "close time", "the controller"),
        new("marketing coordinator", "a nonprofit", "our donation emails were barely being opened", "get more people to read and give",
            new[] { "tested different subject lines on small groups", "shortened the emails to one clear story", "segmented the list by how people had given before", "added a simple donate button at the top" },
            "open rate", "the executive director"),
        new("warehouse supervisor", "a distribution center", "too many orders were shipping late", "get orders out on time",
            new[] { "timed each step from picking to packing", "moved the fastest-selling items closer to packing", "cross-trained the team on two stations each", "posted the daily numbers on a board" },
            "late shipments", "the operations manager"),
        new("IT administrator", "a law firm", "people kept getting locked out of their accounts", "reduce the lockouts",
            new[] { "reviewed the login logs for patterns", "rolled out a self-service password reset", "sent a short guide to every employee", "adjusted the lockout policy with the security team" },
            "lockouts", "the partners"),
        new("product manager", "a mobile app company", "users were dropping off after the first day", "improve early retention",
            new[] { "interviewed users who had stopped using the app", "simplified the sign-up flow", "added reminders for people who hadn't come back", "ran an experiment on the new welcome screen" },
            "day-seven retention", "the founders"),
        new("restaurant manager", "a family restaurant", "online reviews kept mentioning slow service", "speed up service without hiring",
            new[] { "watched the kitchen during the dinner rush", "changed how tickets were passed to the line", "gave each server a smaller section", "added a short pre-shift meeting" },
            "wait times", "the owner"),
        new("research assistant", "a university lab", "our experiment results could not be reproduced", "find the source of the variation",
            new[] { "repeated the experiment with fixed settings", "logged every step in a shared notebook", "compared the results from each machine", "worked with the technician to recalibrate the equipment" },
            "variation", "my supervisor"),
        new("HR generalist", "a logistics company", "new hires were leaving in their first month", "improve onboarding",
            new[] { "surveyed people who had left recently", "built a two-week onboarding plan", "paired every new hire with a buddy", "checked in with new hires at thirty days" },
            "early turnover", "the HR director"),
        new("bank teller", "a community bank", "a customer was upset about an unexpected fee", "resolve the complaint",
            new[] { "listened to the whole story without interrupting", "reviewed the account history with her", "explained the fee and refunded it with my manager's approval", "set up an alert so it would not happen again" },
            "the complaint", "the customer"),
        new("team lead", "a design agency", "two designers on my team were in constant conflict", "get the team working together again",
            new[] { "met with each designer one on one", "agreed on clear ownership for each part of the project", "set up a short weekly review", "made sure both got credit in front of the client" },
            "missed deadlines", "the account director"),
        new("intern", "an energy company", "the field reports were being typed up by hand", "speed up the reporting",
            new[] { "built a simple form the crews could fill in on a tablet", "tested it with two crews", "fixed the issues they found", "showed the rest of the team how to use it" },
            "reporting time", "my manager"),
        new("student", "my university", "our group project was falling apart a week before the deadline", "deliver the project on time",
            new[] { "called a meeting to divide the remaining work", "took over the part that was furthest behind", "set up a shared tracker", "reviewed everyone's work the night before" },
            "our grade", "the professor"),
        new("customer success manager", "a SaaS company", "a large client was not using most of the product", "increase their usage before renewal",
            new[] { "reviewed which features they used", "ran workshops with their team", "sent a monthly report on the value they were getting", "connected them with our product team" },
            "usage", "the client"),
        new("pharmacist", "a retail pharmacy", "prescriptions were piling up during lunch", "cut the waiting time",
            new[] { "looked at when prescriptions were arriving", "shifted one technician's break", "prepared refills the evening before", "set up text alerts for pickups" },
            "wait time", "the patients"),
        new("operations analyst", "an airline", "flights were often delayed by baggage loading", "reduce baggage delays",
            new[] { "followed the bags from check-in to the plane", "found that carts were waiting at the wrong gates", "changed the cart assignment rules", "shared a daily delay report with the ground crew" },
            "baggage delays", "the station manager"),
        new("volunteer coordinator", "a food bank", "we never had enough volunteers on weekends", "fill the weekend shifts",
            new[] { "called past volunteers to ask what would help", "created an online sign-up", "partnered with local schools and churches", "thanked every volunteer personally after their shift" },
            "empty shifts", "the director"),
        new("junior developer", "an e-commerce company", "the search results were often irrelevant", "make search more useful",
            new[] { "collected the searches that returned nothing", "added synonyms for the most common terms", "tuned the ranking with the product team", "set up a weekly report of failed searches" },
            "searches with no results", "the product owner"),
    };

    static readonly string[] Numbers = { "10", "12", "15", "18", "20", "25", "30", "35", "40", "45", "50", "60" };
    static readonly string[] Durations = { "two weeks", "a month", "three months", "six weeks", "one quarter", "the next year", "two months" };
    static readonly string[] When = { "Last year", "A couple of years ago", "In my previous role", "Early in my career", "At my last job", "Two years ago", "In my first year" };

    static readonly string[] SituationT =
    {
        "{when}, I was a {role} at {place}.",
        "I was working as a {role} at {place}.",
        "At {place}, {problem}.",
        "{when}, {problem}.",
        "When I joined {place} as a {role}, {problem}.",
        "I was a {role}, and {problem}.",
        "This was at {place}, where {problem}.",
        "The background is that {problem}.",
        "It started when {problem}.",
        "{when} at {place}, we had a real problem: {problem}.",
        "Our team at {place} had been struggling because {problem}.",
        "{problem}, and it was getting worse every week.",
        "There was a lot of pressure because {problem}.",
        "At the time I was the only {role} on the team.",
        "{who} had noticed that {problem}.",
    };

    static readonly string[] TaskT =
    {
        "My job was to {goal}.",
        "I was asked to {goal}.",
        "My manager asked me to {goal}.",
        "My goal was to {goal} within {dur}.",
        "I was responsible for finding a way to {goal}.",
        "As the {role}, it was my responsibility to {goal}.",
        "I needed to {goal} without adding cost.",
        "I had to {goal} before the end of the quarter.",
        "The task was to {goal}.",
        "I decided to take ownership and {goal}.",
        "I wanted to {goal}.",
        "{who} wanted us to {goal}, and I was put in charge.",
        "My role was to {goal} and keep everyone informed.",
        "The challenge for me was to {goal} in {dur}.",
    };

    static readonly string[] ActionT =
    {
        "I {act}.",
        "First, I {act}.",
        "I started by {act_ing}.",
        "Then I {act}.",
        "Next, I {act}.",
        "After that, I {act}.",
        "I also {act}.",
        "Finally, I {act}.",
        "To understand the problem, I {act}.",
        "I personally {act}.",
        "I took the lead and {act}.",
        "Once that was done, I {act}.",
        "I worked with {who} and {act}.",
        "On top of that, I {act}.",
        "We {act}.",
        "The first thing I did was {act_inf}.",
        "I spent the first week {act_ing}.",
    };

    static readonly string[] ResultT =
    {
        "As a result, {metric} dropped by {n} percent.",
        "As a result, {metric} improved by {n}%.",
        "Within {dur}, {metric} went down by {n} percent.",
        "In the end, we cut {metric} by {n}%.",
        "{metric} improved by {n} percent over {dur}.",
        "The result was a {n}% improvement in {metric}.",
        "{who} was very happy with the outcome.",
        "{who} told me it was the best result they had seen.",
        "We finished on time, and {who} renewed with us.",
        "Because of this, {metric} reached its best level in years.",
        "It saved the team about {n} hours a month.",
        "We hit the goal {dur} early.",
        "I learned how important it is to understand the problem before fixing it.",
        "Looking back, I learned to ask for help earlier.",
        "The process I set up is still used today.",
        "My manager asked me to train other teams on it.",
        "By the end of {dur}, {metric} was down {n} percent.",
        "Overall, {metric} fell from {n} to about half that.",
        "That experience taught me to always measure before and after.",
    };

    static readonly string[] OtherOpen =
    {
        "That's a great question.", "Sure, I can think of a good example.", "Okay, let me think about that.",
        "Yes, absolutely.", "Good question.", "Let me tell you about a time that comes to mind.",
        "One example comes to mind.", "Sure.", "Hmm, let me see.", "I'd love to talk about that.",
    };

    static readonly string[] OtherClose =
    {
        "I hope that answers your question.", "So that's the example I'd give.", "Happy to share more details.",
        "That's probably the best example I have.", "Does that make sense?", "So yeah, that was a good experience.",
        "I can go deeper into any part of that.", "Anyway, that's the story.",
    };

    public static List<Answer> Make(int count, uint seed)
    {
        var rng = new Rng(seed);
        var answers = new List<Answer>(count);
        for (int k = 0; k < count; k++) answers.Add(MakeOne(rng, $"syn{k:00000}"));
        return answers;
    }

    static Answer MakeOne(Rng rng, string id)
    {
        var sc = rng.Pick(Scenes);
        var sents = new List<string>();
        var labels = new List<Part>();
        void Add(Part p, string s) { sents.Add(Fill(s, sc, rng)); labels.Add(p); }

        // most answers have every part; some leave one out, which the coach must notice
        bool hasS = !rng.Chance(0.08), hasT = !rng.Chance(0.18), hasA = !rng.Chance(0.06), hasR = !rng.Chance(0.16);
        if (rng.Chance(0.25)) Add(Part.O, rng.Pick(OtherOpen));
        if (hasS) for (int i = 0, n = 1 + rng.Next(3); i < n; i++) Add(Part.S, rng.Pick(SituationT));
        if (hasT) for (int i = 0, n = 1 + (rng.Chance(0.25) ? 1 : 0); i < n; i++) Add(Part.T, rng.Pick(TaskT));
        if (hasA)
        {
            var acts = sc.Actions.ToList();
            rng.Shuffle(acts);
            for (int i = 0, n = 1 + rng.Next(4); i < n; i++)
                Add(Part.A, rng.Pick(ActionT).Replace("{act}", acts[i % acts.Count]).Replace("{act_ing}", Ing(acts[i % acts.Count])).Replace("{act_inf}", Inf(acts[i % acts.Count])));
        }
        if (hasR) for (int i = 0, n = 1 + rng.Next(3); i < n; i++) Add(Part.R, rng.Pick(ResultT));
        if (rng.Chance(0.2)) Add(Part.O, rng.Pick(OtherClose));
        if (sents.Count == 0) Add(Part.A, "I " + sc.Actions[0] + ".");
        return new Answer(id, sents, labels);
    }

    static string Fill(string t, Scene sc, Rng rng)
    {
        string s = t.Replace("{when}", rng.Pick(When)).Replace("{role}", sc.Role).Replace("{place}", sc.Place)
            .Replace("{problem}", sc.Problem).Replace("{goal}", sc.Goal).Replace("{metric}", sc.Metric)
            .Replace("{who}", sc.Who).Replace("{n}", rng.Pick(Numbers)).Replace("{dur}", rng.Pick(Durations));
        return char.ToUpperInvariant(s[0]) + s[1..];
    }

    // "profiled the queries" -> "profiling the queries"; "set up a rotation" -> "setting up a rotation"
    static readonly Dictionary<string, (string ing, string inf)> Irregular = new()
    {
        ["set"] = ("setting", "set"), ["ran"] = ("running", "run"), ["built"] = ("building", "build"),
        ["wrote"] = ("writing", "write"), ["took"] = ("taking", "take"), ["made"] = ("making", "make"),
        ["found"] = ("finding", "find"), ["sent"] = ("sending", "send"), ["shortened"] = ("shortening", "shorten"),
        ["gave"] = ("giving", "give"), ["met"] = ("meeting", "meet"), ["rolled"] = ("rolling", "roll"),
        ["shifted"] = ("shifting", "shift"), ["visited"] = ("visiting", "visit"), ["posted"] = ("posting", "post"),
        ["tested"] = ("testing", "test"), ["fixed"] = ("fixing", "fix"), ["added"] = ("adding", "add"),
        ["created"] = ("creating", "create"), ["moved"] = ("moving", "move"), ["changed"] = ("changing", "change"),
        ["arranged"] = ("arranging", "arrange"), ["prepared"] = ("preparing", "prepare"), ["timed"] = ("timing", "time"),
        ["traced"] = ("tracing", "trace"), ["reviewed"] = ("reviewing", "review"), ["sorted"] = ("sorting", "sort"),
        ["observed"] = ("observing", "observe"), ["invited"] = ("inviting", "invite"), ["called"] = ("calling", "call"),
        ["surveyed"] = ("surveying", "survey"), ["simplified"] = ("simplifying", "simplify"), ["tuned"] = ("tuning", "tune"),
        ["negotiated"] = ("negotiating", "negotiate"), ["automated"] = ("automating", "automate"), ["segmented"] = ("segmenting", "segment"),
        ["documented"] = ("documenting", "document"), ["adjusted"] = ("adjusting", "adjust"), ["collected"] = ("collecting", "collect"),
        ["compared"] = ("comparing", "compare"), ["repeated"] = ("repeating", "repeat"), ["logged"] = ("logging", "log"),
        ["paired"] = ("pairing", "pair"), ["checked"] = ("checking", "check"), ["listened"] = ("listening", "listen"),
        ["explained"] = ("explaining", "explain"), ["agreed"] = ("agreeing", "agree"), ["followed"] = ("following", "follow"),
        ["interviewed"] = ("interviewing", "interview"), ["watched"] = ("watching", "watch"), ["looked"] = ("looking", "look"),
        ["connected"] = ("connecting", "connect"), ["partnered"] = ("partnering", "partner"), ["thanked"] = ("thanking", "thank"),
        ["mapped"] = ("mapping", "map"), ["started"] = ("starting", "start"), ["rearranged"] = ("rearranging", "rearrange"),
        ["talked"] = ("talking", "talk"), ["profiled"] = ("profiling", "profile"), ["cross-trained"] = ("cross-training", "cross-train"),
        ["trained"] = ("training", "train"), ["worked"] = ("working", "work"), ["recalibrated"] = ("recalibrating", "recalibrate"),
        ["showed"] = ("showing", "show"), ["took over"] = ("taking over", "take over"), ["ran workshops"] = ("running workshops", "run workshops"),
        ["shared"] = ("sharing", "share"), ["tracked"] = ("tracking", "track"), ["fixed two"] = ("fixing two", "fix two"),
    };

    static string Ing(string act) => Swap(act, 0);
    static string Inf(string act) => Swap(act, 1);

    static string Swap(string act, int which)
    {
        int sp = act.IndexOf(' ');
        string verb = sp < 0 ? act : act[..sp];
        string rest = sp < 0 ? "" : act[sp..];
        if (Irregular.TryGetValue(verb, out var forms)) return (which == 0 ? forms.ing : forms.inf) + rest;
        string stem = verb.EndsWith("ed") ? verb[..^2] : verb;
        return (which == 0 ? stem + "ing" : stem) + rest;
    }
}
