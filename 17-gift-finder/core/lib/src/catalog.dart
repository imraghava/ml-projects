// The gift catalog and the five questions. Every gift is generic (no brands) and hand-tagged by me.
//
// One line per gift: name | price in US dollars | interests | styles | vibes | who it suits
//   interests: ck cooking, cf coffee, rd reading, gm games, mu music, fi fitness, od outdoors, tr travel,
//              te tech, ar art & crafts, ga gardening, mv movies, fa fashion, pe pets, we wellness
//   styles:    pr practical, fu fun, ex experience, se sentimental, co cozy
//   vibes:     ho homebody, ad adventurer, so social, cr creative, mi minimalist
//   who:       P partner, R parent, F friend, C coworker, T teen, K kid

const interestCodes = ['ck', 'cf', 'rd', 'gm', 'mu', 'fi', 'od', 'tr', 'te', 'ar', 'ga', 'mv', 'fa', 'pe', 'we'];
const interestNames = [
  'Cooking',
  'Coffee',
  'Reading',
  'Games',
  'Music',
  'Fitness',
  'Outdoors',
  'Travel',
  'Tech',
  'Art & crafts',
  'Gardening',
  'Movies',
  'Fashion',
  'Pets',
  'Wellness',
];
const styleCodes = ['pr', 'fu', 'ex', 'se', 'co'];
const styleNames = ['Practical', 'Fun', 'An experience', 'Sentimental', 'Cozy'];
const vibeCodes = ['ho', 'ad', 'so', 'cr', 'mi'];
const vibeNames = ['Homebody', 'Adventurer', 'Social butterfly', 'Creative', 'Minimalist'];
const whoCodes = ['P', 'R', 'F', 'C', 'T', 'K'];
const whoNames = ['Partner', 'Parent', 'Friend', 'Coworker', 'Teen', 'Kid (under 12)'];
const budgetNames = ['Under \$25', '\$25 to \$50', '\$50 to \$100', '\$100 or more'];
const budgetMin = [0.0, 25.0, 50.0, 100.0];
const budgetMax = [25.0, 50.0, 100.0, 300.0];

int priceBucket(double price) => price < 25
    ? 0
    : price < 50
        ? 1
        : price < 100
            ? 2
            : 3;

class Gift {
  final int id;
  final String name;
  final double price;
  final List<int> interests;
  final List<int> styles;
  final List<int> vibes;
  final List<int> who;
  const Gift(this.id, this.name, this.price, this.interests, this.styles, this.vibes, this.who);
  int get bucket => priceBucket(price);
  bool suits(int w) => who.contains(w);
}

const _raw = '''
Cast-iron skillet|35|ck|pr|ho|P,R,F
Chef's knife with a sharpening stone|65|ck|pr|mi|P,R,F
Family recipe book to fill in|28|ck|se|ho,cr|R,P
Pasta-making class for two|120|ck|ex|so|P,F,R
Spice sampler, 12 world spices|30|ck,tr|fu|cr|P,R,F,C
Hot sauce tasting set|22|ck|fu|so|F,C,P
Sourdough starter kit|25|ck|fu,pr|ho,cr|P,F,R
Electric pressure cooker|90|ck|pr|ho|R,P
Kids' baking set with real tools|30|ck|fu|cr|K
Pizza stone and peel|45|ck|fu|so|P,F,R
Olive oil and vinegar tasting set|40|ck|fu|so,mi|R,C,P
Engraved cutting board|45|ck|se|ho|R,P
Cocktail shaker set|35|ck|fu|so|P,F
Meal-kit box, one month|110|ck|ex,pr|ho|P,R,F
Pour-over coffee kit|40|cf|pr|mi|P,F,C,R
Single-origin coffee sampler|25|cf|fu|mi|C,F,P,R
Burr coffee grinder|80|cf|pr|mi|P,F,R
Compact espresso machine|180|cf|pr|ho|P,R
Insulated travel mug|22|cf,tr|pr|ad|C,F,R,P,T
Coffee subscription, 3 months|75|cf|ex|ho|P,F,R
Milk frother for latte art|20|cf|fu|ho,cr|F,C,T
Cold brew maker|28|cf|pr|mi|F,C,P
Coffee and a novel bundle|35|cf,rd|co|ho|P,F,R
Hand-painted mug|18|cf,ar|se|cr|C,F,R
E-reader|130|rd,te|pr|mi,ho|P,R,F,T
Book subscription, 3 months|60|rd|ex|ho|P,F,R
Clip-on book light|15|rd|pr|ho|C,F,R,T
Old-library scented candle|20|rd|co|ho|C,F
Engraved leather bookmarks|18|rd|se|mi|C,R,F
Reading pillow with arms|45|rd|co|ho|P,R
Classic novels box set|50|rd|se|ho|T,R,P
Bookshop gift card|30|rd|pr|ho|C,F,T
Graphic novel starter bundle|35|rd,mv|fu|cr|T,F
Picture-book bundle|30|rd|fu|ho|K
Blind date with a book|18|rd|fu|so|F,C
Audiobook subscription, 3 months|45|rd,te|pr|ad|P,F,R,C
Cooperative board game|40|gm|fu|so|F,P,T,R
Party card game|20|gm|fu|so|F,C,T
Wireless game controller|60|gm,te|pr|ho|T,P,F
Retro handheld console|90|gm,te|fu|ho|P,F,T
Big-box strategy board game|65|gm|fu|so,cr|F,P,T
1,000-piece jigsaw puzzle|20|gm,ar|co|ho|R,F,C
Escape-room night for four|110|gm|ex|so|F,P,T
Gaming headset|70|gm,te,mu|pr|ho|T,P,F
LED light strip for a gaming desk|30|gm,te|fu|ho|T
Building-brick set|40|gm,ar|fu|cr|K
Wooden chess set|45|gm|se|mi|R,F,K,T
Video game gift card|50|gm|fu|ho|T,K,F
Vinyl record player|120|mu|se|ho|P,F,R
Waterproof Bluetooth speaker|55|mu,te,od|pr|ad,so|T,F,P
Noise-cancelling headphones|200|mu,te,tr|pr|mi|P,F,T
Ukulele starter kit|50|mu|fu|cr|T,K,F
Concert tickets for two|160|mu|ex|so|P,F
Four music lessons|140|mu|ex|cr|T,K,P
Framed print of "our song"|40|mu|se|cr|P
49-key kids' keyboard|60|mu|fu|cr|K
Guitar picks, capo and strap kit|25|mu|pr|cr|T,F
Wireless earbuds|80|mu,te,fi|pr|ad|T,P,F
Thick non-slip yoga mat|35|fi,we|pr|mi|P,F,C
Fitness tracker|90|fi,te|pr|ad|P,R,F,T
Adjustable dumbbells|150|fi|pr|ho|P,F
Massage gun|100|fi,we|pr|ad|P,F,R
Smart water bottle|30|fi|pr|ad|F,C,T
Two climbing-gym day passes|50|fi,od|ex|ad,so|F,P,T
Resistance bands set|20|fi|pr|mi|F,C,P
Running belt and reflective vest|25|fi,od|pr|ad|F,P
Personal training session|80|fi|ex|ad|P,F
Jump rope and sidewalk chalk set|12|fi|fu|so|K
Portable hammock|40|od,tr|co|ad|F,P,T
Hiking daypack|60|od,tr|pr|ad|P,F,T
Rechargeable headlamp|20|od|pr|ad|F,C,R
National parks annual pass|80|od,tr|ex|ad|P,R,F
Camping cookware set|45|od,ck|pr|ad|F,P
Binoculars|70|od|pr|ad|R,P
Star map of a special night|45|od,ar|se|cr|P
Young explorer kit|25|od|fu|ad|K
Insulated outdoor blanket|50|od|co|ad,ho|P,F,R
Kayak day for two|90|od|ex|ad,so|P,F
Packing cubes|25|tr|pr|mi|F,C,P,R
Scratch-off world map|30|tr|fu|cr|P,F,T
Engraved passport holder|35|tr|se|mi|P,R
Weekend getaway voucher|250|tr|ex|ad|P,R
Neck pillow and eye mask|25|tr,we|co|ad|R,C,F
Universal travel adapter|20|tr,te|pr|mi|C,F,P,R
Carry-on suitcase|140|tr|pr|ad|P,R
Travel journal|18|tr,ar|se|cr|F,T,C
Instant camera|75|tr,ar|fu|so,cr|T,F,P
Smart speaker|50|te,mu|pr|ho|R,P,F
Wireless charging pad|25|te|pr|mi|C,F,T,R
Portable power bank|30|te,tr|pr|ad|C,F,T
Smart plug set|25|te|pr|mi|R,F,C
Digital photo frame with family photos|90|te|se|ho|R
Mechanical keyboard|85|te,gm|pr|cr|F,T,C
Beginner drone|110|te,od|fu|ad|T,P,F
Coding robot for kids|70|te,gm|fu|cr|K
Bluetooth item trackers, 4-pack|60|te|pr|mi|R,P
Desk cable organizer kit|15|te|pr|mi|C
Watercolor paint set|30|ar|fu|cr|F,T,P,R
Sketchbook and pencils|20|ar|pr|cr|T,F,C
Pottery class for two|110|ar|ex|so,cr|P,F
Custom pet portrait|70|ar,pe|se|cr|P,R,F
Paint-by-numbers kit|25|ar|co|ho|R,F,C
Calligraphy starter kit|25|ar|fu|cr|F,C,T
Craft supply box|30|ar|fu|cr|K
Embroidery kit|22|ar|co|ho,cr|F,R
Museum membership|90|ar|ex|so|R,P
Clay jewelry-making kit|20|ar,fa|fu|cr|T,K
Windowsill herb garden kit|25|ga,ck|fu|ho|R,F,C
Garden tool set with gloves|40|ga|pr|ho|R,P
Bonsai starter kit|35|ga|co|mi|F,C,P
Houseplant subscription, 3 months|70|ga|ex|ho|P,F
Raised garden bed|90|ga|pr|ho|R
Wildflower seed bombs|12|ga|fu|cr|C,F,K
Terrarium kit|30|ga,ar|fu|cr|F,T,C
Birdhouse to paint|20|ga,ar|fu|cr|K,R
Movie night box|35|mv|co|ho|P,F,R
Streaming gift card, 3 months|45|mv|pr|ho|R,F,T,P
Mini projector|120|mv,te|fu|ho,so|P,F,T
Cinema tickets for two|30|mv|ex|so|P,F,T,C
Classic films collection|40|mv|se|ho|R
Popcorn maker|30|mv,ck|fu|so|F,R
Movie poster art print|25|mv,ar|fu|cr|T,F
Cashmere scarf|90|fa|co|mi|P,R
Minimalist watch|110|fa|se|mi|P,R
Initial necklace|45|fa|se|so|P,T
Silk sleep mask set|25|fa,we|co|ho|P,F,C
Leather wallet|50|fa|pr|mi|P,R
Fun patterned socks, 3 pairs|15|fa|fu|so|C,F,T,K
Sunglasses|70|fa,od|fu|ad,so|P,T,F
Knitted beanie and gloves|30|fa|co|ad|T,F,K,R
Illustrated canvas tote bag|20|fa,ar|pr|cr|F,C,T
Dog treat baking kit|25|pe,ck|fu|ho|F,R
Interactive pet toy|20|pe|fu|ho|F,C,K
Pet camera with treat tosser|120|pe,te|pr|ho|P,R
Engraved pet tag and collar|25|pe|se|mi|F,R
Cozy pet bed|50|pe|co|ho|P,R,F
Pet photo session|110|pe|ex|so|P,R
Small cat tree|60|pe|pr|ho|F,P
Weighted blanket|80|we|co|ho|P,F,R,T
Spa day voucher|150|we|ex|so|P,R
Essential oil diffuser|30|we|co|ho|C,F,R
Bath gift set|25|we|co|ho|C,F,R,P
Meditation app, one year|70|we,te|pr|mi|F,P
Plush robe|60|we,fa|co|ho|P,R
Gratitude journal|15|we,rd|se|mi|C,F,T
Heated neck wrap|35|we|co|ho|R,C
Scented candle trio|28|we|co|ho|C,F,R,P
Custom photo book|45|ar|se|ho|R,P
"Open when" letters kit|15|ar|se|cr|P,F
Memory jar with prompts|20|ar,we|se|cr|P,F,R
''';

List<int> _codes(String s, List<String> table) => s.isEmpty
    ? <int>[]
    : s.split(',').map((c) {
        final i = table.indexOf(c.trim());
        if (i < 0) throw FormatException('unknown code "$c"');
        return i;
      }).toList();

List<Gift> _parse() {
  final out = <Gift>[];
  for (final line in _raw.trim().split('\n')) {
    final f = line.split('|');
    if (f.length != 6) throw FormatException('bad catalog line: $line');
    out.add(Gift(out.length, f[0], double.parse(f[1]), _codes(f[2], interestCodes), _codes(f[3], styleCodes),
        _codes(f[4], vibeCodes), _codes(f[5], whoCodes)));
  }
  return out;
}

/// All 150 gifts, in catalog order (a gift's id is its position).
final List<Gift> catalog = _parse();

/// The five answers of the quiz.
class Answers {
  final int who; // index into whoCodes
  final List<int> interests; // 1 to 3 indices into interestCodes
  final int vibe;
  final int style;
  final int budget; // 0..3
  const Answers(
      {required this.who, required this.interests, required this.vibe, required this.style, required this.budget});

  @override
  String toString() => '${whoNames[who]}: ${interests.map((i) => interestNames[i]).join(', ')}; '
      '${vibeNames[vibe]}; ${styleNames[style]}; ${budgetNames[budget]}';
}
