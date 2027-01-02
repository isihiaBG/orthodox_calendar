// Текстът и гласът — общото за двата четеца (книги и жития), както в сайта
// „Жития и слова" (автора, 02.01.2027):
//
//   SpokenFollow     дали страницата следва изречението, което звучи. Плъзне ли
//                    човек сам, спира да го мести, докато той не поиска.
//   BackToSpoken     копчето „Към четеното" над плейъра — връща и пак следва.
//   spotAtPoint      кое място в текста е под пръста (за скок на плейъра).
//   sentenceAtSpot   кое изречение е то.

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

import 'reader_theme.dart';

/// `true` — страницата следва гласа.
class SpokenFollow extends ValueNotifier<bool> {
  SpokenFollow() : super(true);

  /// Изречението, докоснато току-що: то е под пръста, страницата не бива да
  /// мърда заради него. Следващото вече се следва.
  int tapped = -1;

  /// Човекът плъзна сам. На пауза не се брои — тогава нищо не го мести.
  void userScrolled({required bool playing}) {
    if (playing) value = false;
  }

  void resume({int tapped = -1}) {
    this.tapped = tapped;
    value = true;
  }

  /// Да се плъзне ли страницата до изречение [k].
  bool shouldGlide(int k) {
    final t = tapped;
    tapped = -1;
    return value && k != t;
  }
}

/// „Към четеното" — излиза над плейъра, докато страницата не следва гласа.
class BackToSpoken extends StatelessWidget {
  final SpokenFollow follow;
  final VoidCallback onTap;
  const BackToSpoken({super.key, required this.follow, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final p = ReaderTheme.palette;
    return ValueListenableBuilder<bool>(
      valueListenable: follow,
      builder: (_, following, child) => IgnorePointer(
        ignoring: following,
        child: AnimatedSlide(
          offset: following ? const Offset(0, 0.6) : Offset.zero,
          duration: const Duration(milliseconds: 260),
          curve: Curves.easeOutCubic,
          child: AnimatedOpacity(
            opacity: following ? 0 : 1,
            duration: const Duration(milliseconds: 260),
            child: ExcludeSemantics(excluding: following, child: child),
          ),
        ),
      ),
      child: Material(
        color: p.fab,
        elevation: 4,
        shape: const StadiumBorder(),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(14, 10, 18, 10),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Icon(Icons.vertical_align_center, size: 20, color: p.ink),
              const SizedBox(width: 8),
              Text('Към четеното', style: TextStyle(color: p.ink, fontSize: 15)),
            ]),
          ),
        ),
      ),
    );
  }
}

// ── Докосване на изречение ────────────────────────────────────────────

/// Мястото (блок, знак) под точката [global] — или `null`, ако там няма текст
/// от блоковете (поле, лента, опашка, картинка).
///
/// [keyOf] — ключовете на блоковете, подравнени с [blocks]; [dropCapBlock] —
/// блокът с буквицата: тя е отделен надпис от една буква, в началото му.
(int, int)? spotAtPoint(BuildContext context, Offset global, List<String> blocks,
    GlobalKey? Function(int i) keyOf, int dropCapBlock) {
  final result = HitTestResult();
  WidgetsBinding.instance.hitTestInView(result, global, View.of(context).viewId);
  RenderParagraph? para;
  for (final e in result.path) {
    final t = e.target;
    if (t is RenderParagraph && compactText(t.text.toPlainText()).$1.isNotEmpty) {
      para = t; // най-вътрешният с текст
      break;
    }
  }
  if (para == null) return null;
  final boxes = <RenderObject, int>{};
  for (var i = 0; i < blocks.length; i++) {
    final r = keyOf(i)?.currentContext?.findRenderObject();
    if (r != null) boxes[r] = i;
  }
  int? block;
  RenderObject? box;
  for (RenderObject? o = para; o != null; o = o.parent) {
    block = boxes[o];
    if (block != null) {
      box = o;
      break;
    }
  }
  if (block == null || box is! RenderBox) return null;
  final shown = para.text.toPlainText();
  if (block == dropCapBlock && compactText(shown).$1.length == 1) return (block, 0);
  final offset = para.getPositionForOffset(para.globalToLocal(global)).offset;
  final h = box.size.height;
  final frac = h <= 0 ? 0.0 : (box.globalToLocal(global).dy / h).clamp(0.0, 1.0);
  return (block, charInBlock(blocks[block], shown, offset, frac));
}

final RegExp _kLetter = RegExp(r'[\p{L}\p{N}]', unicode: true);

/// Само буквите и цифрите, с мястото на всяка в [s]. Така празнините,
/// новите редове и вмъкнатите картинки не пречат на сравнението.
(String, List<int>) compactText(String s) {
  final out = StringBuffer();
  final at = <int>[];
  for (var i = 0; i < s.length; i++) {
    if (_kLetter.hasMatch(s[i])) {
      out.write(s[i]);
      at.add(i);
    }
  }
  return (out.toString(), at);
}

/// Знакът в [block], който отговаря на знак [offset] от нарисуваното [shown].
///
/// Един блок често е на няколко парчета (редовете до буквицата, обтичането):
/// парчето се търси в блока; среща ли се повече от веднъж, решава [frac] —
/// делът от височината му, на който е докоснато. Не се ли намери, остава
/// самият [frac]: близко място, а не мълчалив отказ.
int charInBlock(String block, String shown, int offset, double frac) {
  final (b, at) = compactText(block);
  if (b.isEmpty) return 0;
  final (p, pAt) = compactText(shown);
  final want = frac * b.length;
  var into = pAt.indexWhere((x) => x >= offset);
  if (into < 0) into = p.isEmpty ? 0 : p.length - 1;
  int? find(String piece, int into) {
    if (piece.isEmpty) return null;
    int? best;
    for (var i = b.indexOf(piece); i >= 0; i = b.indexOf(piece, i + 1)) {
      final c = i + into;
      if (best == null || (c - want).abs() < (best - want).abs()) best = c;
    }
    return best;
  }

  // Цялото парче; после — само околността на докоснатото.
  final from = (into - 15).clamp(0, p.length), to = (into + 15).clamp(0, p.length);
  final c = find(p, into) ?? find(p.substring(from, to), into - from) ?? want.floor();
  return at[c.clamp(0, at.length - 1)];
}

/// Изречението на мястото ([block], [char]) — или -1, ако то не се чете
/// (блок без глас, преди първото изречение). Между две изречения — предното.
int sentenceAtSpot(List<(int, int, int, int)?> loc, int block, int char) {
  var best = -1;
  for (var k = 0; k < loc.length; k++) {
    final l = loc[k];
    if (l == null) continue;
    if (l.$1 > block || (l.$1 == block && l.$2 > char)) break;
    best = k;
  }
  if (best < 0) {
    // Преди първото изречение, но в неговия блок — то е.
    final k = loc.indexWhere((l) => l != null);
    return k >= 0 && loc[k]!.$1 == block ? k : -1;
  }
  return loc[best]!.$3 < block ? -1 : best;
}
