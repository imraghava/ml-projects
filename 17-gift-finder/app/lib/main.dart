import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:gift_core/gift_core.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Turn on the accessibility tree: screen readers (and the browser test) can read and press everything.
  SemanticsBinding.instance.ensureSemantics();
  runApp(const GiftFinderApp());
}

const pine = Color(0xFF0F2A22);
const pineDeep = Color(0xFF091A15);
const card = Color(0xFF143A2F);
const berry = Color(0xFFD9434E);
const gold = Color(0xFFF2C14E);
const snow = Color(0xFFF4F7F5);
const mist = Color(0xFFA9BDB5);

const interestIcons = <IconData>[
  Icons.restaurant, Icons.coffee, Icons.menu_book, Icons.sports_esports, Icons.music_note,
  Icons.fitness_center, Icons.terrain, Icons.flight, Icons.devices, Icons.palette,
  Icons.local_florist, Icons.movie, Icons.checkroom, Icons.pets, Icons.spa,
];
const whoIcons = <IconData>[Icons.favorite, Icons.elderly, Icons.people, Icons.work, Icons.headphones, Icons.child_care];
const vibeIcons = <IconData>[Icons.weekend, Icons.hiking, Icons.celebration, Icons.brush, Icons.filter_none];
const styleIcons = <IconData>[Icons.build, Icons.mood, Icons.confirmation_number, Icons.favorite_border, Icons.fireplace];
const budgetIcons = <IconData>[Icons.savings, Icons.payments, Icons.account_balance_wallet, Icons.diamond];

class GiftFinderApp extends StatelessWidget {
  const GiftFinderApp({super.key});

  @override
  Widget build(BuildContext context) {
    final scheme = ColorScheme.fromSeed(seedColor: berry, brightness: Brightness.dark, surface: pine, primary: gold);
    return MaterialApp(
      title: 'Gift Finder',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: scheme,
        fontFamily: 'Inter',
        scaffoldBackgroundColor: pineDeep,
        useMaterial3: true,
      ),
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  int tab = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(child: tab == 0 ? const QuizPage() : const HowItWorksPage()),
      bottomNavigationBar: NavigationBar(
        backgroundColor: pine,
        selectedIndex: tab,
        onDestinationSelected: (i) => setState(() => tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.card_giftcard), label: 'Find a gift'),
          NavigationDestination(icon: Icon(Icons.insights), label: 'How it works'),
        ],
      ),
    );
  }
}

/// Centers the content and keeps it readable on a wide screen.
class PageBody extends StatelessWidget {
  final List<Widget> children;
  const PageBody({super.key, required this.children});
  @override
  Widget build(BuildContext context) => SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 40),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 760),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
          ),
        ),
      );
}

class Header extends StatelessWidget {
  const Header({super.key});
  @override
  Widget build(BuildContext context) => Row(children: [
        Container(
          width: 46,
          height: 46,
          decoration: BoxDecoration(color: berry, borderRadius: BorderRadius.circular(14)),
          child: const Icon(Icons.redeem, color: snow, size: 28),
        ),
        const SizedBox(width: 14),
        const Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Gift Finder', style: TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: snow)),
            Text('Five quick questions, then a learned recommender picks the gifts.',
                style: TextStyle(fontSize: 14, color: mist)),
          ]),
        ),
      ]);
}

class QuizPage extends StatefulWidget {
  const QuizPage({super.key});
  @override
  State<QuizPage> createState() => _QuizPageState();
}

class _QuizPageState extends State<QuizPage> {
  static final finder = GiftFinder.trained();
  int step = 0; // 0..4 questions, 5 results
  int? who, vibe, style, budget;
  final interests = <int>[];
  int shown = 6;

  Answers get answers =>
      Answers(who: who!, interests: List.of(interests), vibe: vibe!, style: style!, budget: budget!);

  void next() => setState(() => step++);

  void restart() => setState(() {
        step = 0;
        who = vibe = style = budget = null;
        interests.clear();
        shown = 6;
      });

  @override
  Widget build(BuildContext context) {
    final children = <Widget>[const Header(), const SizedBox(height: 22)];
    if (step < 5) {
      children.add(Progress(step: step));
      children.add(const SizedBox(height: 18));
    }
    switch (step) {
      case 0:
        children.add(Question(
          title: 'Who is the gift for?',
          labels: whoNames,
          icons: whoIcons,
          selected: {if (who != null) who!},
          onTap: (i) => setState(() {
            who = i;
            step = 1;
          }),
        ));
      case 1:
        children.add(Question(
          title: 'What do they love?',
          hint: 'Pick up to three. ${interests.length} of 3 picked.',
          labels: interestNames,
          icons: interestIcons,
          selected: interests.toSet(),
          onTap: (i) => setState(() {
            if (interests.contains(i)) {
              interests.remove(i);
            } else if (interests.length < 3) {
              interests.add(i);
            }
          }),
        ));
        children.add(const SizedBox(height: 16));
        children.add(Row(children: [
          TextButton(onPressed: () => setState(() => step = 0), child: const Text('Back')),
          const Spacer(),
          FilledButton.icon(
            onPressed: interests.isEmpty ? null : next,
            icon: const Icon(Icons.arrow_forward),
            label: const Text('Next'),
          ),
        ]));
      case 2:
        children.add(Question(
          title: 'Which sounds most like them?',
          labels: vibeNames,
          icons: vibeIcons,
          selected: {if (vibe != null) vibe!},
          onTap: (i) => setState(() {
            vibe = i;
            step = 3;
          }),
          onBack: () => setState(() => step = 1),
        ));
      case 3:
        children.add(Question(
          title: 'What kind of gift?',
          labels: styleNames,
          icons: styleIcons,
          selected: {if (style != null) style!},
          onTap: (i) => setState(() {
            style = i;
            step = 4;
          }),
          onBack: () => setState(() => step = 2),
        ));
      case 4:
        children.add(Question(
          title: 'Your budget?',
          labels: budgetNames,
          icons: budgetIcons,
          selected: {if (budget != null) budget!},
          onTap: (i) => setState(() {
            budget = i;
            step = 5;
            shown = 6;
          }),
          onBack: () => setState(() => step = 3),
        ));
      default:
        children.addAll(results());
    }
    return PageBody(children: children);
  }

  List<Widget> results() {
    final a = answers;
    final recs = finder.recommend(a, k: shown);
    return [
      Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(color: card, borderRadius: BorderRadius.circular(14)),
        child: Wrap(spacing: 8, runSpacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
          const Text('For: ', style: TextStyle(color: mist)),
          Tag(whoNames[a.who]),
          for (final i in a.interests) Tag(interestNames[i]),
          Tag(vibeNames[a.vibe]),
          Tag(styleNames[a.style]),
          Tag(budgetNames[a.budget]),
        ]),
      ),
      const SizedBox(height: 18),
      const Text('Top picks', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: snow)),
      const SizedBox(height: 4),
      const Text('Ranked by a logistic regression on 345 answer-by-gift features, plus a little popularity.',
          style: TextStyle(color: mist, fontSize: 13)),
      const SizedBox(height: 12),
      for (var r = 0; r < recs.length; r++) GiftCard(rank: r + 1, rec: recs[r]),
      const SizedBox(height: 8),
      Wrap(spacing: 12, runSpacing: 8, children: [
        if (shown < 18)
          OutlinedButton.icon(
            onPressed: () => setState(() => shown += 6),
            icon: const Icon(Icons.expand_more),
            label: const Text('Show 6 more'),
          ),
        OutlinedButton.icon(
          onPressed: () => setState(() => step = 4),
          icon: const Icon(Icons.tune),
          label: const Text('Change budget'),
        ),
        FilledButton.icon(onPressed: restart, icon: const Icon(Icons.refresh), label: const Text('Start over')),
      ]),
    ];
  }
}

class Progress extends StatelessWidget {
  final int step;
  const Progress({super.key, required this.step});
  @override
  Widget build(BuildContext context) => Row(children: [
        Text('Question ${step + 1} of 5', style: const TextStyle(color: gold, fontWeight: FontWeight.w700)),
        const SizedBox(width: 14),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
                value: (step + 1) / 5, minHeight: 6, backgroundColor: card, color: gold),
          ),
        ),
      ]);
}

class Question extends StatelessWidget {
  final String title;
  final String? hint;
  final List<String> labels;
  final List<IconData> icons;
  final Set<int> selected;
  final void Function(int) onTap;
  final VoidCallback? onBack;
  const Question({
    super.key,
    required this.title,
    this.hint,
    required this.labels,
    required this.icons,
    required this.selected,
    required this.onTap,
    this.onBack,
  });

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: snow)),
        if (hint != null) ...[
          const SizedBox(height: 4),
          Text(hint!, style: const TextStyle(color: mist)),
        ],
        const SizedBox(height: 14),
        Wrap(spacing: 10, runSpacing: 10, children: [
          for (var i = 0; i < labels.length; i++)
            Option(label: labels[i], icon: icons[i], selected: selected.contains(i), onTap: () => onTap(i)),
        ]),
        if (onBack != null) ...[
          const SizedBox(height: 14),
          TextButton(onPressed: onBack, child: const Text('Back')),
        ],
      ]);
}

class Option extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;
  const Option({super.key, required this.label, required this.icon, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) => Semantics(
        button: true,
        selected: selected,
        label: label,
        onTap: onTap,
        excludeSemantics: true,
        child: Material(
          color: selected ? berry : card,
          borderRadius: BorderRadius.circular(14),
          child: InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: onTap,
            child: Container(
              width: 168,
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: selected ? gold : const Color(0x33FFFFFF)),
              ),
              child: Row(children: [
                Icon(icon, color: selected ? snow : gold, size: 22),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(label,
                      style: TextStyle(color: snow, fontWeight: selected ? FontWeight.w700 : FontWeight.w400)),
                ),
              ]),
            ),
          ),
        ),
      );
}

class Tag extends StatelessWidget {
  final String text;
  final Color color;
  const Tag(this.text, {super.key, this.color = gold});
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.14),
          borderRadius: BorderRadius.circular(20),
        ),
        child: Text(text, style: TextStyle(color: color, fontSize: 13)),
      );
}

class GiftCard extends StatelessWidget {
  final int rank;
  final Recommendation rec;
  const GiftCard({super.key, required this.rank, required this.rec});

  @override
  Widget build(BuildContext context) {
    final g = rec.gift;
    final icon = g.interests.isEmpty ? Icons.card_giftcard : interestIcons[g.interests.first];
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: card,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: rank == 1 ? gold : const Color(0x22FFFFFF), width: rank == 1 ? 2 : 1),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(
          width: 52,
          height: 52,
          decoration: BoxDecoration(color: pineDeep, borderRadius: BorderRadius.circular(14)),
          child: Icon(icon, color: gold, size: 28),
        ),
        const SizedBox(width: 14),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('$rank. ${g.name}', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: snow)),
            const SizedBox(height: 2),
            Text('About \$${g.price.round()}', style: const TextStyle(color: mist)),
            const SizedBox(height: 8),
            Wrap(spacing: 6, runSpacing: 6, children: [
              for (final r in rec.reasons)
                Tag(r, color: r.contains('over your budget') ? berry : const Color(0xFF9FE2BF)),
            ]),
          ]),
        ),
        const SizedBox(width: 10),
        Column(children: [
          Text('${rec.match}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: gold)),
          const Text('match', style: TextStyle(fontSize: 11, color: mist)),
        ]),
      ]),
    );
  }
}

class HowItWorksPage extends StatelessWidget {
  const HowItWorksPage({super.key});

  @override
  Widget build(BuildContext context) {
    final r = jsonDecode(resultsJson) as Map<String, dynamic>;
    final all = r['test_all_gifts'] as Map<String, dynamic>;
    final fresh = r['test_new_gifts'] as Map<String, dynamic>;
    final people = r['people'] as Map<String, dynamic>;
    const names = {
      'random': 'Random gifts',
      'popularity': 'Most loved overall',
      'tag_rules': 'Hand-written tag rules',
      'model': 'Learned model',
      'hybrid': 'Learned + popularity (this app)',
    };
    String pct(dynamic v) => '${((v as num) * 100).toStringAsFixed(1)}%';
    Widget table(Map<String, dynamic> res, String key) => Container(
          decoration: BoxDecoration(color: card, borderRadius: BorderRadius.circular(14)),
          padding: const EdgeInsets.symmetric(vertical: 6),
          child: Column(children: [
            const ResultRow('Method', 'Top pick is a favourite', 'Precision@5', header: true),
            for (final e in names.entries)
              if (res.containsKey(e.key))
                ResultRow(e.value, pct(res[e.key]['top_pick_is_favourite']), pct(res[e.key]['precision_at_5']),
                    best: e.key == 'hybrid', key: Key('$key-${e.key}')),
          ]),
        );
    final links = (r['learned_links'] as List).take(5).map((l) => '${l['asked']} → ${l['gift']}').join(',  ');
    return PageBody(children: [
      const Header(),
      const SizedBox(height: 22),
      const H('How it works'),
      const P('Each answer is crossed with the matching tags of every gift (your interests × the gift\'s interests, '
          'who it is for × who it suits, budget × price band, and so on): 345 features. A logistic regression, '
          'written from scratch in Dart and trained with AdaGrad, learns one weight per feature: how much that '
          'combination makes a gift a favourite. The same Dart code runs here in your browser with Flutter Web.'),
      const SizedBox(height: 10),
      P('Training: ${r['training_examples']} reactions from ${people['train']} simulated people to 120 gifts. '
          'Test: ${people['test']} different simulated people, scored once. A test person\'s favourites are their '
          'true top 10 of the 150 gifts.'),
      const SizedBox(height: 18),
      const H('All 150 gifts'),
      const SizedBox(height: 8),
      table(all, 'all'),
      const SizedBox(height: 18),
      const H('30 gifts it never saw in training'),
      const P('Popularity can\'t rank gifts nobody has rated yet; content-based models can, from the tags alone.'),
      const SizedBox(height: 8),
      table(fresh, 'new'),
      const SizedBox(height: 18),
      const H('What it learned'),
      P('Links between different interests that the model found on its own: $links.'),
      const SizedBox(height: 18),
      const H('Honest limits'),
      const P('The people are simulated: I wrote the rules for their hidden tastes, and how often a gift-giver gets '
          'an answer wrong. The numbers show the model learns those patterns, not how real people feel about real '
          'gifts. The 150 gifts and their tags are mine too. The "match" number is a ranking score, not a promise.'),
    ]);
  }
}

class H extends StatelessWidget {
  final String text;
  const H(this.text, {super.key});
  @override
  Widget build(BuildContext context) =>
      Text(text, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: snow));
}

class P extends StatelessWidget {
  final String text;
  const P(this.text, {super.key});
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 6),
        child: Text(text, style: const TextStyle(color: mist, height: 1.45, fontSize: 15)),
      );
}

class ResultRow extends StatelessWidget {
  final String a, b, c;
  final bool header, best;
  const ResultRow(this.a, this.b, this.c, {super.key, this.header = false, this.best = false});
  @override
  Widget build(BuildContext context) {
    final style = TextStyle(
      color: header ? mist : (best ? gold : snow),
      fontWeight: header || best ? FontWeight.w700 : FontWeight.w400,
      fontSize: header ? 12 : 14,
    );
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
      child: Row(children: [
        Expanded(flex: 5, child: Text(a, style: style)),
        Expanded(flex: 3, child: Text(b, style: style, textAlign: TextAlign.right)),
        Expanded(flex: 3, child: Text(c, style: style, textAlign: TextAlign.right)),
      ]),
    );
  }
}
