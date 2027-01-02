// Преходът в края на житията (30.10.2026, по замисъл на автора): звън
// (камбани или клепало) влиза под последните думи, след няколко секунди
// пеенето се наслагва, звънът заглъхва плавно и остава едва доловим зад
// него, накрая двете затихват заедно — а следващото житие почва върху
// затихването. Без следващо — същото, като завършек.
//
// ⚠ Дудукът остава само за „Разговори…" (audio_outro.dart).
//
// Частите са в assets/audio_prehod (tools/tts/prehod.py): 9 звъна × 15
// откъса пеене; смесват се тук, на живо — затова влизането и затихването
// НЕ са в самите файлове. Времената са одобрени на слух от автора на
// страниците-проби (същите формули).

import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:just_audio/just_audio.dart';

import 'audio_outro.dart' show EndMusic;
import 'audiobook.dart' show audioLogAdd;

/// Времената (секунди) и силите (0–1).
class PrehodTiming {
  // 4 → 10 (автора, 22.12.2026): при 4 почваше „буквално при последните
  // думи“ — по-добре да е фон на последното (понякога и предпоследното) изречение.
  static const double lead = 10; // звънът влиза толкова преди края на гласа
  // Теофил: толкова след „Амин“ — музиката в записа тъкмо е заглъхнала (−40 dB).
  static const double afterMusic = 8.2;
  static const double fadeIn = 6; // звънът — от нищо до пълна сила
  static const double enter = 8; // пеенето влиза (от началото на звъна)
  static const double enterKlepalo = 9; // …след клепалото — малко по-късно
  static const double duck = 8; // звънът заглъхва зад пеенето
  static const double duckTo = 0.15; // …до толкова, и остава
  static const double chantIn = 5; // пеенето — от нищо до пълна сила
  static const double chantGain = 0.8;
  static const double chantLen = 40;
  static const double fadeOut = 12; // общото затихване накрая
  static const double nextAfterFade = 4; // следващото житие — толкова след началото на затихването
}

const int kPrehodZvan = 9; // 8 камбани + клепалото (последното)
const int kPrehodPesen = 15;

/// Кой звън и кое пеене за четиво [key] — ВИНАГИ едни и същи за едно
/// четиво (както дудуците на беседите), а различни четива ги редуват.
(int zvan, int pesen) prehodFor(String key) {
  if (prehodSledMuzika(key)) return (7, 8); // едни и същи в тома и в дневния изглед
  // FNV-1a — стабилно между пусканията (String.hashCode не е).
  var h = 0x811c9dc5;
  for (final c in key.codeUnits) {
    h = ((h ^ c) * 0x01000193) & 0xffffffff;
  }
  final n = h % (kPrehodZvan * kPrehodPesen);
  return (n % kPrehodZvan + 1, n ~/ kPrehodZvan % kPrehodPesen + 1);
}

/// „Повест за покаянието на Теофил" (23 юни) — единственото четиво със СВОЯ
/// музика в записа: след „Амин" тя се надига и стихва за ~9 s. Камбаните под
/// последните думи влизаха в конфликт с нея (автора, 02.01.2027).
bool prehodSledMuzika(String key) =>
    key == 'life|534' || (key.contains(' - 06(') && key.endsWith('/index_split_536.xhtml'));

/// Кога влиза звънът (секунди в записа). Обикновено — [PrehodTiming.lead]
/// преди края на гласа; при четиво със своя музика — след нея. Гласът на
/// телефона [phone] няма музика, там е както навсякъде.
double prehodStart(String key, {required double readEnd, required bool phone}) =>
    prehodSledMuzika(key) && !phone
        ? readEnd + PrehodTiming.afterMusic
        : readEnd - PrehodTiming.lead;

/// Силата на звъна в момент [t] от началото на прехода.
double prehodZvanGain(double t, double enter, double total) {
  var v = t < PrehodTiming.fadeIn ? math.pow(t / PrehodTiming.fadeIn, 2).toDouble() : 1.0;
  if (t >= enter) {
    v = t > enter + PrehodTiming.duck
        ? PrehodTiming.duckTo
        : PrehodTiming.duckTo +
            (1 - PrehodTiming.duckTo) * (0.5 + 0.5 * math.cos(math.pi * (t - enter) / PrehodTiming.duck));
  }
  if (t > total - PrehodTiming.fadeOut) v *= _qsin((total - t) / PrehodTiming.fadeOut);
  return v.clamp(0.0, 1.0);
}

/// Силата на пеенето в момент [t] от НЕГОВОТО начало.
double prehodPesenGain(double t) {
  const len = PrehodTiming.chantLen;
  var v = PrehodTiming.chantGain * _qsin(t / PrehodTiming.chantIn);
  if (t > len - PrehodTiming.fadeOut) v *= _qsin((len - t) / PrehodTiming.fadeOut);
  return v.clamp(0.0, 1.0);
}

double _qsin(double x) => math.sin(math.pi / 2 * x.clamp(0.0, 1.0));

class AudioPrehod implements EndMusic {
  // ⚠ Без собствено поемане на прекъсванията — като дудука.
  final AudioPlayer _z = AudioPlayer(handleInterruptions: false);
  final AudioPlayer _p = AudioPlayer(handleInterruptions: false);
  Timer? _tick;
  int _gen = 0;
  bool _active = false;
  bool _disposed = false;
  double _t = 0, _enter = PrehodTiming.enter, _total = 0;
  bool _pesenOn = false;
  double _master = 1; // за бързото затихване при прекъсване
  VoidCallback? _onNext;
  bool _nextDone = false;
  Completer<void>? _done;
  // Пазачът (автора, 01.01.2027): на всеки 2 s проверява дали звънът и
  // пеенето НАИСТИНА вървят (плейърът свири и позицията расте). Запънал ли
  // се е — тихо го подкарва на същото място, без да пипа другия.
  final Map<AudioPlayer, _Straj> _straj = {};

  @override
  bool get active => _active;

  double get _nextAt => _total - PrehodTiming.fadeOut + PrehodTiming.nextAfterFade;

  /// [key] — четивото (по него се избира комбинацията).
  @override
  Future<void> beginBed(String key, {double? seconds}) async {
    final gen = ++_gen;
    _tick?.cancel();
    final (z, p) = prehodFor(key);
    _active = true;
    _t = 0;
    _pesenOn = false;
    _master = 1;
    _onNext = null;
    _nextDone = false;
    _enter = z == kPrehodZvan ? PrehodTiming.enterKlepalo : PrehodTiming.enter;
    _total = _enter + PrehodTiming.chantLen;
    _straj
      ..[_z] = _Straj('assets/audio_prehod/zvan_$z.mp3')
      ..[_p] = _Straj('assets/audio_prehod/pesen_$p.mp3');
    final old = _done;
    if (old != null && !old.isCompleted) old.complete();
    _done = Completer<void>();
    audioLogAdd('преход: звън $z, пеене $p ($key)');
    // ⚠ Зареждането понякога се запъва (автора, 01.01.2027: „някой път
    // музиката в края не тръгва“) — до 3 опита, преди да се откажем.
    for (var opit = 1;; opit++) {
      try {
        await _z.setAsset('assets/audio_prehod/zvan_$z.mp3');
        await _p.setAsset('assets/audio_prehod/pesen_$p.mp3');
        if (gen != _gen) return;
        await _z.setVolume(0);
        await _p.setVolume(0);
        unawaited(_z.play());
        break;
      } catch (e) {
        if (gen != _gen) return;
        audioLogAdd('преход: не тръгна (опит $opit) — $e');
        if (opit >= 3) {
          _end();
          return;
        }
        await Future.delayed(Duration(milliseconds: 250 * opit));
        if (gen != _gen) return;
      }
    }
    // ⚠ Времето се НАТРУПВА на стъпки от най-много 60 ms (както при
    // дудука): задъха ли се нишката, силата не прескача — само се бави.
    final sw = Stopwatch()..start();
    var last = 0;
    _tick = Timer.periodic(const Duration(milliseconds: 40), (t) {
      if (gen != _gen || _disposed) {
        t.cancel();
        return;
      }
      final now = sw.elapsedMilliseconds;
      if (now - last > 400) audioLogAdd('преход: стъпката закъсня ${now - last} ms');
      _t += math.min(now - last, 60) / 1000;
      last = now;
      if (!_pesenOn && _t >= _enter) {
        _pesenOn = true;
        unawaited(_p.play());
      }
      unawaited(_z.setVolume(_master * prehodZvanGain(_t, _enter, _total)));
      if (_pesenOn) unawaited(_p.setVolume(_master * prehodPesenGain(_t - _enter)));
      _pazi(_z, _t, gen, 'звънът');
      if (_pesenOn) _pazi(_p, _t - _enter, gen, 'пеенето');
      if (!_nextDone && _onNext != null && _t >= _nextAt) _fireNext();
      if (_t >= _total) {
        t.cancel();
        audioLogAdd('преход: свърши');
        _end();
      }
    });
  }

  /// [want] — докъде би трябвало да е стигнал плейърът (секунди).
  void _pazi(AudioPlayer pl, double want, int gen, String name) {
    final s = _straj[pl];
    if (s == null || s.busy || want < s.next) return;
    s.next = want + 2;
    final pos = pl.position.inMilliseconds;
    final dur = pl.duration?.inMilliseconds;
    // Към края на файла позицията спира естествено — не е засечка.
    if (dur != null && want * 1000 > dur - 1500) return;
    final ok = pl.playing &&
        pl.processingState != ProcessingState.idle &&
        pl.processingState != ProcessingState.completed &&
        pos > s.lastPos + 400;
    s.lastPos = pos;
    if (ok || s.fixes >= 3) return;
    s.fixes++;
    s.busy = true;
    audioLogAdd('преход: $name се запъна (${pl.processingState.name}, '
        '${(pos / 1000).toStringAsFixed(1)} s вместо ${want.toStringAsFixed(1)} s) — подкарвам (${s.fixes})');
    () async {
      try {
        if (s.fixes > 1 || pl.processingState == ProcessingState.idle) {
          await pl.setAsset(s.asset);
          if (gen != _gen) return;
          await pl.seek(Duration(milliseconds: (want * 1000).round()));
        }
        if (gen != _gen) return;
        unawaited(pl.play());
      } catch (e) {
        audioLogAdd('преход: $name — подкарването не стана: $e');
      } finally {
        s.lastPos = pl.position.inMilliseconds;
        s.busy = false;
      }
    }();
  }

  void _fireNext() {
    _nextDone = true;
    final f = _onNext;
    _onNext = null;
    audioLogAdd('преход: следващото четиво');
    f?.call();
  }

  void _end() {
    _active = false;
    unawaited(_z.stop());
    unawaited(_p.stop());
    final d = _done;
    if (d != null && !d.isCompleted) d.complete();
  }

  /// Гласът свърши. [onNext] — в началото на общото затихване (+ малко),
  /// или веднага, ако то вече е минало. Връща false, ако е прекъснат.
  @override
  Future<bool> finish({required VoidCallback onNext}) async {
    if (!_active) {
      audioLogAdd('преход: finish — НЕ звучи');
      return false;
    }
    final gen = _gen;
    _onNext = onNext;
    if (_t >= _nextAt) _fireNext();
    await _done?.future;
    return gen == _gen;
  }

  /// Прекъсване от човека — бързо, но плавно затихване.
  @override
  Future<void> stop({double seconds = 1.0, String why = ''}) async {
    if (!_active) {
      _gen++;
      return;
    }
    audioLogAdd('преход: стоп ($why)');
    final gen = ++_gen;
    _tick?.cancel();
    _onNext = null;
    final from = _master;
    final steps = math.max(1, (seconds * 25).round());
    for (var i = 1; i <= steps; i++) {
      await Future.delayed(const Duration(milliseconds: 40));
      if (gen != _gen) return;
      _master = from * (1 - i / steps);
      unawaited(_z.setVolume(_master * prehodZvanGain(_t, _enter, _total)));
      if (_pesenOn) unawaited(_p.setVolume(_master * prehodPesenGain(_t - _enter)));
    }
    if (gen == _gen) _end();
  }

  @override
  Future<void> dispose() async {
    await stop(seconds: 0.8, why: 'четецът се затвори');
    _disposed = true;
    _tick?.cancel();
    await _z.dispose();
    await _p.dispose();
  }
}

class _Straj {
  _Straj(this.asset);
  final String asset;
  double next = 1.5; // първата проверка — 1,5 s след пускането
  int lastPos = 0;
  int fixes = 0;
  bool busy = false;
}
