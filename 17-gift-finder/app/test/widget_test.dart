import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:gift_finder/main.dart';

Future<void> bigScreen(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1200, 2600);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  testWidgets('five answers give six gifts that suit a kid', (tester) async {
    await bigScreen(tester);
    await tester.pumpWidget(const GiftFinderApp());
    expect(find.text('Who is the gift for?'), findsOneWidget);
    await tester.tap(find.text('Kid (under 12)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Games'));
    await tester.tap(find.text('Art & crafts'));
    await tester.pump();
    expect(find.text('Pick up to three. 2 of 3 picked.'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Creative'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Fun'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('\$25 to \$50'));
    await tester.pumpAndSettle();
    expect(find.text('Top picks'), findsOneWidget);
    final cards = tester.widgetList<GiftCard>(find.byType(GiftCard)).toList();
    expect(cards.length, 6);
    for (final c in cards) {
      expect(c.rec.gift.suits(5), isTrue, reason: '${c.rec.gift.name} does not suit a kid');
    }
    await tester.tap(find.text('Show 6 more'));
    await tester.pumpAndSettle();
    expect(find.byType(GiftCard), findsNWidgets(12));
    await tester.tap(find.text('Start over'));
    await tester.pumpAndSettle();
    expect(find.text('Who is the gift for?'), findsOneWidget);
  });

  testWidgets('at most three interests can be picked', (tester) async {
    await bigScreen(tester);
    await tester.pumpWidget(const GiftFinderApp());
    await tester.tap(find.text('Friend'));
    await tester.pumpAndSettle();
    for (final name in ['Coffee', 'Music', 'Travel', 'Pets']) {
      await tester.tap(find.text(name));
      await tester.pump();
    }
    expect(find.text('Pick up to three. 3 of 3 picked.'), findsOneWidget);
  });

  testWidgets('How it works shows the held-out results', (tester) async {
    await bigScreen(tester);
    await tester.pumpWidget(const GiftFinderApp());
    await tester.tap(find.text('How it works'));
    await tester.pumpAndSettle();
    expect(find.text('All 150 gifts'), findsOneWidget);
    expect(find.text('30 gifts it never saw in training'), findsOneWidget);
    expect(find.byKey(const Key('all-hybrid')), findsOneWidget);
    expect(find.byKey(const Key('new-popularity')), findsNothing);
  });
}
