// phone_voice.dart
//
// Четене на глас с гласа на ТЕЛЕФОНА (Google, безплатно, без мрежа) — за
// всяко четиво, и за онези без запис (замисъл на автора, 28.10.2026). Записът
// ([AudioPlayback]) остава по-доброто: свален ли е, слушалките пускат него.
//
// ⚠ Гласът получава НЕ показания текст, а разгънатия (speech_text.dart):
// годините, съкращенията и препратките — с думи.
//
// ⚠ ЦЕЛИ АБЗАЦИ, не изречения: гласът чете с по-добра интонация, когато вижда
// повече. Коя дума чете, той съобщава сам (мерено на Honor, 28.10.2026: дума
// по дума, ~15 знака в секунда) — оттам идва маркирането на изречението.
//
// ⚠ Пауза в Android няма — „пауза" спира, а „пусни" почва изречението отначало.

import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_tts/flutter_tts.dart';

import 'audiobook.dart';
import 'speech_tables.g.dart' show kSpeechTitles;
import 'speech_text.dart';
import 'test_mode.dart' show PhoneStress;
import 'year_voice.dart' show YearWords;

/// Готов ли е гласът на телефона.
enum PhoneVoiceState {
  ready,

  /// Няма български глас (или двигател) — може да се свали.
  noBulgarian,
}

/// Двигателят — един за цялото приложение.
class PhoneVoice {
  PhoneVoice._();

  static final FlutterTts _tts = FlutterTts();
  static const _channel = MethodChannel('isihiabg/update');
  static const _google = 'com.google.android.tts';

  /// „1,0×" в плейъра. Обичайното на Android (0.5) звучеше бързо и
  /// напрегнато (автора, 29.10.2026) — със степен и половина по-бавно.
  static const baseRate = 0.425;

  /// Знаци в секунда — за приблизителното време в плейъра (~15 при 0.5).
  static const charsPerSecond = 15.0 * baseRate / 0.5;

  static Future<PhoneVoiceState>? _ready;
  static PhoneVoicePlayback? _owner;

  static Future<PhoneVoiceState> ready() => _ready ??= _init();

  static Future<PhoneVoiceState> _init() async {
    try {
      final engines = ((await _tts.getEngines) as List?)?.cast<Object?>() ?? const [];
      if (engines.contains(_google)) await _tts.setEngine(_google);
      final available = await _tts.isLanguageAvailable('bg-BG');
      if (available != true) {
        audioLogAdd('гласът на устройството: няма български (двигатели: $engines)');
        _ready = null; // да се провери пак, след като човекът го свали
        return PhoneVoiceState.noBulgarian;
      }
      await _tts.setLanguage('bg-BG');
      // Гласът без мрежа, ако го има — мрежовият спира без връзка.
      final voices = ((await _tts.getVoices) as List?) ?? const [];
      Map? local;
      for (final v in voices) {
        if (v is Map && '${v['locale']}'.toLowerCase().startsWith('bg') &&
            '${v['network_required']}' != '1' &&
            '${v['name']}'.contains('-x-')) {
          local = v;
          break;
        }
      }
      if (local != null) {
        await _tts.setVoice({'name': '${local['name']}', 'locale': '${local['locale']}'});
      }
      // Темпото ([baseRate] × скоростта) и височината — от плейъра.
      await VoiceSetting.loadOnce();
      await _tts.setSpeechRate(baseRate * VoiceSetting.speed.value);
      await _tts.setPitch(VoiceSetting.pitch.value);
      VoiceSetting.speed.notifier.addListener(_onTone);
      VoiceSetting.pitch.notifier.addListener(_onTone);
      await PhoneStress.loadOnce();
      await YearWords.loadOnce();
      await _tts.awaitSpeakCompletion(false);
      _tts.setProgressHandler((_, s, e, _) => _owner?._onProgress(s, e));
      _tts.setStartHandler(() => _owner?._started = true);
      _tts.setCompletionHandler(() => _owner?._onDone());
      _tts.setErrorHandler((msg) => _owner?._onError('$msg'));
      audioLogAdd('гласът на устройството: готов (${local?['name'] ?? 'по подразбиране'})');
      return PhoneVoiceState.ready;
    } catch (e) {
      audioLogAdd('гласът на устройството: грешка при подготовка — $e');
      _ready = null;
      return PhoneVoiceState.noBulgarian;
    }
  }

  /// Нова скорост или височина: важи от следващото изговаряне, затова
  /// звучащото изречение се почва отново с нея.
  static Future<void> _onTone() async {
    await _tts.setSpeechRate(baseRate * VoiceSetting.speed.value);
    await _tts.setPitch(VoiceSetting.pitch.value);
    final o = _owner;
    if (o != null && o.playing.value && o.sentence.value >= 0) {
      await o._speakFrom(o.sentence.value);
    }
  }

  /// „Чуй" в панела за ударението: казва [text] веднага; четенето, ако
  /// върви, спира (продължава от изречението с ▶).
  static Future<void> preview(String text) async {
    if (await ready() != PhoneVoiceState.ready) return;
    final o = _owner;
    if (o != null && o.playing.value) await o.toggle();
    await _tts.stop();
    await _tts.speak(text);
  }

  /// Отваря екрана на Google за сваляне на гласовете. false — не се отвори.
  static Future<bool> install() async {
    try {
      return await _channel.invokeMethod<bool>('ttsInstall') ?? false;
    } catch (_) {
      return false;
    }
  }
}

// ── текстът ──────────────────────────────────────────────────────────────

/// Блок от четивото: текстът (както в цитатите/търсенето) + връзките в него
/// и местата, които гласът прескача (номерата на бележките под линия).
class ReadingBlock {
  final String text;
  final List<SpeechLink> links;
  final List<(int, int)> drop;
  const ReadingBlock(this.text, [this.links = const [], this.drop = const []]);

  /// Друг блок, сложен отзад с [sep] между тях.
  ReadingBlock join(ReadingBlock b, String sep) {
    final d = text.length + sep.length;
    return ReadingBlock(text + sep + b.text, [
      ...links,
      for (final (x, y, h) in b.links) (x + d, y + d, h),
    ], [
      ...drop,
      for (final (x, y) in b.drop) (x + d, y + d),
    ]);
  }

  ReadingBlock prefixed(String head) => head.isEmpty ? this : ReadingBlock(head).join(this, '');
}

final _tag = RegExp(r'<[^>]+>');
/// Има ли какво да се чете — поне една буква или цифра.
final _hasWord = RegExp(r'[\p{L}\p{N}]', unicode: true);
final _href = RegExp(r'''href\s*=\s*["']([^"']*)["']''');

/// HTML → [ReadingBlock]. Текстът е ТОЧНО като в четеца (`_plainOf`: без
/// таговете, празното свито до един интервал, без краищата) — инак позициите
/// не съвпадат с маркирането.
///
/// [decode] — разкодиране на знаците (`&ndash;`…), ако четецът го прави
/// (reader_screen: `decodeEntities`). Прилага се на всяко парче между
/// таговете — знак никога не минава през таг, тъй че позициите остават.
ReadingBlock readingBlockOf(String html, {String Function(String)? decode}) {
  final raw = StringBuffer();
  final links = <(int, int, String)>[];
  final drop = <(int, int)>[];
  final openA = <(int, String?)>[];
  final openSup = <int>[];
  var last = 0;
  String piece(String x) => decode == null ? x : decode(x);
  for (final m in _tag.allMatches(html)) {
    raw.write(piece(html.substring(last, m.start)));
    last = m.end;
    final t = m[0]!.toLowerCase();
    final at = raw.length;
    if (t.startsWith('<a ') || t == '<a>') {
      openA.add((at, _href.firstMatch(m[0]!)?[1]));
    } else if (t.startsWith('</a')) {
      if (openA.isNotEmpty) {
        final (s, h) = openA.removeLast();
        if (h != null && at > s) links.add((s, at, h));
      }
    } else if (t.startsWith('<sup')) {
      openSup.add(at);
    } else if (t.startsWith('</sup')) {
      if (openSup.isNotEmpty) {
        final s = openSup.removeLast();
        if (at > s) drop.add((s, at));
      }
    }
  }
  raw.write(piece(html.substring(last)));
  final r = raw.toString();
  // Свиване на празното, с карта стара позиция → нова.
  final out = StringBuffer();
  final map = List<int>.filled(r.length + 1, 0);
  var inSpace = false;
  for (var i = 0; i < r.length; i++) {
    map[i] = out.length;
    final c = r.codeUnitAt(i);
    // Като `\s` в RegExp на Dart (с което работят четците): и NBSP, и
    // другите празни знаци на Unicode.
    final ws = (c >= 0x09 && c <= 0x0D) || c == 0x20 || c == 0xA0 || c == 0x1680 ||
        (c >= 0x2000 && c <= 0x200A) || c == 0x2028 || c == 0x2029 || c == 0x202F ||
        c == 0x205F || c == 0x3000 || c == 0xFEFF;
    if (ws) {
      if (!inSpace) out.write(' ');
      inSpace = true;
    } else {
      out.write(r[i]);
      inSpace = false;
    }
  }
  map[r.length] = out.length;
  var s = out.toString();
  final lead = s.length - s.trimLeft().length;
  s = s.trim();
  int pos(int i) => (map[i] - lead).clamp(0, s.length);
  return ReadingBlock(s, [
    for (final (a, b, h) in links)
      if (pos(b) > pos(a)) (pos(a), pos(b), h),
  ], [
    for (final (a, b) in drop)
      if (pos(b) > pos(a)) (pos(a), pos(b)),
  ]);
}

// Съкращения, след чиято точка изречението НЕ свършва (accent.NO_SPLIT).
final _noSplit = {
  'св', 'свт', 'свв', 'прп', 'преп', 'мч', 'мчк', 'ап', 'равноап', 'гл', 'вж', 'срв',
  'стр', 'архим', 'йером', 'йеросхим', 'еп', 'митр', 'прот', 'о', 'т', 'е',
  'напр', 'др', 'сл', 'пр', 'р', 'ок', 'бел', 'вл', 'ст', 'изд', 'т.е',
  // Само тук (маркирането): „в с. Скрино", „гр. Солун".
  'с', 'гр',
  // Двусловната книга „Прем. Солом. 4:9" (без връзка), само тук (18.12.2026).
  'прем',
  // Разгъваните само за гласа (_phoneAbbr, 28.11.2026) — пред име или число.
  // Тези, след които може да свърши изречение („губ.", „свещ.", „ред."), НЕ.
  'нар', 'кн', 'ул', 'бр', 'л', 'лл', 'поч', 'нач', 'кр', 'канд', 'посл',
  'игум', 'дн', 'лат', 'евр', 'гръц', 'рус', 'англ', 'букв', 'вел', 'сп', 'ч',
  // ⚠ И всички титли („Вмч. Артемий", „Свв. мчч. Гурий") — инак при паузите
  // „Великомъченик" се чете като отделно изречение (автора, 02.11.2026).
  ...kSpeechTitles.keys,
};
final _sentEnd = RegExp('[.!?…]+[»“”"\')\\]]*(?=\\s+[„"«(–—-]?\\s*[А-ЯA-ZЍ])');
final _wordBefore = RegExp(r'([А-Яа-яA-Za-z.]+)$');

/// Изреченията на текста като (начало, край). Нов ред също дели.
/// Вътре във връзка [links] изречението НЕ свършва: „(срв. Прем. Солом. 4:9)"
/// се делеше след „Прем." и препратката оставаше разкъсана — нито се
/// разгъваше, нито се прескачаше (автора, 18.12.2026).
List<(int, int)> splitSentences(String text, [List<SpeechLink> links = const []]) {
  final out = <(int, int)>[];
  var lineStart = 0;
  for (final line in text.split('\n')) {
    var last = 0;
    for (final m in _sentEnd.allMatches(line)) {
      final before = _wordBefore.firstMatch(line.substring(last, m.start));
      final bw = before?[1] ?? '';
      var word = bw.toLowerCase();
      while (word.endsWith('.')) {
        word = word.substring(0, word.length - 1);
      }
      // Слято „св.ап. Петър" — решава последното („ап"), не цялото „св.ап"
      // (автора, 28.11.2026: пауза между „свети апостол" и името).
      // ⚠ Еднобуквеното не: „пр.н.е. В Рим" свършва („е" е в списъка).
      final tail = word.contains('.') ? word.substring(word.lastIndexOf('.') + 1) : '';
      final at = lineStart + m.start;
      if (links.any((l) => l.$1 <= at && at < l.$2 - 1)) continue;
      final closers = m[0]!.replaceAll(RegExp('[»“”"\')\\]]+\$'), '');
      if (m[0]!.startsWith('.') && closers.length == 1 &&
          (_noSplit.contains(word) || (tail.length > 1 && _noSplit.contains(tail)) ||
              (bw.length == 1 && bw != bw.toLowerCase()))) {
        continue;
      }
      var cut = m.end;
      while (cut < line.length && line[cut] == ' ') {
        cut++;
      }
      out.add((lineStart + last, lineStart + cut));
      last = cut;
    }
    if (last < line.length && line.substring(last).trim().isNotEmpty) {
      out.add((lineStart + last, lineStart + line.length));
    }
    lineStart += line.length + 1;
  }
  return out;
}

// ── плейърът ─────────────────────────────────────────────────────────────

/// Едно изречение: блокът му и мястото в него.
typedef PhoneSentence = (int block, int start, int end);

class PhoneVoicePlayback implements ReadAloud {
  final String id;
  final List<ReadingBlock> blocks;
  final List<PhoneSentence> sents;
  @override
  final AudioChapter chapter;

  @override
  final ValueNotifier<int> sentence = ValueNotifier(-1);
  @override
  final ValueNotifier<bool> playing = ValueNotifier(false);
  @override
  final ValueNotifier<double> position = ValueNotifier(0);

  @override
  VoidCallback? onFinished;
  @override
  VoidCallback? onUserAction;
  @override
  Future<Duration> Function(int to)? onCaptionSkip;

  /// Гласът се спъна — съобщение за човека.
  void Function(String message)? onError;

  bool _completed = false;
  int _gen = 0;

  // Тръгнало ли е изговарянето — закъсняло „свърших" от спряното преди
  // него не бива да прескочи напред.
  bool _started = false;

  // Изговаряното в момента: блок, откъде, докъде, текстът за гласа.
  int _uBlock = -1, _uFrom = 0, _uEnd = 0;
  SpokenText? _uSpoken;

  /// Първият блок на тропарите след житието (-1 — няма) — виж
  /// [VoiceTroparia]. Не се ли четат, четенето свършва преди него.
  final int prayerBlock;
  int _limit = 1 << 30; // блоковете от него нататък не се четат

  PhoneVoicePlayback._(this.id, this.blocks, this.sents, this.chapter, this.prayerBlock);

  /// [part] — ключ на главата; [blocks] — блоковете ѝ поред;
  /// [prayerBlock] — откъде почват тропарите (-1 — няма).
  factory PhoneVoicePlayback(String id, String part, List<ReadingBlock> blocks,
      {int prayerBlock = -1}) {
    final sents = <PhoneSentence>[];
    for (var b = 0; b < blocks.length; b++) {
      for (final (s, e) in splitSentences(blocks[b].text, blocks[b].links)) {
        sents.add((b, s, e));
      }
    }
    var t = 0.0;
    final list = <AudioSentence>[];
    for (final (b, s, e) in sents) {
      // Неизговаряното (източникът накрая) — без време: инак краят на
      // гласа ([readEnd]) беше след него и преходът влизаше чак там, а не
      // под последното изречение (автора, 31.10.2026).
      final silent = blocks[b].drop.any((r) => r.$1 <= s && e <= r.$2);
      final d = silent ? 0.0 : (e - s) / PhoneVoice.charsPerSecond;
      list.add(AudioSentence(t, t + d, blocks[b].text.substring(s, e), const []));
      t += d;
    }
    return PhoneVoicePlayback._(id, blocks, sents, AudioChapter(part, '', t, list), prayerBlock);
  }

  /// Пуснато (от човека) от изречение [k]: от житието — до тропарите; от
  /// самите тропари или при включена настройка — докрай.
  void _limitFor(int k) {
    final b = sents.isEmpty ? 0 : sents[k.clamp(0, sents.length - 1)].$1;
    _limit = (prayerBlock > 0 && !VoiceTroparia.value && b < prayerBlock) ? prayerBlock : 1 << 30;
  }

  @override
  double get readEnd {
    var last = sents.length - 1;
    while (last > 0 && sents[last].$1 >= _limit) {
      last--;
    }
    return last < 0 ? 0 : chapter.sentences[last].end;
  }

  @override
  String get mediaId => 'phone:$id:${chapter.part}';

  @override
  bool get isPhoneVoice => true;

  @override
  bool get completed => _completed;

  @override
  Future<void> start({int fromSentence = 0}) {
    _limitFor(fromSentence);
    return _speakFrom(fromSentence);
  }

  Future<void> _speakFrom(int k) async {
    if (sents.isEmpty) return;
    k = k.clamp(0, sents.length - 1);
    final gen = ++_gen;
    _completed = false;
    if (await PhoneVoice.ready() != PhoneVoiceState.ready || gen != _gen) {
      if (gen == _gen) _onError('няма български глас');
      return;
    }
    PhoneVoice._owner = this;
    final (b, from, _) = sents[k];
    final text = blocks[b].text;
    // Дълъг абзац — до края на изречение под ~3500 знака (таванът на
    // Android е 4000).
    var end = text.length;
    // Паузи (от плейъра) — по едно изречение, паузата идва между тях.
    if (VoiceSetting.pause.value >= 0.05) {
      end = sents[k].$3;
    } else if (end - from > 3500) {
      for (var j = k; j < sents.length && sents[j].$1 == b; j++) {
        if (sents[j].$3 - from > 3500 && j > k) break;
        end = sents[j].$3;
      }
    }
    final blk = blocks[b];
    final shown = text.substring(from, end);
    final (shielded, said) = PhoneStress.shield(shown);
    var links = [
      for (final (x, y, h) in blk.links)
        if (x >= from && y <= end) (x - from, y - from, h),
    ];
    final drop = [
      for (final (x, y) in blk.drop)
        if (x >= from && y <= end) (x - from, y - from),
    ];
    if (!VoiceBibleRefs.value) {
      final refs = bibleRefParens(shown, links);
      bool inRef((int, int) s) => refs.any((r) => s.$1 < r.$2 && r.$1 < s.$2);
      links = [for (final l in links) if (!inRef((l.$1, l.$2))) l];
      drop
        ..removeWhere(inRef)
        ..addAll(refs);
    }
    final spoken = speechText(shown, spans: shielded, links: links, drop: drop);
    PhoneStress.apply(spoken);
    PhoneStress.unshield(spoken, said);
    _uBlock = b;
    _uFrom = from;
    _uEnd = end;
    _uSpoken = spoken;
    _setSentence(k);
    playing.value = true;
    _started = false;
    await PhoneVoice._tts.stop();
    if (gen != _gen) return;
    final text0 = spoken.text.trim();
    // „…тишина.” (Мат. 8:26). В…" — препратката е отделно изречение; без нея
    // остава само „." и гласът казва „точка" (автора, 30.11.2026). Без нито
    // една буква или цифра няма какво да се чете.
    if (!_hasWord.hasMatch(text0)) {
      _started = true;
      _onDone();
      return;
    }
    await PhoneVoice._tts.speak(spoken.text);
  }

  void _setSentence(int k) {
    sentence.value = k;
    position.value = chapter.sentences[k].start;
  }

  void _onProgress(int s, int e) {
    final sp = _uSpoken;
    if (sp == null || sp.text.isEmpty) return;
    final (a, _) = sp.sourceRange(s, e > s ? e : s + 1);
    final abs = _uFrom + a;
    var k = sentence.value < 0 ? 0 : sentence.value;
    while (k + 1 < sents.length && sents[k + 1].$1 == _uBlock && sents[k + 1].$2 <= abs) {
      k++;
    }
    if (k != sentence.value) sentence.value = k;
    final st = sents[k];
    position.value = chapter.sentences[k].start +
        ((abs - st.$2).clamp(0, st.$3 - st.$2)) / PhoneVoice.charsPerSecond;
  }

  void _onDone() {
    if (!playing.value || !_started) return;
    _started = false;
    // Следващото: остатъкът от дългия абзац или първото изречение нататък.
    var next = -1;
    for (var j = 0; j < sents.length; j++) {
      final (b, s, _) = sents[j];
      if ((b == _uBlock && s >= _uEnd) || b > _uBlock) {
        next = j;
        break;
      }
    }
    // Тропарите след житието — краят е преди тях.
    if (next >= 0 && sents[next].$1 >= _limit) {
      audioLogAdd('гласът на устройството: край преди тропарите');
      next = -1;
    }
    if (next < 0) {
      // ⚠ Първо „свърших“, после „спрях“: слушателят на `playing` вижда
      // незавършено спиране като прекъсване и маха прехода — звънът
      // замлъкваше при последната дума и почваше отначало (31.10.2026).
      _completed = true;
      playing.value = false;
      _uSpoken = null;
      onFinished?.call();
      return;
    }
    final pause = VoiceSetting.pause.value;
    if (pause < 0.05) {
      unawaited(_speakFrom(next));
      return;
    }
    // Между абзаците — двойна. Спре ли човекът или прескочи междувременно,
    // [_gen] вече е друг.
    final gen = _gen;
    final ms = (pause * (sents[next].$1 != _uBlock ? 2 : 1) * 1000).round();
    Future.delayed(Duration(milliseconds: ms), () {
      if (gen == _gen && playing.value) unawaited(_speakFrom(next));
    });
  }

  void _onError(String msg) {
    audioLogAdd('гласът на устройството: грешка — $msg');
    _gen++;
    playing.value = false;
    onError?.call(msg);
  }

  @override
  Future<void> seekToSentence(int i, {bool user = true}) async {
    if (sents.isEmpty) return;
    if (user) onUserAction?.call();
    i = i.clamp(0, sents.length - 1);
    if (user) _limitFor(i);
    if (playing.value) {
      await _speakFrom(i);
    } else {
      _completed = false;
      _setSentence(i);
    }
  }

  @override
  Future<void> toggle() async {
    onUserAction?.call();
    if (playing.value) {
      _gen++;
      playing.value = false;
      await PhoneVoice._tts.stop();
    } else {
      final k = _completed ? 0 : (sentence.value < 0 ? 0 : sentence.value);
      if (_completed) _limitFor(k);
      await _speakFrom(k);
    }
  }

  /// Назад/напред — по изречения: назад връща в началото на текущото, а
  /// ако то едва е почнало — на предишното.
  @override
  Future<void> skip(double seconds) async {
    final k = sentence.value < 0 ? 0 : sentence.value;
    final into = position.value - chapter.sentences[k].start;
    final to = seconds < 0 ? (into > 2 ? k : k - 1) : k + 1;
    if (to >= sents.length) return;
    await seekToSentence(to);
  }

  @override
  Future<void> seekTo(double t) => seekToSentence(chapter.indexAt(t));

  @override
  void resync() {}

  @override
  Future<void> dispose() async {
    _gen++;
    if (PhoneVoice._owner == this) {
      PhoneVoice._owner = null;
      await PhoneVoice._tts.stop();
    }
    sentence.dispose();
    playing.dispose();
    position.dispose();
  }
}
