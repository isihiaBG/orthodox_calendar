import 'dart:async';
import 'dart:io';

import 'package:audio_service/audio_service.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';

import 'audiobook.dart';
import 'chitalnya_books.dart';

/// Звукът във фонов режим (26.10.2026, доклад на автора: „Разговори…“ +
/// навигация в колата — на всяка минута-две звукът спира, а при връщане в
/// календара продължава сам, без ▶).
///
/// ⚠⚠ ПРИЧИНАТА: без услуга на преден план (foreground service) Android
/// смята приложението във фонов режим за „кеширано“ и ЗАМРАЗЯВА процеса —
/// и плейъра, и Dart кода (прескачането на надписите, бележките, следващата
/// беседа). Звукът спира насред изречение, без пауза; при връщане процесът
/// се размразява и всичко тръгва оттам, където е спряло. Huawei/Honor
/// замразяват особено рано.
///
/// Лекът е `audio_service`: докато има беседа, тече услуга „медия“ с
/// известие (▶/⏸, ±15 s) — и процесът остава жив. Пътьом идват бутоните на
/// слушалките, волана в колата и заключения екран.
///
/// ⚠ Тук е само МОСТЪТ. Плейърът остава [AudioPlayback]; бутоните в
/// известието викат същите методи като копчетата в четеца (действие на
/// човека — маха и музиката в края, както там).
///
/// ⚠ `androidStopForegroundOnPause: false` — нарочно. При пауза услугата
/// остава на преден план, инак ▶ от известието или волана при приложение
/// във фонов режим гърми на Android 12+ (стартиране на услуга от фонов
/// режим). Известието изчезва, щом беседата се затвори.
///
/// ⚠ НО на преден план услугата държи и процесора буден (PARTIAL_WAKE_LOCK
/// на audio_service се пуска само при спиране на предния план) — Android
/// се оплакваше от „приложение, което харчи батерията“ при оставен на пауза
/// плейър (автора, 29.10.2026). Затова след [_Handler.sleepAfter] на пауза
/// услугата спира изцяло; ▶ в приложението я пуска пак, от същото място.
///
/// ⚠⚠ „Спира изцяло“ НЕ сработваше до 19.12.2026: `idle` в audio_service
/// само деактивира сесията и вика `stopSelf()`, а услугата остава на преден
/// план и с wake lock-а (не се унищожава, докато MediaBrowser-ът на плъгина е
/// свързан). Плейърът затворен, а „островът“ стои и Android пак докладва
/// батерията (автора, 19.12.2026). Затова плъгинът е локално копие с кръпка —
/// виж `third_party/audio_service/PATCHED.md`.
///
/// ⚠⚠ ИКОНКИТЕ НА БУТОНИТЕ (27.10.2026): `audio_service` ги търси по име, а
/// чистачът на ресурси при release ги триеше — грешка при бутона −15 s,
/// услугата не минаваше на преден план, панел нямаше. Пази ги
/// `android/app/src/main/res/raw/keep.xml`. Разрешение за известия НЕ трябва
/// (медийното известие е изключено — мерено на Honor с отнето разрешение).
class AudioBackground {
  AudioBackground._();

  static _Handler? _handler;
  static Future<_Handler?>? _initing;

  static Future<_Handler?> _ensure() {
    if (_handler != null) return Future.value(_handler);
    return _initing ??= () async {
      final sw = Stopwatch()..start();
      audioLogAdd('фонова услуга: стартира…');
      try {
        _handler = await AudioService.init(
          builder: _Handler.new,
          config: const AudioServiceConfig(
            androidNotificationChannelId: 'isihiabg.orthodox_calendar.audio',
            androidNotificationChannelName: 'Четене на глас',
            androidNotificationIcon: 'mipmap/ic_launcher',
            androidStopForegroundOnPause: false,
            fastForwardInterval: Duration(seconds: 15),
            rewindInterval: Duration(seconds: 15),
            // Картинката в панела — смалена, иконата е 1417 px.
            artDownscaleWidth: 512,
            artDownscaleHeight: 512,
          ),
        );
        audioLogAdd('фонова услуга: готова за ${sw.elapsedMilliseconds} ms');
      } catch (e) {
        // Без услугата звукът пак върви — само не и дълго във фонов режим.
        audioLogAdd('фонова услуга: НЕ тръгна ($e)');
        debugPrint('AudioBackground: $e');
      }
      return _handler;
    }();
  }

  static const _channel = MethodChannel('isihiabg/update');

  /// Записва в дневника на звука състоянието на услугата според самия
  /// Android (на преден план ли е, пести ли се батерията, известията).
  /// ⚠ Диагностика (27.10.2026): след 2200 звукът пак замръзваше.
  static Future<void> logDiag(String when) async {
    try {
      final s = await _channel.invokeMethod<String>('audioDiag');
      audioLogAdd('$when — $s');
    } catch (e) {
      audioLogAdd('$when — диагностика: $e');
    }
  }

  /// Картинката в панела (автора, 27.10.2026): книга от „Читалня“ — корицата
  /// ѝ; всичко друго (житията от „Месецослов“ и пр.) — иконата на
  /// приложението. Услугата чете картинката от ФАЙЛ, не от assets/ —
  /// затова се копира веднъж във временната папка.
  static Future<Uri?> _art(String epubAsset) async {
    String asset = 'assets/icon.png';
    for (final b in kChitalnyaBooks) {
      if (b.epub == epubAsset) asset = b.cover;
    }
    try {
      final dir = Directory('${(await getTemporaryDirectory()).path}/audio_art');
      final f = File('${dir.path}/${asset.split('/').last}');
      if (!await f.exists()) {
        await dir.create(recursive: true);
        final data = await rootBundle.load(asset);
        await f.writeAsBytes(data.buffer.asUint8List(), flush: true);
      }
      return f.uri;
    } catch (e) {
      audioLogAdd('фонова услуга: без картинка ($e)');
      return null;
    }
  }

  /// Беседата [pb] започва — известието минава на нея. [epub] — пътят на
  /// книгата в assets/ (по него се избира картинката).
  static Future<void> attach(ReadAloud pb,
      {required String title, required String book, required String epub}) async {
    final h = await _ensure();
    h?._attach(pb, title, book, await _art(epub));
    if (h != null) audioLogAdd('фонова услуга: „$title“');
  }

  /// Беседата [pb] се затваря. ⚠ Услугата спира СЛЕД малко, не веднага: при
  /// преминаване към следващата беседа старата се затваря, а новата идва
  /// след секунда — спряна междувременно, услугата не може да тръгне пак,
  /// докато приложението е във фонов режим.
  static void detach(ReadAloud pb) => _handler?._detach(pb);
}

class _Handler extends BaseAudioHandler with SeekHandler {
  /// Колко да чака на пауза, преди да пусне телефона да заспи — дотогава
  /// плейърът в известията остава (автора, 29.10.2026: 3 мин; после нищо не
  /// се губи, ▶ в приложението продължава).
  static const sleepAfter = Duration(minutes: 3);

  ReadAloud? _pb;
  MediaItem? _item;
  Timer? _idleTimer;
  Timer? _sleepTimer;
  bool _asleep = false;
  int _lastSecond = -1;

  void _attach(ReadAloud pb, String title, String book, Uri? art) {
    _idleTimer?.cancel();
    _sleepTimer?.cancel();
    _asleep = false;
    _unlisten();
    _pb = pb;
    mediaItem.add(_item = MediaItem(
      id: pb.mediaId,
      title: title,
      album: book,
      artUri: art,
      duration: Duration(milliseconds: (pb.chapter.duration * 1000).round()),
    ));
    pb.playing.addListener(_push);
    pb.position.addListener(_onPosition);
    _push();
  }

  void _unlisten() {
    _pb?.playing.removeListener(_push);
    _pb?.position.removeListener(_onPosition);
  }

  void _detach(ReadAloud pb) {
    if (_pb != pb) return;
    _unlisten();
    _pb = null;
    _idleTimer?.cancel();
    _sleepTimer?.cancel();
    _idleTimer = Timer(const Duration(seconds: 8), () {
      if (_pb != null) return;
      playbackState.add(playbackState.value.copyWith(
        playing: false,
        processingState: AudioProcessingState.idle,
      ));
      mediaItem.add(null);
    });
  }

  // Позицията в известието — веднъж в секунда стига (лентата я дорисува).
  void _onPosition() {
    final s = _pb?.position.value.floor() ?? -1;
    if (s != _lastSecond) {
      _lastSecond = s;
      _push();
    }
  }

  void _push() {
    final pb = _pb;
    if (pb == null) return;
    final playing = pb.playing.value;
    if (playing) {
      _sleepTimer?.cancel();
      _sleepTimer = null;
      if (_asleep) {
        // Услугата е спряна — тръгва пак с известието (приложението е
        // отпред: ▶ е натиснато в него).
        _asleep = false;
        audioLogAdd('фонова услуга: събужда се');
        mediaItem.add(_item);
      }
    } else if (_asleep) {
      return;
    } else {
      _sleepTimer ??= Timer(sleepAfter, _sleep);
    }
    playbackState.add(PlaybackState(
      controls: [
        MediaControl.rewind,
        playing ? MediaControl.pause : MediaControl.play,
        MediaControl.fastForward,
      ],
      systemActions: const {MediaAction.seek},
      androidCompactActionIndices: const [0, 1, 2],
      processingState: pb.completed ? AudioProcessingState.completed : AudioProcessingState.ready,
      playing: playing,
      updatePosition: Duration(milliseconds: (pb.position.value * 1000).round()),
      speed: 1.0,
    ));
  }

  void _sleep() {
    _sleepTimer = null;
    if (_pb == null || _pb!.playing.value) return;
    _asleep = true;
    audioLogAdd('фонова услуга: спира — пауза от ${sleepAfter.inSeconds} s');
    playbackState.add(playbackState.value.copyWith(
      playing: false,
      processingState: AudioProcessingState.idle,
    ));
  }

  @override
  Future<void> play() async {
    final pb = _pb;
    if (pb != null && !pb.playing.value) await pb.toggle();
  }

  @override
  Future<void> pause() async {
    final pb = _pb;
    if (pb != null && pb.playing.value) await pb.toggle();
  }

  @override
  Future<void> stop() => pause();

  @override
  Future<void> fastForward() async => _pb?.skip(15);

  @override
  Future<void> rewind() async => _pb?.skip(-15);

  @override
  Future<void> seek(Duration position) async {
    final pb = _pb;
    if (pb == null) return;
    await pb.skip(position.inMilliseconds / 1000.0 - pb.position.value);
  }
}
