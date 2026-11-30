// speech_text.dart
//
// Текстът, който вижда човек → текстът, който чете гласът на телефона.
//
// Разгъва съкращенията, годините, вековете, числата и препратките към
// Писанието с думи („(Мат.12:5-7)" → „(Евангелие от Матей, дванадесета глава,
// стихове от пети до седми)"), а църковнославянските думи — с български
// букви. Това е ПРЕВОД от Python (tools/tts: pilot.expand_abbr,
// numbers_bg, bible_speak, cs_translit), който подготвя текста за
// ElevenLabs. ⚠ Двете страни трябва да дават едно и също —
// test/speech_text_test.dart ги сверява; поправка в правило се прави И на
// двете места.
//
// Изговорът (ударенията) НЕ е тук: за гласа на Google той е отделен речник
// (виж docs/notes/tts-audio.md).
//
// ⚠ Позициите: всяка буква на изговорения текст помни откъде в показания
// текст идва (`SpokenText.sourceRange`). Гласът съобщава коя дума чете в
// СВОЯ текст, а маркира се показаният. Разгънатото парче сочи цялото
// съкращение, от което е дошло.
//
// ⚠ `\b` и `\w` в Dart (както в JS) са само за латиница, а в Python — за
// всички букви. Затова навсякъде стоят `_wb` / `_we` (не-буква отпред /
// отзад), а не `\b`.

import 'bible_ref.dart';
import 'bible_link.dart' show bibleRefFromUrl;
import 'speech_tables.g.dart';

/// Текстът за гласа + откъде е всяка буква в показания текст.
class SpokenText {
  final String source;
  String _text;
  List<int> _from;
  List<int> _to;

  SpokenText(this.source)
      : _text = source,
        _from = List<int>.generate(source.length, (i) => i),
        _to = List<int>.generate(source.length, (i) => i + 1);

  String get text => _text;

  /// Обхватът в показания текст, от който идват буквите [start, end) на
  /// изговорения.
  (int, int) sourceRange(int start, int end) {
    if (_text.isEmpty) return (0, 0);
    start = start.clamp(0, _text.length - 1);
    end = end.clamp(start + 1, _text.length);
    var a = _from[start], b = _to[end - 1];
    for (var i = start; i < end; i++) {
      if (_from[i] < a) a = _from[i];
      if (_to[i] > b) b = _to[i];
    }
    return (a, b);
  }

  /// Замества обхвати от ПОКАЗАНИЯ текст — само преди всяка друга смяна.
  void replaceSpans(List<(int, int, String)> spans) {
    assert(_text == source);
    final sorted = [...spans]..sort((a, b) => a.$1.compareTo(b.$1));
    final ok = <(int, int, String)>[];
    var end = 0;
    for (final s in sorted) {
      if (s.$1 >= end && s.$2 <= source.length && s.$1 < s.$2) {
        ok.add(s);
        end = s.$2;
      }
    }
    if (ok.isEmpty) return;
    var i = 0;
    final sb = StringBuffer();
    final from = <int>[], to = <int>[];
    for (final (a, b, rep) in ok) {
      sb.write(source.substring(i, a));
      for (var k = i; k < a; k++) {
        from.add(k);
        to.add(k + 1);
      }
      sb.write(rep);
      for (var k = 0; k < rep.length; k++) {
        from.add(a);
        to.add(b);
      }
      i = b;
    }
    sb.write(source.substring(i));
    for (var k = i; k < source.length; k++) {
      from.add(k);
      to.add(k + 1);
    }
    _text = sb.toString();
    _from = from;
    _to = to;
  }

  /// Като `re.sub` с функция: `f` връща заместителя (или самото съвпадение).
  void sub(RegExp re, String Function(RegExpMatch m) f) {
    final ms = re.allMatches(_text).toList();
    if (ms.isEmpty) return;
    final sb = StringBuffer();
    final from = <int>[], to = <int>[];
    var last = 0;
    void keep(int a, int b) {
      sb.write(_text.substring(a, b));
      from.addAll(_from.sublist(a, b));
      to.addAll(_to.sublist(a, b));
    }

    for (final m in ms) {
      keep(last, m.start);
      final old = m[0]!;
      final rep = f(m);
      if (rep == old) {
        keep(m.start, m.end);
      } else {
        // Общото начало и край остават буква за буква; само средата сочи
        // целия заменен обхват.
        var p = 0;
        while (p < old.length && p < rep.length && old[p] == rep[p]) {
          p++;
        }
        var s = 0;
        while (s < old.length - p && s < rep.length - p &&
            old[old.length - 1 - s] == rep[rep.length - 1 - s]) {
          s++;
        }
        keep(m.start, m.start + p);
        final ma = m.start + p, mb = m.end - s;
        final mid = rep.substring(p, rep.length - s);
        int fa, fb;
        if (ma < mb) {
          fa = _from[ma];
          fb = _to[mb - 1];
          for (var i = ma; i < mb; i++) {
            if (_from[i] < fa) fa = _from[i];
            if (_to[i] > fb) fb = _to[i];
          }
        } else {
          // Чисто вмъкване — сочи мястото преди него.
          fa = fb = ma < _text.length ? _from[ma] : (ma > 0 ? _to[ma - 1] : 0);
        }
        sb.write(mid);
        for (var i = 0; i < mid.length; i++) {
          from.add(fa);
          to.add(fb);
        }
        keep(m.end - s, m.end);
      }
      last = m.end;
    }
    keep(last, _text.length);
    _text = sb.toString();
    _from = from;
    _to = to;
  }
}

/// Връзка в показания текст: [start, end) и адресът ѝ.
typedef SpeechLink = (int start, int end, String href);

/// Показаният текст (един абзац, без HTML) → текстът за гласа на телефона.
///
/// [links] — връзките в абзаца. Препратка към Писанието с връзка се чете по
/// РАЗЧЕТЕНАТА връзка (същата, по която се отваря „Библия"), не по текста ѝ
/// (бележка на автора, 28.10.2026): там съкращенията са какви ли не, а
/// връзките са проверени.
///
/// [drop] — обхвати, които гласът прескача (номерата на бележките).
/// [spans] — обхвати, заменени преди всичко друго (откъсите от речника на
/// гласа); връзките и [drop] имат предимство при застъпване.
SpokenText speechText(String shown,
        {List<SpeechLink> links = const [],
        List<(int, int)> drop = const [],
        List<(int, int, String)> spans = const []}) {
  _yearWords = {...kYearWordsBuiltin, ...phoneYearWords};
  try {
    return _forPhoneVoice(speechExpand(shown, links: links, drop: drop, spans: spans));
  } finally {
    _yearWords = const {};
  }
}

/// Своите думи за съставките на годините („Годините на глас" в тестовия
/// режим): ключ „<вид>_<стойност>_<0 бройно | 1 редно>" → думата. Само за
/// гласа на телефона — [speechExpand] (общото с ElevenLabs) не ги вижда.
Map<String, String> phoneYearWords = const {};
Map<String, String> _yearWords = const {};

/// Думите на ПРИЛОЖЕНИЕТО за съставките на годините — изслушани и подбрани от
/// автора в „Годините на глас" (24.11.2026), ДОСЛОВНО: тиретата и удвоените
/// гласни („стоо") са нарочни — така гласът на телефона ги казва правилно.
/// Своите думи от тестовия режим ([phoneYearWords]) имат предимство.
const kYearWordsBuiltin = <String, String>{
  'th_1_0': 'хи-ляда', // 1000 бройно (беше хиляда)
  'th_1_1': 'хилядна-та', // 1000 редно (беше хилядна)
  'th_2_1': 'две хилядна-та', // 2000 редно (беше двехилядна)
  'h_1_0': 'стоо', // 100 бройно (беше сто)
  'h_1_1': 'стотната', // 100 редно (беше стотна)
  'h_2_1': 'две-стотната', // 200 редно (беше двестотна)
  'h_3_1': 'три-стотна-та', // 300 редно (беше тристотна)
  'h_4_0': 'четристот-ин', // 400 бройно (беше четиристотин)
  'h_4_1': 'четри-стотна-та', // 400 редно (беше четиристотна)
  'h_5_1': 'пет-стотна-та', // 500 редно (беше петстотна)
  'h_6_0': 'шес-тот-ин', // 600 бройно (беше шестстотин)
  'h_6_1': 'шест-тотна-та', // 600 редно (беше шестстотна)
  'h_7_0': 'седем-стот-ин', // 700 бройно (беше седемстотин)
  'h_7_1': 'седем-стотна-та', // 700 редно (беше седемстотна)
  'h_8_0': 'осем-стот-ин', // 800 бройно (беше осемстотин)
  'h_8_1': 'осем-стотна-та', // 800 редно (беше осемстотна)
  'h_9_0': 'девет-стот-ин', // 900 бройно (беше деветстотин)
  'h_9_1': 'девет-стотна-та', // 900 редно (беше деветстотна)
  't_2_0': 'двайсе', // 20 бройно (беше двайсет)
  't_2_1': 'двайста', // 20 редно (беше двайсета)
  't_3_0': 'трийсе', // 30 бройно (беше трийсет)
  't_3_1': 'три-йста', // 30 редно (беше трийсета)
  't_4_0': 'че-тиресе', // 40 бройно (беше четиресет)
  't_4_1': 'че-тиреста', // 40 редно (беше четиресета)
  't_5_0': 'педе-се', // 50 бройно (беше петдесет)
  't_5_1': 'педе-сета', // 50 редно (беше петдесета)
  't_6_0': 'шейсе', // 60 бройно (беше шейсет)
  't_6_1': 'шей-сета', // 60 редно (беше шейсета)
  't_7_0': 'седемде-се', // 70 бройно (беше седемдесет)
  't_7_1': 'седемде-сета', // 70 редно (беше седемдесета)
  't_8_0': 'усемде-се', // 80 бройно (беше осемдесет)
  't_8_1': 'усемде-сета', // 80 редно (беше осемдесета)
  't_9_0': 'деведе-се', // 90 бройно (беше деветдесет)
  't_9_1': 'деведе-сета', // 90 редно (беше деветдесета)
  'teen_11_0': 'иди-найсет', // 11 бройно (беше единадесет)
  'teen_11_1': 'иди-найста', // 11 редно (беше единадесета)
  'teen_12_1': 'двъ-найста', // 12 редно (беше дванайсета)
  'teen_13_1': 'три-найста', // 13 редно (беше тринайсета)
  'teen_14_1': 'четри-найста', // 14 редно (беше четиринайсета)
  'teen_15_1': 'пет-найста', // 15 редно (беше петнайсета)
  'teen_16_1': 'шес-найста', // 16 редно (беше шестнайсета)
  'teen_17_1': 'седем-найста', // 17 редно (беше седемнайсета)
  'teen_18_1': 'усем-найста', // 18 редно (беше осемнайсета)
  'teen_19_1': 'девет-найста', // 19 редно (беше деветнайсета)
};

/// Само разгъването — общото с ElevenLabs (сверява се с Python).
SpokenText speechExpand(String shown,
    {List<SpeechLink> links = const [],
    List<(int, int)> drop = const [],
    List<(int, int, String)> spans = const []}) {
  final t = SpokenText(shown);
  _bibleLinks(t, links, drop, spans);
  _unescape(t);
  csConvert(t);
  expandAbbr(t);
  return t;
}

// ── общо ──────────────────────────────────────────────────────────────────

RegExp _re(String p) => RegExp(p, unicode: true);

/// Начало на дума: отпред няма буква, цифра или „_" (`\b` на Python).
const _wb = r'(?<![\p{L}\p{N}_])';

/// Край на дума.
const _we = r'(?![\p{L}\p{N}_])';

// ── числата (numbers_bg.py) ──────────────────────────────────────────────

const _unitsM = ['', 'един', 'два', 'три', 'четири', 'пет', 'шест', 'седем', 'осем', 'девет'];
const _unitsF = ['', 'една', 'две', 'три', 'четири', 'пет', 'шест', 'седем', 'осем', 'девет'];
const _unitsN = ['', 'едно', 'две', 'три', 'четири', 'пет', 'шест', 'седем', 'осем', 'девет'];
const _teens = [
  'десет', 'единадесет', 'дванадесет', 'тринадесет', 'четиринадесет',
  'петнадесет', 'шестнадесет', 'седемнадесет', 'осемнадесет', 'деветнадесет'
];
const _tens = [
  '', '', 'двадесет', 'тридесет', 'четиридесет', 'петдесет',
  'шестдесет', 'седемдесет', 'осемдесет', 'деветдесет'
];
const _hundreds = [
  '', 'сто', 'двеста', 'триста', 'четиристотин', 'петстотин',
  'шестстотин', 'седемстотин', 'осемстотин', 'деветстотин'
];
const _ordUnits = ['', 'първ', 'втор', 'трет', 'четвърт', 'пет', 'шест', 'седм', 'осм', 'девет'];
const _ordHundreds = [
  '', 'стотн', 'двестотн', 'тристотн', 'четиристотн', 'петстотн',
  'шестстотн', 'седемстотн', 'осемстотн', 'деветстотн'
];

typedef _Part = (String kind, int v, String word);

List<_Part> _parts(int n, String gender) {
  assert(n > 0 && n < 10000);
  final out = <_Part>[];
  final th = n ~/ 1000;
  var rest = n % 1000;
  if (th == 1) {
    out.add(('th', 1, 'хиляда'));
  } else if (th > 1) {
    out.add(('th', th, '${_unitsF[th]} хиляди'));
  }
  final h = rest ~/ 100;
  rest %= 100;
  if (h > 0) out.add(('h', h, _hundreds[h]));
  if (rest >= 10 && rest <= 19) {
    out.add(('teen', rest, _teens[rest - 10]));
  } else {
    final t = rest ~/ 10, u = rest % 10;
    if (t > 0) out.add(('t', t, _tens[t]));
    if (u > 0) {
      final units = gender == 'f' ? _unitsF : gender == 'n' ? _unitsN : _unitsM;
      out.add(('u', u, units[u]));
    }
  }
  return out;
}

String _join(List<String> words) {
  // „и" стои пред ПОСЛЕДНАТА съставка: триста четиридесет и три.
  if (words.length == 1) return words[0];
  return '${words.sublist(0, words.length - 1).join(' ')} и ${words.last}';
}

/// Бройно: 343 → „триста четиридесет и три".
String cardinal(int n, [String gender = 'm']) {
  if (n == 0) return 'нула';
  return _join([for (final p in _parts(n, gender)) p.$3]);
}

String _ordWord(String kind, int v, String gender) {
  final end = gender == 'f' ? 'а' : gender == 'n' ? 'о' : 'и';
  final String stem = switch (kind) {
    'u' => _ordUnits[v],
    'teen' => _teens[v - 10],
    't' => _tens[v],
    'h' => _ordHundreds[v],
    _ => v == 1 ? 'хилядн' : '${_unitsF[v]}хилядн',
  };
  if (gender == 'm' && (stem.endsWith('тн') || stem.endsWith('дн'))) {
    // стотен, хиляден — мъжкият род вмъква „е"
    return '${stem.substring(0, stem.length - 1)}ен';
  }
  return stem + end;
}

/// Редно: 343 → „триста четиридесет и трета" (ж. р. — „година").
///
/// [own] — своите/вградените думи от „Годините на глас". По подразбиране
/// само в женски род (годината); `false` за редните, които НЕ са година:
/// главата, „12-та" (автора слуша и подбира думите само за годините,
/// 24.11.2026). `true` и в мъжки род — римските числа (векове, „Йоан XIV"):
/// автора, 25.11.2026 — „четри-найсти", не „четиринадесети".
String ordinal(int n, [String gender = 'f', bool? own]) {
  final parts = _parts(n, gender);
  final use = (own ?? gender == 'f') && (gender == 'f' || gender == 'm');
  final own_ = use ? _yearWords : const <String, String>{};
  final words = [
    for (final p in parts.sublist(0, parts.length - 1)) _own(own_['${p.$1}_${p.$2}_0']) ?? p.$3
  ];
  final last = parts.last;
  words.add(_own(_ownOrd(own_, last.$1, last.$2, gender)) ?? _ordWord(last.$1, last.$2, gender));
  return _join(words);
}

/// Редната своя дума в рода: думите са подбрани в женски род („четри-найста");
/// мъжкият сменя крайното „а" с „и" („четри-найсти") — само за десетиците и
/// „-найсет"; стотните и хилядните са с член („стотната") — там остава общото.
String? _ownOrd(Map<String, String> own, String kind, int v, String gender) {
  final w = own['${kind}_${v}_1'];
  if (w == null || gender == 'f') return w;
  if ((kind == 't' || kind == 'teen') && w.endsWith('а')) {
    return '${w.substring(0, w.length - 1)}и';
  }
  return null;
}

/// Своята дума с пазач отпред — разговорните замени не я пипат
/// („шестдесет" остава „шестдесет"); [_forPhoneVoice] маха пазача.
const _ownMark = '\uF8FF';
String? _own(String? w) => w == null ? null : '$_ownMark$w';

/// Съставките на годините за таблицата: (ключ без колоната, стойност,
/// бройно, редно) — както ги казва гласът на телефона без своите думи
/// (с вградените [kYearWordsBuiltin]).
List<(String, int, String, String)> yearParts() {
  String said(String w) {
    final t = SpokenText(w);
    _colloquialNumbers(t);
    return t.text;
  }

  final out = <(String, int, String, String)>[];
  void add(String kind, int v, int n) {
    final p = _parts(n, 'f').single;
    final key = '${kind}_$v';
    // Вградената дума (ако има) е „думата на приложението" в таблицата.
    out.add((key, n, kYearWordsBuiltin['${key}_0'] ?? said(p.$3),
        kYearWordsBuiltin['${key}_1'] ?? said(_ordWord(kind, v, 'f'))));
  }

  for (final (kind, from, to, mul) in [
    ('th', 1, 2, 1000),
    ('h', 1, 9, 100),
    ('t', 2, 9, 10),
    ('teen', 10, 19, 1),
    ('u', 1, 9, 1),
  ]) {
    for (var v = from; v <= to; v++) {
      add(kind, v, v * mul);
    }
  }
  return out;
}

const _romanV = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100};

/// Мъжки имена на -а/-я — с тях числото остава в мъжки род („Сава I").
const _maleA = {'Сава', 'Никола', 'Илия', 'Лука', 'Фома', 'Никита', 'Кузма', 'Иона', 'Йона',
    'Захария', 'Иеремия', 'Исая', 'Осия', 'Софония', 'Авдия'};
final _nameRoman = RegExp(
    r'(?<![\p{L}\p{N}_-])([А-Я][а-я]+(?:-[А-Я][а-я]+)?)\s+'
    r'(?=[IVX])(X{0,3}(?:IX|IV|V?I{0,3}))(?:-(?:ви|ри|ти|ми|и))?(?![\p{L}\p{N}_])',
    unicode: true);

int roman(String s) {
  var total = 0;
  for (var i = 0; i < s.length; i++) {
    final v = _romanV[s[i]]!;
    final next = i + 1 < s.length ? (_romanV[s[i + 1]] ?? 0) : 0;
    total += next > v ? -v : v;
  }
  return total;
}

const _dash = r'\s*[-–—]\s*';
const _yearSuffix = r'(?:\s*(?:г\.|гг\.|година|години))';
// „г." е и край на изречението: „през 304 г. Мощите ѝ…" — точката остава.
// ⚠ В Python е `(?=(…))?`. В Dart квантор върху поглед напред не се приема,
// а `(?:(?=…))?` никога не хваща групата (празно повторение се отхвърля) —
// затова избор „поглед или нищо", без квантор.
const _gEnd = r'\s*г\.(?:(?=(\s+[А-ЯA-Z„"(]|\s*$))|)';

String _g(RegExpMatch m, int gi) => ' година${m[gi] != null ? '.' : ''}';

int _second(int a, int b) {
  // „1833–34" → 1834: вторият край, даден съкратено.
  final la = '$a'.length, lb = '$b'.length;
  if (b < a && lb < la) {
    var p = 1;
    for (var i = 0; i < lb; i++) {
      p *= 10;
    }
    b = a ~/ p * p + b;
  }
  return b;
}

String? _range(String pre, int a, int b) {
  b = _second(a, b);
  if (b <= a) return null;
  final p = pre.trim();
  if (p == 'между') return 'между ${ordinal(a)} и ${ordinal(b)} година';
  if (p == 'през' || p == 'в') return '$p ${ordinal(a)} – ${ordinal(b)} година';
  return '${(p != '' && p != 'от') ? pre : ''}от ${ordinal(a)} до ${ordinal(b)} година';
}

int _i(String? s) => int.parse(s!);

const _eras = [
  (r'\s*(?:пр\.|преди)\s*Р\.\s*Хр\.', ' преди Христа'),
  (r'\s*(?:сл\.|след)\s*Р\.\s*Хр\.', ' след Христа'),
  (r'\s*(?:пр\.|преди)\s*Хр\.', ' преди Христа'),
  (r'\s*(?:сл\.|след)\s*Хр\.', ' след Христа'),
];

// Годината с кръстче — кончината (numbers_bg._death): „почил" е руско.
// Мъченик — „пострадал/а/и", иначе — „преставил/а/и се"; по титлата и
// името ПРЕД скобата.
final _martyr = RegExp(
    r'(?<![А-Яа-я])(?:[а-я]*мч[а-я]*|[а-я]*мц[а-я]*|[а-я]*мъченик[а-я]*|'
    r'[а-я]*мъченица|[а-я]*мъченици)\.?(?![А-Яа-я])',
    caseSensitive: false,
    unicode: true);
final _plural = RegExp(
    r'(?<![А-Яа-я])(?:мчч|мцц|мчци|свщмчч|сщмчч|прпмчч|прмчч|свв|апп|'
    r'свтт|прпп|препп|мъченици|светите)\.?(?![А-Яа-я])',
    caseSensitive: false,
    unicode: true);
final _sentBreak = RegExp(r'([А-Яа-я]+)[.!?]\s+(?=[А-Я])');
final _capWord = RegExp(r'[А-Я][а-я]+');
final _twoNames = RegExp(r'[А-Я][а-я]+(?<!ски)\s+и\s+[А-Я][а-я]+(?<!ски)\s*$');

// Спорно ли е кое да е (word == '') — само годината, без „през"/„на" по
// подразбиране (numbers_bg._say).
String _say(String lead, String word, String pre, String rest) =>
    lead +
    [word, (word != '' || (pre != 'през' && pre != 'на')) ? pre : '', rest]
        .where((x) => x != '')
        .join(' ');

String _death(RegExpMatch m, int year) =>
    _say('(', _deathWord(m), 'през', '${ordinal(year)} година)');

// Кръстче с век: „(† I)", „(† IV–V)", „(† XI в.)", „(† VIII в. пр. Хр.)",
// „(† в I век)", „(† XIV в.; памет 1 октомври)" — „(пострадал през първи
// век)" (автора, 29.10.2026). Останалото („пр. Хр.", „; памет …") — както е.
final _deathCentury = _re('\\(\\s*[+†]\\s*(?:(ок\\.|около|след|в|(?:в\\s+)?(?:края|средата|началото)\\s+на)\\s*)?([IVXLC]+)(?:$_dash([IVXLC]+))?'
    r'(?:\s*(?:вв?\.|века?))?((?:\s*пр\.\s*Хр\.)?(?:\s*[;,][^()]*)?)\s*\)');

String _deathInCentury(RegExpMatch m) {
  var pre = switch (m[1]) { 'ок.' || 'около' => 'около', 'след' => 'след', _ => 'през' };
  if (m[1] != null && m[1]!.endsWith(' на')) {
    final w = m[1]!.split(RegExp(r'\s+'));
    pre = 'в ${w[w.length - 2]} на';
  }
  var c = ordinal(roman(m[2]!), 'm', true);
  if (m[3] != null) c += ' – ${ordinal(roman(m[3]!), 'm', true)}';
  return _say('(', _deathWord(m), pre, '$c век${m[4]})');
}

// Кръстче с година, във всичките ѝ облици (numbers_bg.DEATH_YEAR): „(† ок. 67 г.)",
// „(† 1237; памет 12 януари)", „(† 371–372)", „(† 28 март 1172 г.)",
// „(Левшин; † 1812)". Разгъва се само кръстчето с датата.
const _deathPre = {'ок.': 'около', 'около': 'около', 'след': 'след', 'преди': 'преди', 'през': 'през'};
final _deathYear = _re('(\\(|[;,])\\s*[+†]\\s*(?:(ок\\.|около|след|преди|през)\\s*)?'
    '(?:(?:([1-9]|[12]\\d|3[01])\\s+)?($_months)\\s+)?'
    r'([1-9]\d{1,3})(?:\s*(?:([-–—])|/|\s+или\s+)\s*([1-9]\d{1,3}))?'
    r'(?:\s*(?:г\.|година))?(?=\s*(?:[;,)]|(?:сл|пр)\.\s*Хр\.|на\s))');

String _deathInYear(RegExpMatch m) {
  var pre = _deathPre[m[2]];
  final a = _i(m[5]);
  String y;
  if (m[7] == null) {
    y = '${ordinal(a)} година';
  } else {
    final b = _second(a, _i(m[7]));
    if (m[6] == null) {
      y = '${ordinal(a)} или ${ordinal(b)} година';
    } else if (b <= a) {
      return m[0]!;
    } else if (pre != null) {
      y = '${ordinal(a)} – ${ordinal(b)} година';
    } else {
      y = 'между ${ordinal(a)} и ${ordinal(b)} година';
      pre = '';
    }
  }
  if (m[3] != null) {
    pre ??= 'на';
    y = '${ordinal(_i(m[3]), 'm')} ${m[4]} $y';
  } else if (m[4] != null) {
    pre ??= 'през';
    y = '${m[4]} $y';
  }
  final lead = m[1] == '(' ? '(' : '${m[1]} ';
  return _say(lead, _deathWord(m), pre ?? 'през', y);
}

String _deathWord(RegExpMatch m) {
  final before = m.input.substring(0, m.start);
  var ctx = before.length > 80 ? before.substring(before.length - 80) : before;
  // ⚠ Точка след съкращение („Мц. Татяна") не е край на изречение.
  for (final e in _sentBreak.allMatches(ctx).toList().reversed) {
    if (!kSpeechNotEnd.contains(e[1]!.toLowerCase())) {
      ctx = ctx.substring(e.end);
      break;
    }
  }
  final names = _capWord.allMatches(ctx).toList();
  if (names.isEmpty) return ''; // „гр. Ειρήνη" — няма за кого да се съди
  // Името е в самата скоба („(Българина; † 1473)") — прякор или фамилия.
  final last = names.last[0]!;
  final open = ctx.lastIndexOf('(');
  if (open >= 0 &&
      ';,'.contains(m[0]![0]) &&
      ctx.substring(open + 1).contains(last) &&
      (last.endsWith('а') || last.endsWith('я'))) {
    return '';
  }
  // „Кир и Йоан", „Агапия, Хиония и Ирина" — множествено (но не
  // „Смоленски и Киевски").
  var plural = _twoNames.hasMatch(ctx);
  final pm = _plural.allMatches(ctx).toList();
  if (pm.isNotEmpty && !plural) {
    // „Свв. Андрей Кесарийски (+637), Ириней Лионски (…)" — титлата е за
    // списъка, кръстчето е за ЕДИН (29.11.2026). Множествено само ако след
    // титлата има повече от едно име (без „-ски").
    final after = _capWord
        .allMatches(ctx.substring(pm.last.end))
        .where((n) => !n[0]!.endsWith('ски'))
        .length;
    plural = after != 1;
  }
  final martyr = _martyr.hasMatch(ctx);
  final name = names.isEmpty ? '' : names.last[0]!.toLowerCase();
  final fem = !plural &&
      (name.endsWith('а') || name.endsWith('я')) &&
      !kSpeechMaleA.contains(name);
  return martyr
      ? (plural ? 'пострадали' : fem ? 'пострадала' : 'пострадал')
      : (plural ? 'преставили се' : fem ? 'преставила се' : 'преставил се');
}

void yearsText(SpokenText t) {
  // „кр. на IV в.", „ср. на IV в.", „нач. на V в.".
  for (final (short, full) in [('кр', 'края'), ('ср', 'средата'), ('нач', 'началото')]) {
    t.sub(_re('(?<![А-Яа-я])$short\\.\\s*на(?=\\s)'), (_) => '$full на');
  }
  t.sub(_deathCentury, _deathInCentury);
  t.sub(_deathYear, _deathInYear);
  // „(+235 г.)" — кончина, с „г." (без „г." го поема miscText).
  t.sub(_re(r'\(\s*[+†]\s*([1-9]\d{1,3})\s*г\.\s*\)'),
      (m) => _death(m, _i(m[1])));
  // Диапазон с „г.": „(343–356 г.)", „от 813–820 г.", „между 471–474 г.".
  t.sub(
      _re('($_wb(?:от|между|през|в)\\s+)?$_wb([1-9]\\d{0,3})$_dash([1-9]\\d{0,3})$_yearSuffix'),
      (m) => _range(m[1] ?? '', _i(m[2]), _i(m[3])) ?? m[0]!);
  // „от 81 до 96 г.", „от 527 г. до 565 г."
  t.sub(_re('$_wb([Оо]т)\\s+([1-9]\\d{0,3})(?:\\s*г\\.)?\\s+до\\s+([1-9]\\d{0,3})$_gEnd'),
      (m) => '${m[1]} ${ordinal(_i(m[2]))} до ${ordinal(_i(m[3]))}${_g(m, 4)}');
  // „през 267 и 269 г."
  t.sub(_re('$_wb([1-9]\\d{0,3})\\s+и\\s+([1-9]\\d{0,3})$_gEnd'),
      (m) => '${ordinal(_i(m[1]))} и ${ordinal(_i(m[2]))}${_g(m, 3)}');
  // „(ок. 130–ок. 202)" — години на живот, и двата края приблизителни.
  t.sub(_re('\\(\\s*ок\\.\\s*([1-9]\\d{1,3})$_dashок\\.\\s*([1-9]\\d{1,3})\\s*\\)'),
      (m) => '(около ${ordinal(_i(m[1]))} – около ${ordinal(_i(m[2]))} година)');
  // В скоби, без „г.": (98–117), (1389–1425) — владетел, понтификат.
  t.sub(_re('\\(\\s*([1-9]\\d{1,3})$_dash([1-9]\\d{1,3})\\s*\\)'), (m) {
    final r = _range('', _i(m[1]), _i(m[2]));
    return r != null ? '($r)' : m[0]!;
  });
  // Единична година: „през 1866 г.".
  t.sub(_re('$_wb([1-9]\\d{0,3})$_gEnd'), (m) => ordinal(_i(m[1])) + _g(m, 2));
  // Векове: „XV в.", „XV–XVI в."
  t.sub(_re('$_wb([IVXLC]+)$_dash([IVXLC]+)\\s*в(?:в)?\\.'),
      (m) => '${ordinal(roman(m[1]!), 'm', true)} – ${ordinal(roman(m[2]!), 'm', true)} век');
  t.sub(_re('$_wb([IVXLC]+)\\s*в(?:в)?\\.'), (m) => '${ordinal(roman(m[1]!), 'm', true)} век');
  // И диапазонът с думата: „през XII–XIII век" (24.11.2026, numbers_bg.py).
  t.sub(_re('$_wb([IVXLC]+)$_dash([IVXLC]+)\\s+(век|века|векове)$_we'),
      (m) => '${ordinal(roman(m[1]!), 'm', true)} – ${ordinal(roman(m[2]!), 'm', true)} ${m[3]}');
  // И изписаното с думата: „в VI век".
  t.sub(_re('$_wb([IVXLC]+)\\s+(век|века|векове)$_we'),
      (m) => '${ordinal(roman(m[1]!), 'm', true)} ${m[2]}');
  // Римско число СЛЕД ИМЕ — редно: „Петър I" → „Петър първи", „Екатерина II"
  // → „Екатерина втора" (автора, 24.11.2026; гласът четеше латински букви).
  // Векове — по-горе. „I-ви" — окончанието се поглъща. (numbers_bg.py)
  t.sub(_nameRoman, (m) {
    final name = m[1]!, num = m[2]!;
    if (num.isEmpty) return m[0]!;
    final last = name.split('-').last;
    final female = (last.endsWith('а') || last.endsWith('я')) && !_maleA.contains(last);
    return '$name ${ordinal(roman(num), female ? 'f' : 'm', true)}';
  });
  for (final (p, rep) in _eras) {
    t.sub(_re(p), (_) => rep);
  }
  suffixedText(t);
  miscText(t);
}

// Редно с окончание след тире: „1-ва", „13-та", „8-мия", „12-ата", „1-вото".
const _suffixes = [
  ('ият', 'm', 'ят'), ('ия', 'm', 'я'), ('ата', 'f', 'та'), ('ото', 'n', 'то'),
  ('ите', 'm', 'те'), ('и', 'm', ''), ('а', 'f', ''), ('о', 'n', ''),
];

void suffixedText(SpokenText t) {
  // „52-годишния" → „петдесет и двегодишния"
  t.sub(_re('$_wb([1-9]\\d{0,3})\\s*[-–]\\s*(годишн[а-я]*)'), (m) {
    final words = cardinal(_i(m[1]), 'n');
    final k = words.lastIndexOf(' ');
    return k < 0 ? words + m[2]! : '${words.substring(0, k)} ${words.substring(k + 1)}${m[2]}';
  });
  t.sub(_re('$_wb([1-9]\\d{0,3})\\s*[-–]\\s*([а-я]{1,4})$_we'), (m) {
    for (final (end, gender, art) in _suffixes) {
      if (m[2]!.endsWith(end)) return ordinal(_i(m[1]), gender, false) + art;
    }
    return m[0]!;
  });
}

const _monthShort = {
  'ян': 'януари', 'февр': 'февруари', 'фев': 'февруари', 'мар': 'март', 'апр': 'април',
  'авг': 'август', 'септ': 'септември', 'сеп': 'септември', 'окт': 'октомври',
  'ноем': 'ноември', 'ное': 'ноември', 'дек': 'декември',
};

const _months = 'януари|февруари|март|април|май|юни|юли|август|септември|октомври|ноември|декември';

/// Останалите числа, които гласът би прочел криво.
void miscText(SpokenText t) {
  // Празни скоби — от махнатия номер на бележка.
  t.sub(_re(r'\s*\(\s*виж тук\s*\[\s*\]\s*\)'), (_) => '');
  t.sub(_re(r'\s*(?:\(\s*\)|\[\s*\])'), (_) => '');
  t.sub(_re(r'\s*\(\s*0\s*K\s*\)'), (_) => '');
  // „(+637)" — годината на кончината.
  t.sub(_re(r'\(\s*[+†]\s*([1-9]\d{2,3})\s*\)'),
      (m) => _death(m, _i(m[1])));
  // „(ок. 306–373)"
  t.sub(_re('\\(\\s*ок\\.\\s*([1-9]\\d{1,3})$_dash([1-9]\\d{1,3})\\s*\\)'),
      (m) => '(около ${ordinal(_i(m[1]))} – ${ordinal(_i(m[2]))} година)');
  // Съкратените: „пам. 5 дек.", „19 ян.", „15 юли ст. ст.". Точката в края
  // на изречение остава.
  String Function(RegExpMatch) short(String Function(RegExpMatch) full) =>
      (m) => full(m) + (m[m.groupCount] != null ? '.' : '');
  const end = '(?:(?=(\\s+[А-Я„"(]|\\s*\$))|)';
  t.sub(_re('(?<![А-Яа-я])пам\\.$end'), short((_) => 'памет'));
  t.sub(_re('(?<![А-Яа-я])ст\\.\\s*ст\\.$end'), short((_) => 'стар стил'));
  t.sub(_re('$_wb([1-9]|[12]\\d|3[01])\\s+(${_monthShort.keys.join('|')})\\.$end'),
      short((m) => '${m[1]} ${_monthShort[m[2]]}'));
  // „28 декември 1895" — денят е редно в мъжки род; годината след месеца — също.
  t.sub(
      _re('$_wb([1-9]|[12]\\d|3[01])\\s+($_months)$_we'
          '(?:\\s+([1-9]\\d{3})$_we(?!\\s*(?:г\\.|година)))?'),
      (m) => '${ordinal(_i(m[1]), 'm')} ${m[2]}'
          '${m[3] != null ? ' ${ordinal(_i(m[3]))} година' : ''}');
  // „през 1605 година" — само три- и четирицифрени (иначе „1 година" е срок).
  t.sub(_re('$_wb([1-9]\\d{2,3})(\\s+година)$_we'), (m) => ordinal(_i(m[1])) + m[2]!);
  // „17 век", „2 – 3 век"
  t.sub(_re('$_wb([1-9]\\d?)$_dash([1-9]\\d?)\\s+(век|века)$_we'),
      (m) => '${ordinal(_i(m[1]), 'm')} – ${ordinal(_i(m[2]), 'm')} ${m[3]}');
  t.sub(_re('$_wb([1-9]\\d?)\\s+(век|века)$_we'), (m) => '${ordinal(_i(m[1]), 'm')} ${m[2]}');
  // „-273,14 ᵒC"
  t.sub(_re(r'[-–−]\s*([1-9]\d*),(\d\d)\s*[ᵒ°]\s*C'), (m) {
    final a = _i(m[1]);
    if (a >= 10000) return m[0]!;
    return 'минус ${cardinal(a)} цяло и ${cardinal(_i(m[2]), 'f')} стотни градуса';
  });
  // „3.5 години"
  t.sub(_re('$_wb([1-9]\\d*)[.,]5$_we'), (m) {
    final a = _i(m[1]);
    return a < 10000 ? '${cardinal(a, 'f')} и половина' : m[0]!;
  });
  // „5%"
  t.sub(_re('$_wb(\\d+)\\s*%'), (m) {
    if (m[1] == '1') return 'един процент';
    final a = int.parse(m[1]!);
    return a < 10000 ? '${cardinal(a)} процента' : m[0]!;
  });
  // „(6=7–1)"
  t.sub(_re(r'\((\d)\s*=\s*(\d)\s*[–-]\s*(\d)\)'),
      (m) => '(${cardinal(_i(m[1]), 'n')} е равно на ${cardinal(_i(m[2]), 'n')} '
          'минус ${cardinal(_i(m[3]), 'n')})');
  // Изброяване „(1) … (2) …" и „… или 2) …" → „първо, …"
  t.sub(_re(r'(^|\s)\(?([1-9])\)\s+'), (m) => '${m[1]}${ordinal(_i(m[2]), 'n')}, ');
}

/// Знаците от HTML, оцелели в текста (Python ги разкодира с html.unescape).
const _entities = {
  '&nbsp;': ' ', '&amp;': '&', '&quot;': '"', '&ndash;': '–', '&mdash;': '—',
  '&laquo;': '«', '&raquo;': '»', '&bdquo;': '„', '&ldquo;': '“', '&rdquo;': '”',
  '&hellip;': '…', '&#160;': ' ', '&lt;': '<', '&gt;': '>',
};

void _unescape(SpokenText t) {
  if (!t.text.contains('&')) return;
  t.sub(RegExp('&[a-z]+;|&#160;'), (m) => _entities[m[0]] ?? m[0]!);
}

// ── Писанието (bible_speak.py) ───────────────────────────────────────────

final _bibleRe = _re(r'(?<![\p{L}\p{N}_])([1-4]\s*)?([А-Яа-яЁё]{2,8})\.?\s*'
    r'(\d{1,3}\s*[:,]\s*\d{1,3}'
    '(?:(?:$_dash|\\s*,\\s*)\\d{1,3}(?:\\s*:\\s*\\d{1,3})?)*)');

String _bookKey(String s) =>
    s.toLowerCase().replaceAll('ё', 'е').replaceAll(RegExp(r'[^0-9a-zа-я]'), '');

String _v(int n) => ordinal(n, 'm');

String _verses(List<(int, int)> items) {
  // b == -1: „до края на главата" (само от връзките).
  if (items.length == 1 && items[0].$2 == -1) {
    return 'стихове от ${_v(items[0].$1)} до края на главата';
  }
  if (items.length == 1 && items[0].$1 == items[0].$2) return '${_v(items[0].$1)} стих';
  if (items.length == 1 && items[0].$2 == items[0].$1 + 1) {
    return 'стихове ${_v(items[0].$1)} и ${_v(items[0].$2)}';
  }
  final words = [
    for (final (a, b) in items)
      a == b ? _v(a) : b == -1 ? 'от ${_v(a)} до края на главата' : 'от ${_v(a)} до ${_v(b)}'
  ];
  final body = words.length == 1
      ? words[0]
      : '${words.sublist(0, words.length - 1).join(', ')} и ${words.last}';
  return 'стихове $body';
}

String _chapter(String code, int c) => code == 'Ps' ? '${_v(c)} псалом' : '${ordinal(c, 'f', false)} глава';

final _crossChapter = RegExp(r'^(\d+):(\d+)-(\d+):(\d+)$');
final _placeTok = RegExp(r'^(?:(\d+):)?(\d+)(?:-(\d+))?$');

/// „5:15" → „пета глава, петнадесети стих". null, ако не се разчита.
String? speakPlace(String code, String place) {
  var p = place.replaceAll(RegExp(r'\s+'), '').replaceAll('–', '-').replaceAll('—', '-');
  p = p.replaceFirstMapped(RegExp(r'^(\d+),'), (m) => '${m[1]}:'); // руското „2, 21"
  final cc = _crossChapter.firstMatch(p);
  if (cc != null) {
    final c1 = _i(cc[1]), v1 = _i(cc[2]), c2 = _i(cc[3]), v2 = _i(cc[4]);
    return 'от ${_chapter(code, c1)}, ${_v(v1)} стих, до ${_chapter(code, c2)}, ${_v(v2)} стих';
  }
  final groups = <(int, List<(int, int)>)>[];
  for (final tok in p.split(',')) {
    final mm = _placeTok.firstMatch(tok);
    if (mm == null) return null;
    final a = _i(mm[2]), b = int.parse(mm[3] ?? mm[2]!);
    if (b < a || a == 0) return null;
    if (mm[1] != null) {
      final c = _i(mm[1]);
      if (c == 0) return null;
      groups.add((c, []));
    } else if (groups.isEmpty) {
      return null;
    }
    groups.last.$2.add((a, b));
  }
  return [for (final (c, vs) in groups) '${_chapter(code, c)}, ${_verses(vs)}'].join(', ');
}

/// Разчетена препратка → думи. null, ако книгата е непозната.
String? speakBibleRef(BibleRef r) {
  if (r.passages.isEmpty) return null;
  final code = r.passages.first.book;
  final title = kSpeechBookTitle[code];
  if (title == null) return null;
  final parts = <String>[];
  for (final p in r.passages) {
    if (p.book != code) return null;
    if (p.isWholeChapter) {
      parts.add(_chapter(code, p.chapter));
    } else {
      final items = [
        for (final v in p.ranges) (v.from, v.to == kToEndOfChapter ? -1 : v.to)
      ];
      parts.add('${_chapter(code, p.chapter)}, ${_verses(items)}');
    }
  }
  final spoken = parts.join(', ');
  if (code == 'Ps') return spoken[0].toUpperCase() + spoken.substring(1);
  return '$title, $spoken';
}

/// Скобите, в които има САМО препратки към Писанието — „( Пс. 112:9 )",
/// „(Деян. 7 гл.)", „(Мт. 5:3; ср. Лк. 6:20)" — с интервала пред тях.
/// Гласът на телефона ги прескача, ако препратките не се четат (настройка
/// „Препратките към Писанието", изключена по подразбиране, 30.10.2026):
/// при слушане те само разсейват; в текста си остават.
/// Препратка вън от скоби е част от изречението и не се пипа.
List<(int, int)> bibleRefParens(String shown, List<SpeechLink> links) {
  final refs = <(int, int)>[
    for (final (a, b, href) in links)
      if (bibleRefFromUrl(href) != null) (a, b),
    for (final m in _bibleRe.allMatches(shown))
      if (kSpeechBookAbbr[_bookKey((m[1] ?? '') + m[2]!)] != null) (m.start, m.end),
  ];
  if (refs.isEmpty) return const [];
  final out = <(int, int)>[];
  for (final m in RegExp(r'\s*\(([^()]*)\)').allMatches(shown)) {
    final open = shown.indexOf('(', m.start) + 1, close = m.end - 1;
    final inside = [
      for (final (a, b) in refs)
        if (a >= open && b <= close) (a, b),
    ];
    if (inside.isEmpty) continue;
    final rest = StringBuffer();
    var k = open;
    inside.sort((x, y) => x.$1.compareTo(y.$1));
    for (final (a, b) in inside) {
      if (a > k) rest.write(shown.substring(k, a));
      if (b > k) k = b;
    }
    rest.write(shown.substring(k, close));
    if (_refResidue.hasMatch(rest.toString())) out.add((m.start, m.end));
  }
  return out;
}

/// Какво още може да има в скобите освен препратките.
final _refResidue = _re(r'^[\s,;.:\-–—]*(?:(?:гл|глава|ср|срв|вж|виж|ст|стих|и|напр)\.?[\s,;.:\-–—]*)*$');

void _bibleLinks(SpokenText t, List<SpeechLink> links, List<(int, int)> drop,
    List<(int, int, String)> extra) {
  final spans = <(int, int, String)>[for (final (a, b) in drop) (a, b, '')];
  for (final (a, b, href) in links) {
    final ref = bibleRefFromUrl(href);
    final spoken = ref == null ? null : speakBibleRef(ref);
    if (spoken != null) spans.add((a, b, spoken));
  }
  final taken = [...spans];
  for (final s in extra) {
    if (!taken.any((o) => s.$1 < o.$2 && o.$1 < s.$2)) spans.add(s);
  }
  t.replaceSpans(spans);
}

void bibleText(SpokenText t) {
  t.sub(_bibleRe, (m) {
    final code = kSpeechBookAbbr[_bookKey((m[1] ?? '') + m[2]!)];
    if (code == null) return m[0]!;
    final spoken = speakPlace(code, m[3]!);
    if (spoken == null) return m[0]!;
    if (code == 'Ps') return spoken[0].toUpperCase() + spoken.substring(1);
    return '${kSpeechBookTitle[code]}, $spoken';
  });
}

// ── съкращенията (pilot.expand_abbr) ─────────────────────────────────────

void expandAbbr(SpokenText t) {
  for (final e in kSpeechTextFixes.entries) {
    t.sub(RegExp(RegExp.escape(e.key)), (_) => e.value);
  }
  // „Арх. Михаил" → „Архангел Михаил" (pilot.ARH_RE, 30.11.2026); „арх." е и
  // архимандрит — затова само пред име на архангел.
  t.sub(_re(r'(?<![А-Яа-я])([Аа])рх\.\s*(?=(?:Михаил|Гавриил|Рафаил|Уриил)(?![А-Яа-я]))'),
      (m) => '${m[1]}рхангел ');
  // Препратките към Писанието — ПРЕДИ „св. ап." в имената на книгите.
  bibleText(t);
  // „св." става „свети"/„света" по името след него.
  t.sub(_re(r'(?<![А-Яа-я])([Сс]в)\.(\s+)?([А-Яа-я]+)'), (m) {
    final title = m[3]!.toLowerCase();
    var low = title;
    // „Св. мц. Татяна" — родът е по титлата/името СЛЕД нея (pilot.sv, 29.11.2026).
    final forms = kSpeechTitles[title];
    final rest = m.input.substring(m.end);
    if (forms != null && rest.startsWith('.')) {
      if (forms.length > 1) {
        low = RegExp(r'^\.\s*([А-Яа-я]+)').firstMatch(rest)?[1]?.toLowerCase() ?? '';
      } else {
        low = forms[0].endsWith('а') ? 'а' : forms[0];
      }
    }
    var w = low.isNotEmpty &&
            'ая'.contains(low[low.length - 1]) &&
            !kSpeechSvMale.contains(low)
        ? 'света'
        : 'свети';
    if (_pluralTitles.contains(title) && rest.startsWith('.')) w = 'светите';
    if (m[1]![0] == 'С') w = w[0].toUpperCase() + w.substring(1);
    return w + (m[2] ?? ' ') + m[3]!;
  });
  // Годините и вековете — ПРЕДИ „г." да стане „година".
  t.sub(_re(r'(\d)\s*год\.'), (m) => '${m[1]} г.');
  yearsText(t);
  t.sub(_re(r'(\d)\s*гг\.'), (m) => '${m[1]} години');
  t.sub(_re(r'(\d)\s*г\.'), (m) => '${m[1]} година');
  t.sub(_re(r'([IVXLC])\s*вв\.'), (m) => '${m[1]} век');
  t.sub(_re(r'([IVXLC])\s*в\.'), (m) => '${m[1]} век');
  const nb = r'(?<![А-Яа-я])';
  t.sub(_re('$nbт\\.\\s?е\\.'), (_) => 'тоест');
  // „Равноап. Нина" — „равноапостолна" (по името, като „св.").
  t.sub(_re('$nb([Рр])авноап\\.(\\s+)?(?=([А-Яа-я]*))'), (m) {
    final low = m[3]!.toLowerCase();
    final fem = low.isNotEmpty &&
        'ая'.contains(low[low.length - 1]) &&
        !kSpeechSvMale.contains(low);
    return '${m[1]}авноапостол${fem ? 'на' : ''}${m[2] ?? ' '}';
  });
  t.sub(_re('$nbт\\.\\s?н\\.(?=\\s+[А-Я„])'), (_) => 'така нататък.');
  t.sub(_re('$nbт\\.\\s?н\\.'), (_) => 'така нататък');
  t.sub(_re('$nbнапр\\.'), (_) => 'например');
  t.sub(_re('$nbс\\.\\s*(?=[А-Я])'), (_) => 'село ');
  t.sub(_re('$nbап\\.'), (_) => 'апостол');
  t.sub(_re('$nbи сл\\.'), (_) => 'и следващите');
  t.sub(_re('$nbи др\\.'), (_) => 'и други');
  t.sub(_re('$nb([Вв])ж\\.'), (m) => m[1] == 'В' ? 'Виж' : 'виж');
  t.sub(_re('$nb([Сс])рв\\.'), (m) => '${m[1]}равни');
  t.sub(_re(r'(\d)\s*гл\.'), (m) => '${m[1]} глава');
  // Титлите — СЛЕД годините: „(ок. 306–373)" е тяхно правило.
  t.sub(_titleRe, (m) {
    // „прав." е и прилагателно: „съвършено прав. Несъмнено…" (29.11.2026).
    // С малка буква е титла само след „свети/света/светите".
    if (_ambigTitles.contains(m[1]) &&
        !_afterSvet.hasMatch(m.input.substring(0, m.start))) {
      return m[0]!;
    }
    final forms = kSpeechTitles[m[1]!.toLowerCase()]!;
    final name = m[3]!.toLowerCase();
    final fem = forms.length > 1 &&
        (name.endsWith('а') || name.endsWith('я')) &&
        !kSpeechSvMale.contains(name);
    var w = fem ? forms[1] : forms[0];
    if (m[1]![0] != m[1]![0].toLowerCase()) w = w[0].toUpperCase() + w.substring(1);
    // Името не се поглъща (поглед напред) — инак втората от две титли
    // („Свв. мчч. Гурий") оставаше неразгъната.
    return w + (m[2]!.isEmpty ? ' ' : m[2]!);
  });
  // Знаци, които гласът би прочел като нещо странно.
  t.sub(_re(r'^\s*[•▪◦·]\s*'), (_) => '');
  t.sub(_re(r'\s*[•▪◦]\s*'), (_) => ', ');
  t.sub(_re(r'\s*-+>\s*'), (_) => ' – ');
  t.sub(_re(r'§\s*(\d+)'), (m) {
    final n = int.parse(m[1]!);
    return n < 10000 ? 'параграф ${cardinal(n)}' : m[0]!;
  });
}

/// Титли, които са и обикновени думи (pilot.AMBIG_TITLES).
const _ambigTitles = {'прав'};
final _afterSvet = RegExp(r'(?<![А-Яа-я])[Сс]вет(?:и|а|ите)\s*$', unicode: true);

/// Титлите за много светии — „Св. мчч." → „Светите мъченици" (pilot.PLURAL_TITLES).
const _pluralTitles = {
  'мчч', 'мцц', 'мчци', 'свщмчч', 'сщмчч', 'прпмчч', 'прмчч', 'вмчч', 'свтт', //
  'прпп', 'препп', 'апп',
};

final _titleRe = RegExp(
    '(?<![А-Яа-я])(${(kSpeechTitles.keys.toList()..sort((a, b) => b.length - a.length)).join('|')})'
    // „Мчк Иполит" — в календара и без точка.
    r'(?:\.|(?<=[Мм]чк)(?=\s))(\s*)(?=([А-Яа-я]*))',
    caseSensitive: false,
    unicode: true);

// ── църковнославянското (cs_translit.py) ─────────────────────────────────

const _acute = '́';

/// Съкращение под титла → разгънато (ударенията — от cs_translit.ABBR).
const _csAbbr = {
  'гдⷭ҇ь': 'Госпо́д',
  'гдⷭ҇и': 'Го́споди',
  'гдⷭ҇нѧ': 'Госпо́дня',
  'а́гг҃лы': 'а́нгели',
  'іи҃лѧ': 'Изра́иля',
  'првⷣными': 'пра́ведними',
  'ст҃и': 'свя́ти',
  'іерⷭ҇ли́мѣ': 'Иерусали́ме',
  'премⷣростїю': 'прему́дростию',
};

const _csLetters = {
  'ѣ': 'е', 'ы': 'и', 'ѧ': 'я', 'ꙗ': 'я', 'ѹ': 'у', 'ꙋ': 'у', 'ѡ': 'о',
  'ѻ': 'о', 'ѿ': 'от', 'і': 'и', 'ї': 'и', 'є': 'е', 'ѯ': 'кс', 'ѱ': 'пс',
  'ѳ': 'ф', 'ѵ': 'и', 'ѕ': 'з', 'ꙁ': 'з', 'ꙃ': 'з', 'ѽ': 'о', 'ѫ': 'у',
  'Ѣ': 'Е', 'Ы': 'И', 'Ѧ': 'Я', 'Ꙗ': 'Я', 'Ѹ': 'У', 'Ꙋ': 'У', 'Ѡ': 'О',
  'Ѻ': 'О', 'Ѿ': 'От', 'І': 'И', 'Ї': 'И', 'Є': 'Е', 'Ѯ': 'Кс', 'Ѱ': 'Пс',
  'Ѳ': 'Ф', 'Ѵ': 'И', 'Ѕ': 'З', 'Ꙁ': 'З', 'Ꙃ': 'З', 'Ѽ': 'О', 'Ѫ': 'У',
};

const _csStress = {'́': _acute, '̀': _acute, '̑': _acute};
const _csDrop = '҆҅'; // дишане
final _csTitlo = RegExp('[҃҇ⷠ-ⷿ]');
final _csSign = RegExp('[ѣыѧꙗѹꙋѡѻѿіїєѯѱѳѵѕꙁꙃѽѫЀ-ЏѠ-ҁ'
    'Ꙁ-ꚟ҃-҉ⷠ-ⷿ̀̑]');
final _csToken = RegExp('[A-Za-zА-Яа-яЀ-ӿꙀ-ꚟ'
    '̀-ͯ҃-҉ⷠ-ⷿ]+');
final _csMark = RegExp('[́̀̑ѐѝЀЍ]');
const _bgVowels = 'аеиоуъюяАЕИОУЪЮЯ';

/// ⚠ Python нормализира (NFC/NFD); в Dart няма нормализация — тук
/// предварително съставените ѐ/ѝ се разлагат на ръка, другото в изворите
/// е вече разложено.
String _decompose(String s) => s
    .replaceAll('ѐ', 'ѐ')
    .replaceAll('ѝ', 'ѝ')
    .replaceAll('Ѐ', 'Ѐ')
    .replaceAll('Ѝ', 'Ѝ');

String _csKey(String w) =>
    _decompose(w).split('').where((c) => !_csDrop.contains(c)).join().toLowerCase();

String _csWord(String w) {
  final k = _csKey(w);
  if (_csTitlo.hasMatch(k)) {
    // Python спира при непознато; тук — без титлата, по-добре нещо.
    final out = _csAbbr[k] ?? k.replaceAll(_csTitlo, '');
    return w.isNotEmpty && w[0] != w[0].toLowerCase()
        ? out[0].toUpperCase() + out.substring(1)
        : out;
  }
  var s = _decompose(w)
      .split('')
      .where((c) => !_csDrop.contains(c))
      .map((c) => _csStress[c] ?? c)
      .join();
  s = s.replaceAll('оу', 'у').replaceAll('Оу', 'У');
  s = s.split('').map((c) => _csLetters[c] ?? c).join();
  s = s.replaceAll('$_acute$_acute', _acute);
  if (s.endsWith('ъ')) s = s.substring(0, s.length - 1); // краен ер
  if (s.split('').where(_bgVowels.contains).length < 2) s = s.replaceAll(_acute, '');
  return s;
}

/// Всяка църковнославянска дума → с български букви. Такава е думата с
/// буква или знак, каквито българският няма, И думата с ударение до нея.
void csConvert(SpokenText t) {
  final toks = _csToken.allMatches(t.text).toList();
  if (toks.isEmpty) return;
  final cs = [
    for (final m in toks) _csSign.hasMatch(m[0]!) || m[0]!.endsWith('ъ') || m[0]!.endsWith('Ъ')
  ];
  if (!cs.contains(true)) return;
  var changed = true;
  while (changed) {
    changed = false;
    for (var i = 0; i < toks.length; i++) {
      if (cs[i] || !_csMark.hasMatch(toks[i][0]!)) continue;
      if ((i > 0 && cs[i - 1]) || (i + 1 < toks.length && cs[i + 1])) {
        cs[i] = changed = true;
      }
    }
  }
  final which = {for (var i = 0; i < toks.length; i++) if (cs[i]) toks[i].start};
  t.sub(_csToken, (m) => which.contains(m.start) ? _csWord(m[0]!) : m[0]!);
}

// ── само за гласа на телефона ────────────────────────────────────────────

/// Гласът на Google ПРЕСКАЧА дума със знак за ударение (проба, 28.10.2026).
/// Ударено „о"/„у" става латинското „ó"/„ú" — то се чете правилно; другите
/// знаци се махат. Дължината на „о́" → „ó" пада с едно, позициите се пазят.
/// Числата — разговорно, както се казват (автора, 28.10.2026): „дванайсет",
/// „двайсет", „четиресет", „шейсет" вместо книжовното „-надесет/-десет".
/// Само за гласа на телефона — записите не се пипат.
const _spokenNumbers = [
  ('двадесет', 'двайсет'),
  ('тридесет', 'трийсет'),
  ('четиридесет', 'четиресет'),
  ('шестдесет', 'шейсет'),
];
final _teenStem = RegExp('(?<![А-Яа-я$_ownMark])' r'(един|два|три|четири|пет|шест|седем|осем|девет)надесет',
    caseSensitive: false);

void _colloquialNumbers(SpokenText t) {
  t.sub(_teenStem, (m) => '${m[1]}найсет');
  for (final (book, said) in _spokenNumbers) {
    t.sub(RegExp('(?<![А-Яа-я$_ownMark])$book', caseSensitive: false), (m) {
      final first = m[0]![0];
      return first == first.toLowerCase() ? said : said[0].toUpperCase() + said.substring(1);
    });
  }
}

/// Още съкращения — само за гласа на телефона (автора, 28.11.2026: „т.нар."
/// не се разгъваше). ⚠ НЕ в [expandAbbr]: той е общ с Python (сверката в
/// speech_text_test) и звукът от ElevenLabs вече е готов.
void _phoneAbbr(SpokenText t) {
  const nb = r'(?<![А-Яа-яЍѝ])';
  // Главна в текста → главна и в разгънатото („Ср." → „Сравни").
  String keep(String src, String w) =>
      src[0] != src[0].toLowerCase() ? w[0].toUpperCase() + w.substring(1) : w;
  void rule(String re, String Function(Match) to, {bool anyCase = true}) =>
      t.sub(RegExp(nb + re, caseSensitive: !anyCase, unicode: true), to);
  // [end] — може да е краят на изречението: следва ли главна, точката остава
  // („Полтавска губ. Починал" → „губерния. Починал").
  void plain(String re, String w, {bool anyCase = true, bool end = false}) =>
      rule(re, (m) {
        // ⚠ По самия текст, не в регулярния израз: без главни/малки там
        // [А-Я] хваща и малките.
        final after = RegExp(r'^\s+([А-ЯЍ])').firstMatch(m.input.substring(m.end));
        return keep(m[0]!, w) + (end && after != null ? '.' : '');
      }, anyCase: anyCase);
  // ⚠ Еднобуквените — само с малка: „Р. Иванов", „Н. Е. Пестов" са инициали.
  // „т.нар." — по следващата дума: „т.нар. бисквитки" → „така наречените",
  // „т. нар. „Светогорски томос“" → „така наречения".
  rule(r'т\.\s?нар\.(\s*)(?=[„"«(]?\s*([А-Яа-яЍѝ]*)(?:\s+([А-Яа-яЍѝ]+))?)', (m) {
    // Първата дума е прилагателно („Спорадски острови") — родът е по втората.
    var w = m[2]!.toLowerCase();
    if (RegExp(r'(ск|цк|жк|чк)и$').hasMatch(w) && m[3] != null) w = m[3]!.toLowerCase();
    final end = w.endsWith('а') || w.endsWith('я')
        ? 'ата'
        : w.endsWith('о') || w.endsWith('е')
            ? 'ото'
            : w.endsWith('и') && !RegExp(r'(ск|цк|жк|чк)и$').hasMatch(w)
                ? 'ите'
                : 'ия';
    return '${keep(m[0]!, 'така')} наречен$end${m[1]!.isEmpty ? ' ' : m[1]!}';
  });
  plain(r'в\s+т\.\s?ч\.', 'в това число');
  plain(r'т\.\s?к\.', 'тъй като');
  plain(r'бел\.\s?ред\.', 'бележка на редактора', end: true);
  plain(r'бел\.\s?пр\.', 'бележка на преводача', end: true);
  plain(r'бел\.\s?авт?\.', 'бележка на автора', end: true);
  plain(r'бел\.', 'бележка');
  plain(r'букв\.', 'буквално');
  plain(r'пр\.\s?н\.\s?е\.', 'преди новата ера', anyCase: false, end: true);
  plain(r'сл\.\s?н\.\s?е\.', 'от новата ера', anyCase: false, end: true);
  plain(r'(?<=година\s)н\.\s?е\.', 'от новата ера', anyCase: false, end: true);
  plain(r'н\.\s?е\.', 'новата ера', anyCase: false, end: true);
  plain(r'и\s+пр\.', 'и прочие', end: true);
  plain(r'вел\.\s?кн\.', 'велик княз');
  plain(r'кн\.(?=\s*[А-Я])', 'княз', anyCase: false);
  plain(r'кн\.(?=\s*\d)', 'книга');
  plain(r'т\.(?=\s*(?:[IVXLC]+|\d))', 'том');
  plain(r'стр\.(?=\s*\d)', 'страница');
  plain(r'бр\.(?=\s*\d)', 'брой');
  plain(r'лл\.(?=\s*\d)', 'листове');
  plain(r'л\.(?=\s*\d)', 'лист', anyCase: false);
  plain(r'поч\.', 'починал', anyCase: false);
  plain(r'изд\.', 'издание');
  plain(r'нач\.', 'началото на');
  plain(r'кр\.', 'края на', anyCase: false);
  plain(r'ср\.', 'сравни');
  plain(r'ул\.', 'улица');
  plain(r'губ\.', 'губерния', end: true);
  plain(r'обл\.', 'област', end: true);
  plain(r'р\.(?=\s*[А-Я])', 'река', anyCase: false);
  plain(r'гр\.(?=\s*[А-Я][а-я])', 'град', anyCase: false);
  plain(r'гр\.', 'гръцки');
  plain(r'лат\.', 'латински');
  rule(r'(към|до)\s+[Ее]вр\.', (m) => '${m[1]} евреите', anyCase: false);
  plain(r'евр\.', 'еврейски');
  plain(r'гръц\.', 'гръцки');
  plain(r'сп\.', 'списание', anyCase: false);
  plain(r'с\.(?=\s*\d)', 'страница', anyCase: false);
  plain(r'гл\.(?=\s*(?:\d|[IVXLC]+\b))', 'глава');
  plain(r'рус\.', 'руски');
  plain(r'англ\.', 'английски');
  plain(r'посл\.', 'послание');
  plain(r'канд\.\s?ист\.\s?науки', 'кандидат на историческите науки');
  plain(r'канд\.', 'кандидат');
  plain(r'прот\.(?=\s*[А-Я])', 'протойерей');
  plain(r'свещ\.', 'свещеник', end: true);
  plain(r'архим\.', 'архимандрит');
  plain(r'йером\.', 'йеромонах');
  rule(r'игум\.(\s*)(?=([А-Яа-я]*))', (m) {
    final n = m[2]!.toLowerCase();
    final fem = n.endsWith('а') || n.endsWith('я');
    return keep(m[0]!, fem ? 'игумения' : 'игумен') + (m[1]!.isEmpty ? ' ' : m[1]!);
  });
  rule(r'дн\.(\s*)(?=([А-Яа-я]*))', (m) {
    final n = m[2]!.toLowerCase();
    final fem = n.endsWith('а') || n.endsWith('я');
    return keep(m[0]!, fem ? 'днешна' : 'днешен') + (m[1]!.isEmpty ? ' ' : m[1]!);
  });
  t.sub(RegExp(r'(\d)\s*ч\.(?=\s*\d)'), (m) => '${m[1]} часа и');
  t.sub(RegExp(r'(\d)\s*ч\.'), (m) => '${m[1]} часа');
  t.sub(RegExp(r'(\d)\s*мин\.'), (m) => '${m[1]} минути');
  // „ч. 1" — част (часовете вече са разгънати отгоре).
  plain(r'ч\.(?=\s*\d)', 'част', anyCase: false);
  t.sub(RegExp(r'(\d)\s*хил\.'), (m) => '${m[1]} хиляди');
  t.sub(RegExp(r'(\d)\s*км(?![А-Яа-я])'), (m) => '${m[1]} километра');
}

/// Многоточието (автора, 28.11.2026: на места гласът казва „точка, точка,
/// точка"). Залепено след дума („дума...") — пауза, остава. Иначе:
/// - в началото / след кавичка или скоба („„... и от Сина") — маха се;
/// - след „?", „!", „," и пр. („Господи!...") — маха се, знакът стига;
/// - само между интервали („дума ... дума") — става запетая.
/// ⚠ Поправките на автора („–, ... това") идват СЛЕД това — не се пипат.
void _ellipsis(SpokenText t) {
  t.sub(RegExp(r'\.{4,}|\.\s\.\s\.|…\.+|\.+…'), (_) => '...');
  t.sub(RegExp(r'(^|[„"«(\[“])\s*(?:\.{3}|…)\s*'), (m) => m[1]!);
  t.sub(RegExp(r'([?!,;:])\s*(?:\.{3}|…)'), (m) => m[1]!);
  t.sub(RegExp(r'(?<=[^\s])\s+(?:\.{3}|…)(?=\s)'), (_) => ',');
}

SpokenText _forPhoneVoice(SpokenText t) {
  // Кой говори („И:", „К:", „Ц:" в „Разговори…") — не се казва (автора,
  // 28.11.2026: „И:" се чуваше като съюза „и", „К:" — не). Само една главна
  // с двоеточие в началото или след края на изречение.
  t.sub(RegExp(r'(?:^|(?<=[.!?…»“”"]\s))\s*[А-ЯЍ]:\s+'), (_) => '');
  _phoneAbbr(t);
  _ellipsis(t);
  _colloquialNumbers(t);
  // Тирето между думи — като запетая, инак гласът ги слива (автора, 07.11.2026).
  t.sub(RegExp(',?[ \u00a0]+[–—][ \u00a0]+'), (_) => ', ');
  t.sub(RegExp('([оОуУ])[́̀̑]'), (m) => switch (m[1]) {
        'о' => 'ó',
        'О' => 'Ó',
        'у' => 'ú',
        _ => 'Ú',
      });
  t.sub(RegExp('[́̀̑]'), (_) => '');
  t.sub(RegExp('ѐ'), (_) => 'е');
  t.sub(RegExp(_ownMark), (_) => '');
  return t;
}
