// book_reader.dart
//
// Четецът на книги от „Месецослов". Чете глава по глава направо от .epub-а
// (виж epub_source.dart) — книгите НЕ се превръщат в бази.
//
// Отделен екран от reader_screen.dart, защото навигацията е наистина
// различна: там едно четиво, тук книга със съдържание, предишна и следваща
// глава. Всичко останало обаче е ОБЩО и се внася:
//
//   drop_cap.dart          буквицата и разделянето за нея
//   reader_styles.dart     стиловете за flutter_html
//   reader_theme.dart      палитрата и нощният режим
//   reader_font_size.dart  размерът на шрифта
//
// Тоест смяна на цвят или на стил се отразява и тук, и в четеца на жития —
// а нощният режим и размерът на шрифта се пренасят между двата, защото са
// сесийни: човек си нагласява четенето веднъж.
//
// БУКВИЦАТА се явява в началото на ВСЯКА глава — тя е знакът на
// приложението, а всяка глава тук е отделно житие.

import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:printing/printing.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:flutter_html/flutter_html.dart';

import 'app_theme.dart';
import 'audio_background.dart';
import 'audio_outro.dart';
import 'audio_prehod.dart';
import 'audio_ui.dart';
import 'audiobook.dart';
import 'book_image.dart';
import 'book_last_read_store.dart';
import 'book_position_store.dart';
import 'book_search.dart';
import 'book_title_extension.dart';
import 'bookmarks.dart';
import 'bookmarks_all.dart';
import 'drop_cap.dart';
import 'drop_cap_scale.dart';
import 'settings_screen.dart';
import 'epub_source.dart';
import 'bible_link.dart';
import 'external_link.dart';
import 'lives_index.dart';
import 'saint_expandable_tile.dart' show lookupBySlug;
import 'nudge_shake.dart';
import 'reader_font_size.dart';
import 'reader_footer.dart';
import 'reader_match_ticks.dart';
import 'pdf_export.dart';
import 'phone_voice.dart';
import 'quote_capture.dart' show CapturedSpot;
import 'quote_link.dart';
import 'quote_menu.dart';
import 'quotes.dart';
import 'quotes_list.dart';
import 'reader_more_menu.dart';
import 'reader_resume_prompt.dart';
import 'reader_regions.dart';
import 'text_line_locator.dart';
import 'reader_search.dart';
import 'reader_styles.dart';
import 'reader_sup_extension.dart';
import 'reader_text_utils.dart';
import 'reader_theme.dart';
import 'spoken_follow.dart';
import 'round_icon_button.dart';
import 'background_permission.dart';
import 'reader_toolbar.dart';

/// Чистият текст на едно четиво, както го вижда търсенето в четеца —
/// за търсенето в ЦЕЛИЯ ТОМ ([searchBook]). ⚠ Минава през СЪЩАТА
/// нормализация, тъй че броят и поредността на съвпаденията в списъка
/// съвпадат с тези в отвореното четиво. Чиста функция — вика се в изолат.
String bookReadingPlain(String raw) =>
    _BookReaderState._plainOf(_BookReaderState._normalize(raw));

class BookReader extends StatefulWidget {
  final EpubBook book;

  /// Откъде да започне. Ако е null — от началото на книгата.
  final EpubTocEntry? start;

  /// Да ОСТАВИ ли системната лента скрита при излизане.
  ///
  /// Режимът важи за цялото приложение, не за екрана, тъй че четецът по
  /// подразбиране връща лентата — иначе календарът остава без нея. Но
  /// библиотеката („Месецослов") сама стои без лента: върне ли я четецът,
  /// тя я гаси веднага след него и се вижда премигване. Оттам и този флаг —
  /// по-добре да не се пали, отколкото да се гаси наново.
  final bool keepImmersiveOnExit;

  /// Отвори веднага на този цитат — от списъка с любими или от споделен
  /// линк. Виж [ReaderScreen.openAtQuote] за пълното обяснение.
  final ParsedQuoteLink? openAtQuote;

  /// Да подсети ли, че оттук нататък се върви през съдържанието.
  ///
  /// Вдига се САМО от екрана за избор на книга: там човек тъкмо е отворил
  /// тома и стои на заглавната му страница, без да знае как се стига до
  /// житията. По другите пътища (отметка, връщане към прекъснато четене) той
  /// вече е насред четиво и подсещането би било досадно.
  final bool hintContents;

  const BookReader({
    super.key,
    required this.book,
    this.start,
    this.hintContents = false,
    this.keepImmersiveOnExit = false,
    this.openAtQuote,
    this.playOnOpen = false,
  });

  /// Отвори главата и пусни звука ѝ веднага (екранът „Звук"; несвалено —
  /// първо обичайното питане за сваляне).
  final bool playOnOpen;

  @override
  State<BookReader> createState() => _BookReaderState();
}

/// Точката за звука — ПЪРВА в менюто, с надпис според състоянието:
/// „Провери за звук" (регистърът още не е свален), „Слушай беседата" (има
/// звук) или посивено „Звук: още няма". ⚠ Една точка, не три — за да не се
/// пръсне интерфейсът (решено с автора, 11.10.2026).
const String _kListenValue = 'listen';
const String _kDeleteAudioValue = 'delete_audio';

/// Избор в съдържанието: „отвори главата и пусни звука ѝ".
class _ListenAt {
  final int index;
  const _ListenAt(this.index);
}

class _BookReaderState extends State<BookReader>
    with TickerProviderStateMixin, WidgetsBindingObserver {
  /// Последно отваряното четиво в ТОЗИ том — за текста на опашката под
  /// заглавната страница и за маркирането в съдържанието. null = томът не
  /// е отварян (или е отваряна само заглавната му страница).
  LastRead? _lastRead;

  /// Изчезването на СТАРОТО четиво — първата фаза на прехода.
  ///
  /// ⚠ Не е черен слой отгоре, а избледняване на самото съдържание. Черна
  /// пелена работи само в тъмна тема; в светла тя е рязко премигване. А
  /// щом трябва да е с цвета на фона, отделен слой изобщо не е нужен:
  /// избледнее ли текстът, фонът прозира сам — и в двете теми.
  ///
  /// ⚠ Лентата с инструментите НЕ се засяга. Сменя се четивото, не
  /// екранът; лента, която мига заедно с текста, изглежда като
  /// презареждане на целия изглед.
  ///
  /// Двуфазно е, защото инак двете глави трябва да съществуват
  /// едновременно — две пълни жития в паметта и двойно оформление на
  /// всеки кадър.
  late final AnimationController _veil;

  /// Влизането на новото: плъзгане настрани плюс избледняване.
  late final AnimationController _enter;
  bool _enterFromRight = true;

  /// Главите — само тези, които са в СЪДЪРЖАНИЕТО, не целият spine.
  ///
  /// Spine-ът носи и стотиците файлове с бележки под линия (в септемврийския
  /// том 892 файла срещу 148 записа в съдържанието). Прелистването „нататък"
  /// трябва да върви по главите, не да пропада в бележките.
  late final List<EpubTocEntry> _chapters;

  int _index = 0;
  // ⚠ НЕ final — _reanchorScroll() го пресъздава, виж бележката там.
  ScrollController _scroll = ScrollController();

  // ── Търсене в главата ───────────────────────────────────────────────
  //
  // Търси се в ТЕКУЩАТА глава, не в целия том — точният аналог на четеца
  // на жития. Търсенето из цялата книга е друг род задача (резултатът е
  // списък с глави, а не движение в текста) и ще дойде отделно.
  bool _searchOpen = false;
  final TextEditingController _searchCtrl = TextEditingController();
  final FocusNode _searchFocus = FocusNode();

  /// Изгладеният низ за сравнение — без ударения и регистър (виж fold()).
  String _query = '';

  // ── Търсене в целия том (виж book_search.dart) ─────────────────────
  /// Запомненият резултат — Enter в същото поле връща списъка веднага.
  BookSearchResult? _bookSearchCache;

  /// Подготвеният текст на тома — веднъж за целия том (виж [BookTexts]).
  Future<BookTexts>? _bookTexts;

  /// Подготовката тръгва във фон още щом търсенето „в целия том" стане
  /// възможно — при отваряне на полето или при избор в панела, — тъй че
  /// докато човек пише, тя обикновено вече е готова.
  Future<BookTexts> _prepareBookTexts() =>
      _bookTexts ??= prepareBookTexts(_bookSearchJobs());

  void _prewarmBookSearch() {
    if (BookSearchSettings.where == BookSearchWhere.book) _prepareBookTexts();
  }

  /// Четивото, отворено последно от списъка — там той се връща.
  int _lastBookHitChapter = -1;

  /// Кое поред съвпадение да стане текущо след следващото преброяване —
  /// мястото, избрано в списъка. null = първото.
  int? _pendingHit;

  /// Тече търсене в тома — колелото в лентата става въртележка.
  bool _bookSearching = false;

  /// Делът от височината на текста, на който стои всяко съвпадение (0..1).
  /// По тях се рисуват чертичките по скролбара.
  /// Абсолютното отместване в скрола на всяко съвпадение (виж
  /// _recomputeHitYs). Заменя предишните съотношения спрямо дължината.
  List<double> _hitYs = const [];

  int _total = 0;
  int _currentHit = -1;

  // ── Докъде е стигнал читателят ──────────────────────────────────────
  //
  // Позицията се пази при СПИРАНЕ на плъзгането, не при всяко движение —
  // иначе всеки ред би бил запис на диска.
  /// По един ключ на регион — оттам идва реалната геометрия за точното
  /// позициониране (виж reader_regions.dart и text_line_locator.dart).
  List<GlobalKey> _regionKeys = [];

  /// Листовете на заглавната част (виж [_pageGroups]): регион → ключът на
  /// листа му. Ключът е по първия регион на листа, за да е устойчив.
  final Map<int, GlobalKey> _sheetKeys = {};
  final Map<int, int> _sheetOf = {};

  /// Кутията с ЦЯЛОТО съдържание на главата. Спрямо нея се смятат
  /// съотношенията за чертичките — не спрямо скрола, защото в неговото
  /// пространство влиза и лентата отгоре (при търсене тя е закована и не се
  /// превърта, тъй че чертичките излизаха изместени).
  final GlobalKey _contentKey = GlobalKey();

  /// Кутията с буквицата — питаме я на кой пиксел стои даден знак.
  final GlobalKey<DropCapParagraphState> _dropCapKey =
      GlobalKey<DropCapParagraphState>();
  /// За отварянето на настройките като endDrawer — виж _showMoreMenu().
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();

  /// Докато е true, лентата с инструменти НЕ се крие (SliverAppBar минава
  /// от floating+snap на pinned) — виж _bumpFont() и
  /// _onScrollDirectionForToolbarPin. Същият механизъм като в четеца на
  /// жития (reader_screen.dart) — виж бележката там защо е нужен.
  bool _toolbarPinned = false;
  /// Докато е true, `_onScrollDirectionForToolbarPin` НЕ отключва лентата
  /// — виж бележката там и в reader_screen.dart._toolbarPinBusy.
  bool _toolbarPinBusy = false;

  /// Уловен в didChangeDependencies: в dispose() context вече не е сигурен
  /// за нови lookup-и, а SnackBar-ът трябва да се прибере точно тогава.
  ScaffoldMessengerState? _scaffoldMessenger;

  Timer? _positionTimer;

  // Засичане на замръзване във фонов режим (27.10.2026): докато звукът е
  // пуснат и приложението е отзад, часовник през 1 s; изостане ли с над
  // 5 s, процесът е бил замразен от системата (пестене на батерия). При
  // връщане — питането в background_permission.dart.
  Timer? _bgTicker;
  // Височината на прозорчето със запазената позиция — копчето се вдига над него.
  final _promptHeight = ValueNotifier<double>(0);
  ReadAloud? _bgWaitOn; // на пауза във фонов режим — чака звука
  DateTime? _bgLastTick;
  bool _bgFroze = false;
  BookPosition? _saved;
  bool _promptShown = false;

  /// Има ли отметка в тази книга.
  ///
  /// Моделът е като в четеца на жития: отметката не е точка, а СПЪТНИК —
  /// сложиш ли я веднъж, тя те следва, докато четеш, и следващия път ти
  /// предлага да се върнеш там. Без отметка нищо не се пази.
  bool _isBookmarked = false;

  /// Последно ЗАПАЗЕНАТА позиция, пазена в паметта. Сравняваме с нея, за да
  /// пропускаме излишни записи: телефон, който лежи неподвижен, или дребно
  /// поклащане в рамките на същия екран, не бива да удрят диска.
  int? _savedChapter;
  double? _savedOffset;
  int _savedRegion = -1;
  int _savedChar = 0;

  /// Докато подканата за връщане стои на екрана, НЕ пишем нищо: иначе
  /// плъзгането зад нея би презаписало точно позицията, която тя предлага.
  bool _awaitingDecision = false;

  // ── Подсещането за съдържанието ─────────────────────────────────────
  //
  // Отвори ли се том от библиотеката, човек стои на заглавната страница —
  // красива, но задънена: нататък се върви само през съдържанието. Затова
  // иконката му се поклаща (виж nudge_shake.dart) по ДВА бъмпа наведнъж,
  // три серии през 5 секунди, и толкова. Подсещане, което не спира само,
  // престава да е подсещане и става натрапване.
  late final AnimationController _nudge =
      AnimationController(vsync: this, duration: kNudgeBump)
        ..addStatusListener(_onNudgeBumpEnd);
  Timer? _nudgeTimer;

  /// Колко бъмпа още се дължат в текущата серия.
  int _nudgeLeft = 0;

  /// Колко серии са изиграни. При 3 подсещането е приключило завинаги.
  int _nudgeRounds = 0;

  static const int _nudgeRoundCount = 3;
  static const int _nudgeBumpsPerRound = 2;
  static const Duration _nudgeGap = Duration(seconds: 5);

  /// Колко се чака ПРЕДИ първата серия. Страницата тъкмо се е появила и окото
  /// още обхожда заглавието и орнамента — движение точно в този миг остава
  /// незабелязано. Две секунди по-късно погледът вече е свободен.
  static const Duration _nudgeDelay = Duration(seconds: 2);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _audio?.revision.addListener(_onAudioRevision);
    _chapters = widget.book.toc
        .expand((e) => e.flattened())
        .where((e) => e.href.isNotEmpty)
        .toList();
    final start = widget.start;
    if (start != null) {
      final at = _chapters.indexWhere(
          (e) => e.href == start.href && e.anchor == start.anchor);
      if (at >= 0) _index = at;
    }
    // Пелената пада бързо (240) и се вдига по-бавно (420) — както при
    // отварянето на том: тръгването е жест на човека и трябва да отговори
    // веднага, а пристигането е нарочно по-спокойно.
    _veil = AnimationController(
      duration: const Duration(milliseconds: 240),
      reverseDuration: const Duration(milliseconds: 420),
      vsync: this,
    );
    // Плъзгането върви заедно с вдигането на пелената.
    _enter = AnimationController(
      duration: const Duration(milliseconds: 460),
      vsync: this,
      value: 1, // първата глава е вече „влязла" — не се анимира отварянето
    );
    // Темата и размерът се четат заедно — за човека това е един
    // четец и настройките му са общи (виж ReaderTheme.loadOnce).
    BookSearchSettings.loadOnce();
    AudioAutoNext.loadOnce();
    AudioOutroSetting.loadOnce();
    ReaderTheme.loadOnce().then((_) {
      if (mounted) setState(() {});
    });
    ReaderFontSize.loadOnce().then((_) {
      if (mounted) setState(() {});
    });
    ReaderDropCapScale.loadOnce().then((_) {
      if (mounted) setState(() {});
    });
    // Настройката се сменя от drawer, който стои НАД четеца (не го
    // затваря) — без слушател ефектът се виждаше едва при следващо
    // отваряне на четивото.
    ReaderDropCapScale.notifier.addListener(_onDropCapScaleChanged);
    if (widget.playOnOpen) {
      // Главата и регистърът трябва да са прочетени — `_startAudio` и без
      // това опитва пак, докато регионите се построят.
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        await AudioRegistry.load();
        await Future.delayed(const Duration(milliseconds: 500));
        if (mounted) await _onAudioTap(recording: true);
      });
    }
    // Кое четиво е било последно в този том — решава какво пише опашката
    // под заглавната страница и кой ред е маркиран в съдържанието.
    if (widget.openAtQuote != null) {
      // ⚠ Чака се кадър: регионите не са построени в мига на initState, а
      // позиционирането търси currentContext на ключовете им.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _goToQuote(widget.openAtQuote!);
      });
    }
    BookLastReadStore.load(widget.book.assetPath).then((v) {
      if (mounted) setState(() => _lastRead = v);
    });
    // Влизането направо в житие (от отметка или от кръстосана препратка)
    // също е отваряне и трябва да се запомни.
    if (_index > 0) _rememberLastRead();

    // ПЪЛЕН ЕКРАН ЗА ЦЯЛОТО ЧЕТЕНЕ — включва се веднъж тук и се изключва
    // веднъж при излизане. Между тях режимът НЕ се пипа.
    //
    // Това е същината. По-рано системната лента се скриваше и връщаше
    // според посоката на плъзгане, а всяка смяна на режима преоразмерява
    // прозореца веднъж — тоест текстът подскачаше по няколко пъти в
    // минута. Като състояние скритото беше спокойно; неспокойни бяха
    // ПРЕХОДИТЕ. Затова сега преходи има само два.
    //
    // immersiveSticky, а не immersive: при жест отгоре лентата наднича и
    // сама се скрива пак, без да ни връща в друг режим. Потребителят губи
    // само часовника, а печели цялата височина — особено в хоризонтално
    // положение, където тя отнема чувствителна част от екрана.
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
    _scroll.addListener(_rememberPosition);
    _scroll.addListener(_onScrollDirectionForToolbarPin);
    _loadSavedPosition();

    if (widget.hintContents) _startNudge();
  }

  /// Пуска трите серии — първата след кратко изчакване (виж [_nudgeDelay]),
  /// следващите през [_nudgeGap]. Двата таймера делят едно поле, тъй че
  /// спирането е едно и също, независимо докъде е стигнало подсещането.
  void _startNudge() {
    _nudgeTimer = Timer(_nudgeDelay, () {
      if (!mounted) return;
      _nudgeRound();
      _nudgeTimer = Timer.periodic(_nudgeGap, (t) {
        if (!mounted || _nudgeRounds >= _nudgeRoundCount) {
          t.cancel();
          return;
        }
        _nudgeRound();
      });
    });
  }

  void _nudgeRound() {
    _nudgeRounds++;
    _nudgeLeft = _nudgeBumpsPerRound;
    _nudge.forward(from: 0);
  }

  /// Вторият бъмп в серията се пуска чак когато първият е свършил — иначе
  /// двата се сливат в едно по-дълго поклащане вместо в две подсещания.
  void _onNudgeBumpEnd(AnimationStatus status) {
    if (status != AnimationStatus.completed) return;
    if (--_nudgeLeft > 0) _nudge.forward(from: 0);
  }

  /// Спира подсещането завинаги. Вика се при всяко докосване по лентата с
  /// инструменти: пипне ли човек там, той вече е разбрал къде да гледа —
  /// няма значение кое точно копче е натиснал.
  void _stopNudge() {
    // Без подсещане няма и какво да се спира — а достъпът до _nudge тук би
    // създал контролер за нищо (полето е late).
    if (!widget.hintContents) return;
    if (_nudgeTimer == null && _nudgeRounds >= _nudgeRoundCount) return;
    _nudgeTimer?.cancel();
    _nudgeTimer = null;
    _nudgeRounds = _nudgeRoundCount;
    _nudgeLeft = 0;
    _nudge.stop();
    _nudge.value = 0;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _scaffoldMessenger = ScaffoldMessenger.of(context);
  }

  /// Преначертава при смяна на размера на буквицата от настройките — виж
  /// слушателя, закачен в initState.
  void _onDropCapScaleChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _bgTicker?.cancel();
    _bgWaitOn?.playing.removeListener(_bgRearm);
    _audio?.revision.removeListener(_onAudioRevision);
    unawaited(_stopAudio(quiet: true));
    unawaited(_duduk.dispose());
    unawaited(_prehod.dispose());
    _follow.dispose();
    _searchDebounce?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    ReaderDropCapScale.notifier.removeListener(_onDropCapScaleChanged);
    ReaderFontSize.flush();
    ReaderTheme.flush();
    // Прибираме евентуален висящ SnackBar веднага — ScaffoldMessenger е ОБЩ
    // за приложението, не локален за екрана, тъй че иначе съобщението остава
    // да виси и върху екрана, към който се връщаме.
    _scaffoldMessenger?.removeCurrentSnackBar();
    _positionTimer?.cancel();
    _nudgeTimer?.cancel();
    _enter.dispose();
    _veil.dispose();
    if (widget.hintContents) _nudge.dispose();
    _tocSlide.dispose();
    // НЕ пишем позиция при излизане — нарочно, както в четеца на жития.
    // Ако човек отвори книгата, види подканата за връщане и веднага излезе,
    // записът тук би презаписал точно позицията, която подканата предлага.
    // Пази се единствено по пътя „3 секунди покой на скрола".
    _scroll.removeListener(_rememberPosition);
    _scroll.dispose();
    // ЗАДЪЛЖИТЕЛНО: режимът важи за цялото приложение, не за екрана. Без
    // това календарът остава без системна лента, след като човек затвори
    // книгата. Изключение — екраните, които сами стоят без лента (виж
    // keepImmersiveOnExit): там паленето би било само едно премигване,
    // защото те я гасят веднага след нас.
    if (!widget.keepImmersiveOnExit) {
      SystemChrome.setEnabledSystemUIMode(SystemUiMode.manual,
          overlays: SystemUiOverlay.values);
    }
    super.dispose();
  }

  EpubTocEntry get _current => _chapters[_index];

  /// Намира индекса на следващото/предишното РЕАЛНО четиво за бутоните
  /// „предишно"/„следващо" — направление +1/-1. `_chapters` е ПЪЛНОТО,
  /// плоско съдържание (виж `flattened()` в epub_source.dart) и носи и
  /// двете нива наведнъж: дните („Памет на N <месец>") И самите жития
  /// под тях. Без филтриране ±1 понякога каца на дневния възел вместо на
  /// четиво.
  ///
  /// ⚠ Денят и ПЪРВОТО му житие делят един и същ файл (сверено директно
  /// в .ncx на тома за август — и двата src="…652.xhtml") — тоест по
  /// href+anchor са НЕРАЗЛИЧИМИ едно от друго. Затова освен деня се
  /// прескача и всеки съседен запис, чийто href+anchor съвпада с
  /// ТЕКУЩИЯ — инак „следващо" от ден с повече от едно четиво връща
  /// същото съдържание, което вече се вижда (денят или неговото първо
  /// четиво, каквото и от двете да е текущият `_index`).
  int? _adjacentReading(int direction) {
    final cur = _chapters[_index];
    var i = _index + direction;
    while (i >= 0 && i < _chapters.length) {
      final e = _chapters[i];
      // ⚠ В сгъваемото съдържание (Теофан в „Читалня") групата е САМА
      // ЧЕТИВО — неделята, под която стоят делниците — и не се прескача.
      // Прескача се само чисто групиращ запис, сочещ страницата на първото
      // си дете. В томовете на „Месецослов" поведението е старото.
      final isDay = e.children.isNotEmpty &&
          (!widget.book.collapsibleToc ||
              (e.children.first.href == e.href &&
                  e.children.first.anchor == e.anchor));
      final sameAsCurrent = e.href == cur.href && e.anchor == cur.anchor;
      if (!isDay && !sameAsCurrent) return i;
      i += direction;
    }
    return null;
  }

  Future<void> _goTo(int i) async {
    if (i < 0 || i >= _chapters.length) return;
    // Посоката на влизане: напред — новото идва отдясно, назад — отляво.
    // Пелената сама по себе си не я носи (всяка смяна изглежда еднакво),
    // затова плъзгането върви заедно с нея.
    _enterFromRight = i > _index;
    // Друга глава — звукът на старата спира (и осветяването с него).
    if (i != _index) await _stopAudio();

    // ⚠ Във фонов режим (следващата беседа, докато човек е в навигацията)
    // кадри няма и анимацията не свършва никога — следващата беседа чакаше
    // връщането в приложението. Там пелената се прескача.
    final inBackground =
        WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed;

    // Фаза 1: пелената пада. Смяната става зад нея.
    if (inBackground) {
      _veil.value = 1;
    } else {
      await _veil.forward(from: 0);
    }
    if (!mounted) return;

    _positionTimer?.cancel();
    // Излезем ли от заглавната страница, подсещането е излишно — човекът
    // вече е намерил пътя навътре в тома.
    _stopNudge();
    setState(() {
      _index = i;
      // ⚠ Кешът на предишната глава се изхвърля ТУК, преди новата да се
      // поиска: инак `_currentBody()` би върнал стария текст, докато
      // `_current.href` вече сочи новия. (Виж [_invalidateChapterCache].)
      _invalidateChapterCache();
      // Отметката е на ниво ЖИТИЕ. Новата глава е ново четиво: бутонът
      // изгасва, а състоянието се чете наново за нея. Без това нулиране
      // бутонът светеше и в жития, които човек не е отбелязвал, а първото
      // спиране на скрола записваше позиция в тях.
      _isBookmarked = false;
      _savedChapter = null;
      _savedOffset = null;
      _saved = null;
      _promptShown = false;
      _awaitingDecision = false;
    });
    if (_scroll.hasClients) _scroll.jumpTo(0);
    _loadSavedPosition();
    _rememberLastRead();

    // Фаза 2: пелената се вдига, новото се плъзга навътре. Двете вървят
    // заедно — иначе се вижда първо гола смяна, после движение.
    if (inBackground) {
      _enter.value = 1;
      _veil.value = 0;
    } else {
      _enter.forward(from: 0);
      _veil.reverse();
    }

    // ⚠ Търсенето НЕ се затваря при смяна на четиво — нарочно: така човек
    // обхожда книгата по един и същ критерий, четиво по четиво. Но затова
    // трябва да се ПРЕСМЕТНЕ наново за новата глава. Дотогава оставаше с
    // числата на старата: броячът показваше стар брой, чертичките сочеха
    // никъде, а в новия текст нищо не светеше.
    //
    // `_runSearch` е точно това, което трябва — брои по регионите на
    // ТЕКУЩАТА глава и сам отлага геометрията за следващия кадър.
    if (_searchOpen && _searchCtrl.text.trim().isNotEmpty) {
      _runSearch(_searchCtrl.text);
    }
  }

  /// Запомня кое четиво е отворено — за опашката на заглавната страница и
  /// за маркирането в съдържанието.
  ///
  /// ⚠ НЕЗАВИСИМО от отметките: пише се при всяко отваряне на житие, дори
  /// човек да не е отбелязал нищо. Затова не минава през
  /// BookPositionStore, който записва само отбелязаните.
  /// Заглавната страница (индекс 0) се пропуска в самия store.
  void _rememberLastRead() {
    if (_index <= 0) return;
    final e = _chapters[_index];
    BookLastReadStore.save(
      widget.book.assetPath,
      LastRead(chapter: _index, href: e.href, title: e.title),
    );
    _lastRead = LastRead(chapter: _index, href: e.href, title: e.title);
  }

  /// Отваря житието с този номер. Връща false, ако го няма в указателя.
  ///
  /// Ако е в СЪЩИЯ том — просто смяна на глава. Ако е в друг (почти винаги
  /// така), се отваря нов четец върху него; „назад" връща тук, на същото
  /// място, защото текущият екран не се затваря.
  Future<bool> _openLife(String num) async {
    final index = await LivesIndex.load();
    final ref = index[num];
    if (ref == null) return false;

    if (widget.book.assetPath.endsWith(ref.book)) {
      final i = _chapters.indexWhere((e) => e.href == ref.href);
      if (i >= 0) {
        _goTo(i);
        return true;
      }
      return false;
    }

    final book = await EpubBook.open('assets/books/${ref.book}');
    final entry = book.toc
        .expand((e) => e.flattened())
        .where((e) => e.href == ref.href)
        .firstOrNull;
    if (entry == null || !mounted) return false;
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => BookReader(book: book, start: entry),
    ));
    return true;
  }

  Future<void> _onLinkTap(String? url) async {
    if (url == null) return;

    if (url.startsWith('http')) {
      // Библейската препратка се отваря ВЪТРЕ в приложението — целият текст
      // на Писанието и без това пътува с него (bible_link.dart).
      if (mounted && await openBibleLink(context, url)) return;
      // Останалите външни („Отечник" и подобни) водят навън — с питане и с
      // разкодиран адрес; виж external_link.dart защо и двете са нужни.
      if (mounted) await openExternal(context, url);
      return;
    }

    // Кръстосана препратка към друго житие („../zhitija-svjatykh/1143").
    // Числото е номерът на статията в azbyka.ru и по него указателят
    // намира главата — почти винаги в ДРУГ том (виж lives_index.dart).
    final num = LivesIndex.numberOf(url.split('#').first);
    if (num != null) {
      if (await _openLife(num)) return;
      // Няма съответствие у нас — тогава навън, към сайта, вместо да
      // мълчим. (Днес такива няма нито една, но томовете се менят.)
      if (mounted) {
        await openExternal(context,
            'https://azbyka.ru/otechnik/Dmitrij_Rostovskij/'
            'zhitija-svjatykh/$num');
      }
      return;
    }

    // Вътрешните сочат файл в самия .epub — най-често бележка под линия
    // („../Text/note1690.xhtml#note1690"). Пътят е ОТНОСИТЕЛЕН спрямо
    // текущата глава, затова се разрешава спрямо нейната папка.
    final path = url.split('#').first;
    if (path.isEmpty) return;
    final full = p.normalize(p.join(p.dirname(_current.href), path));

    // ⚠ Препратка към ДРУГО ЧЕТИВО В СЪЩИЯ ТОМ („index_split_852.xhtml#850"
    // — Андрей юродиви в сказанието за Покров, 27.10.2026; ~160 такива в
    // дванайсетте тома). Дотук минаваше за бележка и цялото житие излизаше
    // в панела отдолу. Глава от съдържанието се ОТВАРЯ (четивото, не
    // дневният възел — [chapterForHref]); „назад" връща тук.
    final target = chapterForHref(widget.book, full);
    if (target != null) {
      if (!mounted) return;
      await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => BookReader(book: widget.book, start: target),
      ));
      return;
    }

    final raw = widget.book.readFile(full);
    if (raw == null) {
      debugPrint('epub: няма $full');
      return;
    }
    if (!mounted) return;

    // Бележката се показва в изскачащ панел, а не на цял екран: те са
    // стотици в том и четенето не бива да се прекъсва с нова страница за
    // всяка. Заглавието на файла е самият номер — излишно е, текстът
    // говори сам.
    final body = _normalize(raw)
        .replaceAll(RegExp(r'<h3\b[^>]*>.*?</h3>', dotAll: true), '')
        .trim();
    final palette = ReaderTheme.palette;
    await showModalBottomSheet<void>(
      context: context,
      backgroundColor: palette.bg,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => _NoteSheet(
          html: body,
          palette: palette,
          extensions: _htmlExtensions,
          // ⚠ Връзките в бележката минават по СЪЩИЯ път като в текста
          // (Писание вътре, външните — с питане). Дотук не се подаваше нищо
          // и връзката беше синя, но мъртва (докладвано от потребителя).
          onLinkTap: _onLinkTap),
    );
  }

  // ── Докъде е стигнал читателят ──────────────────────────────────────

  /// Отлага записа: пише се едва след като плъзгането спре. Без това всеки
  /// ред би бил обръщение към диска.
  void _rememberPosition() {
    if (!_isBookmarked || _awaitingDecision) return;
    _positionTimer?.cancel();
    // Три секунди покой — както в четеца на жития. Пише се при СПИРАНЕ на
    // плъзгането, не по време на него.
    _positionTimer = Timer(const Duration(seconds: 3), _saveIfStillIdle);
  }

  /// Освобождава закованата лента при ПЪРВОТО истинско влачене надолу —
  /// СЪЩИЯТ механизъм като в четеца на жития (reader_screen.dart), виж
  /// бележката там за userScrollDirection срещу programmatic jumpTo.
  void _onScrollDirectionForToolbarPin() {
    if (_toolbarPinBusy) return; // виж бележката при _toolbarPinBusy
    if (!_toolbarPinned || !_scroll.hasClients) return;
    if (_scroll.position.userScrollDirection == ScrollDirection.reverse) {
      setState(() => _toolbarPinned = false);
    }
  }

  void _saveIfStillIdle() {
    if (!mounted || !_isBookmarked || _awaitingDecision) return;
    if (!_scroll.hasClients) return;
    // Ако нищо не се е променило спрямо последно запазеното, пропускаме
    // записа. Сравнява се РЕДЪТ (абзац + знак), не пикселът: дребно
    // поклащане в рамките на същия ред не е нова позиция.
    final at = _topmostLine();
    if (_index == _savedChapter &&
        at != null &&
        at.$1 == _savedRegion &&
        at.$2 == _savedChar) {
      return;
    }
    _writePosition();
  }

  void _writePosition() {
    if (!_scroll.hasClients) return;
    _savedChapter = _index;
    _savedOffset = _scroll.offset;
    // Пази се ЗНАК, не пиксел: пикселът зависи от размера на шрифта и
    // записан днес, утре сочи другаде. Виж BookPosition.
    final at = _topmostLine();
    _savedRegion = at?.$1 ?? -1;
    _savedChar = at?.$2 ?? 0;
    final parent = _dayTitleOf(_current);
    final titles = parent.isNotEmpty
        ? (_current.title, parent)
        : epubEntryTitles(widget.book, _current.href, _current.title);
    BookPositionStore.save(
      widget.book.assetPath,
      _current.href,
      BookPosition(
        chapter: _index,
        offset: _scroll.offset,
        region: _savedRegion,
        charInRegion: _savedChar,
        chapterTitle: titles.$1,
        parentTitle: titles.$2,
        savedAtMs: DateTime.now().millisecondsSinceEpoch,
      ),
    );
  }

  /// Чете запазената позиция за ТЕКУЩАТА глава и, ако има такава, предлага
  /// връщане към нея.
  Future<void> _loadSavedPosition() async {
    // Записът се търси за ГЛАВАТА, която е отворена в момента — отметките
    // са на ниво житие (виж BookPositionStore).
    final href = _current.href;
    final pos = await BookPositionStore.load(widget.book.assetPath, href);
    // Стария общокнижен запис го чистим пътьом, веднъж.
    BookPositionStore.clearLegacy(widget.book.assetPath);
    if (!mounted || pos == null) return;
    // Главата се е сменила, докато четяхме от диска.
    if (_current.href != href) return;
    setState(() {
      _saved = pos;
      _isBookmarked = true;
      _savedChapter = pos.chapter;
      _savedOffset = pos.offset;
      _savedRegion = pos.region;
      _savedChar = pos.charInRegion;
      // Докато подканата стои, плъзгането зад нея не бива да презаписва
      // позицията, която тя предлага.
      _awaitingDecision = true;
    });
  }

  Future<void> _toggleBookmark() async {
    if (_isBookmarked) {
      await BookPositionStore.clear(widget.book.assetPath, _current.href);
      _positionTimer?.cancel();
      if (!mounted) return;
      setState(() {
        _isBookmarked = false;
        _savedChapter = null;
        _savedOffset = null;
        _savedRegion = -1;
        _savedChar = 0;
        _saved = null;
        _promptShown = true;
        _awaitingDecision = false;
      });
    } else {
      if (!mounted) return;
      setState(() {
        _isBookmarked = true;
        _promptShown = true;
        _awaitingDecision = false;
      });
      _writePosition();
      _showBookmarkEnabledSnackbar();
    }
  }

  void _showBookmarkEnabledSnackbar() {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          'Последната ви позиция в книгата ще се запазва регулярно, '
          'докато бутонът за отметка остава включен.',
          style: TextStyle(fontSize: 18),
        ),
        duration: Duration(seconds: 10),
      ),
    );
  }

  void _jumpToSaved() {
    final pos = _saved;
    if (pos == null) return;
    setState(() {
      // Главата НЕ се сменя: записът е намерен по нейния ключ, тъй че
      // подканата връща само на мястото в текущото четиво. (Полето
      // `chapter` в записа остава като справка, но не води.)
      _promptShown = true;
      _saved = null;
      _awaitingDecision = false;
    });
    // Скролът получава позицията чак след като главата се построи.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_scroll.hasClients) return;
      final position = _scroll.position;
      // Новите записи носят абзац и знак — редът се смята сега, при
      // текущия размер на шрифта, и застава най-горе. Старите носят само
      // пиксел и се ползват както преди.
      if (pos.region >= 0 && pos.region < _regionKeys.length) {
        final ctx = _regionKeys[pos.region].currentContext;
        final box = ctx?.findRenderObject() as RenderBox?;
        final line = box == null
            ? null
            : _lineForChar(
                _currentRegions(), pos.region, pos.charInRegion, box.size.width);
        if (box != null && line != null) {
          final target = RenderAbstractViewport.of(box)
              .getOffsetToReveal(
                box,
                0.0,
                rect: Rect.fromLTWH(0, line.$1, box.size.width, line.$2),
              )
              .offset;
          _scroll.jumpTo(
              target.clamp(position.minScrollExtent, position.maxScrollExtent));
          return;
        }
      }
      _scroll.jumpTo(pos.offset.clamp(0.0, position.maxScrollExtent));
    });
  }

  /// Скролира до (регион, знак) — същата геометрия като в _jumpToSaved, но
  /// БЕЗ страничните ѝ ефекти (тя е за подканата за връщане и пипа
  /// _promptShown/_saved/_awaitingDecision). Ползва се при завъртане на
  /// екрана (виж _restoreAfterRotation) и при превключване на търсенето
  /// (виж _toggleSearch).
  ///
  /// [extraOffset] — ръчна корекция в пиксели след изчисленото
  /// подравняване; виж бележката в _toggleSearch защо е нужна.
  /// [alignment] — къде на екрана да застане редът: 0.0 е най-горе (при
  /// връщане към отметка), а по-голяма стойност го сваля надолу (за цитат —
  /// така се вижда и малко от предхождащото).
  void _jumpToLine(int region, int charInRegion,
      {double extraOffset = 0, double alignment = 0.0}) {
    if (!mounted || !_scroll.hasClients) return;
    if (region < 0 || region >= _regionKeys.length) return;
    final position = _scroll.position;
    final ctx = _regionKeys[region].currentContext;
    final box = ctx?.findRenderObject() as RenderBox?;
    final line = box == null
        ? null
        : _lineForChar(
            _currentRegions(), region, charInRegion, box.size.width);
    if (box == null || line == null) return;
    final target = RenderAbstractViewport.of(box)
            .getOffsetToReveal(
              box,
              alignment,
              rect: Rect.fromLTWH(0, line.$1, box.size.width, line.$2),
            )
            .offset +
        extraOffset;
    _scroll
        .jumpTo(target.clamp(position.minScrollExtent, position.maxScrollExtent));
  }

  // ---------------------------------------------------------------
  // Завъртане на екрана — пази позицията (докладвано 21.08.2026)
  // ---------------------------------------------------------------

  /// Последно познатата ориентация — за да различим ИСТИНСКО завъртане от
  /// друга промяна на метриките (напр. клавиатурата, която сменя само
  /// височината). null значи "още нищо видяно": първото повикване само го
  /// запомня, не скролва никъде. Същият похват като в четеца на жития
  /// (reader_screen._wasLandscape).
  bool? _wasLandscape;

  @override
  void didChangeMetrics() {
    super.didChangeMetrics();
    final views = WidgetsBinding.instance.platformDispatcher.views;
    if (views.isEmpty) return;
    final size = views.first.physicalSize;
    if (size.isEmpty) return;
    final landscape = size.width > size.height;
    final was = _wasLandscape;
    _wasLandscape = landscape;
    if (was == null || was == landscape) return; // не е завъртане
    _restoreAfterRotation();
  }

  /// При търсене — само преизчислява чертичките/позициите на новата
  /// ширина и скролва пак до ТЕКУЩИЯ (_currentHit не се пипа, "3/8" не се
  /// губи). Извън търсене — улавя най-горния ред ПРЕДИ прекомпоновката
  /// (геометрията в момента на didChangeMetrics е още СТАРАТА) и го връща
  /// най-отгоре пак. За разлика от четеца на жития, тук главата е ЕДИН
  /// непрекъснат блок (без виртуализация), тъй че не трябва двуфазното
  /// "скочи приблизително, после прецизирай" — регионите вече са построени.
  void _restoreAfterRotation() {
    if (!mounted) return;
    if (_searchOpen) {
      if (_currentHit < 0) return;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        Future.delayed(const Duration(milliseconds: 80), () {
          if (!mounted) return;
          _recomputeHitYs();
          _scrollToHit(_currentHit);
        });
      });
      return;
    }
    // Докато се чете на глас — след завъртането се застава при ТЕКУЩОТО
    // изречение, а не при най-горния ред (12.10.2026). Целта се смята
    // наново от живата геометрия на всяка стъпка: Android завърта на
    // стъпки (виж молитвослова), а листовете на заглавната и картинките
    // сменят височината си с ширината.
    if (_playback != null) {
      for (final ms in const [80, 400, 900]) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          Future.delayed(Duration(milliseconds: ms), () {
            if (!mounted || !_scroll.hasClients || _playback == null) return;
            final k = _playback!.sentence.value;
            final loc = (k >= 0 && k < _sentLoc.length) ? _sentLoc[k] : null;
            if (loc == null) return;
            final t = _glideTarget(loc.$1, loc.$2, force: true);
            if (t != null) _scroll.jumpTo(t);
          });
        });
      }
      return;
    }
    final at = _topmostLine();
    if (at == null) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Future.delayed(const Duration(milliseconds: 80), () {
        if (mounted) _jumpToLine(at.$1, at.$2);
      });
    });
  }

  // ── Търсене ─────────────────────────────────────────────────────────

  /// Пресъздава скрол-контролера със стартова позиция = текущата, за да
  /// прехвърли безшумно офсета към новото Scrollable.
  ///
  /// ⚠ Търсенето отворено/затворено сменя ФОРМАТА на дървото (заглавната
  /// лента влиза/излиза от скрола — виж _toggleSearch и build() по-долу),
  /// а смяна на формата кара Flutter да построи НОВ Scrollable отдолу.
  /// Без пресъздаване новият тръгва от подразбиращото се 0.0 и екранът
  /// скача в началото — точно бъгът, докладван на 21.08.2026. Същият
  /// похват вече го има четецът на жития (reader_screen._reanchorScrollController).
  void _reanchorScroll() {
    final offset = _scroll.hasClients ? _scroll.position.pixels : 0.0;
    _scroll.removeListener(_rememberPosition);
    _scroll.removeListener(_onScrollDirectionForToolbarPin);
    _scroll.dispose();
    _scroll = ScrollController(initialScrollOffset: offset)
      ..addListener(_rememberPosition)
      ..addListener(_onScrollDirectionForToolbarPin);
  }

  void _toggleSearch() {
    // ⚠ На ЗАГЛАВНАТА страница лупата прави друго: отваря съдържанието с
    // готов за писане курсор. Търсене в текста там е безсмислено — тя е
    // орнамент, заглавие и месец, няма какво да се намери. А най-близкото
    // полезно е да се търси житие по заглавие.
    //
    // Двете копчета остават различни: съдържанието само отваря списъка,
    // лупата отваря същия списък и вика клавиатурата.
    if (_index == 0) {
      _showToc(focusSearch: true);
      return;
    }
    // ⚠ Улавяме най-горния видим ред ПРЕДИ превключването — самото
    // запазване на pixels (_reanchorScroll) не стига. Лентата за търсене
    // ту стои извън скрола (фиксирана лента отгоре), ту вътре като
    // sliverHeader.bottom — двете подредби броят различно колко от тази
    // височина влиза в скрол-координатите, тъй че еднакъв pixels сочи
    // различно съдържание преди/след (докладвано 21.08.2026, същото и в
    // четеца на жития). Знакът тук е точен и не зависи от тази сметка за
    // височините.
    //
    // ⚠ Самото подравняване към alignment 0.0 е пиксел-точно спрямо
    // ГОРНИЯ РЪБ НА СКРОЛИРУЕМАТА ЗОНА — но тя РАСТЕ точно с
    // _kSearchChromeHeight при затваряне (лентата изчезва), тъй че
    // редът каца пиксел-точно на новия връх, а окото го вижда изместен
    // нагоре точно с толкова (докладвано 22.08.2026: ~3.5 реда).
    // extraOffset компенсира — спира скрола толкова по-рано (при
    // затваряне) или го праща толкова по-нататък (при отваряне, огледално).
    final wasOpen = _searchOpen;
    final at = _topmostLine();
    setState(() {
      _searchOpen = !_searchOpen;
      if (!_searchOpen) {
        _searchCtrl.clear();
        _query = '';
        _hitYs = const [];
        _total = 0;
        _currentHit = -1;
      }
      _reanchorScroll();
    });
    if (_searchOpen) {
      _searchFocus.requestFocus();
      _prewarmBookSearch();
    }
    if (at != null) {
      final extraOffset = wasOpen ? -_kSearchChromeHeight : _kSearchChromeHeight;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _jumpToLine(at.$1, at.$2, extraOffset: extraOffset);
      });
    }
  }

  /// Книга от „Читалня" (за надписите: „в цялата книга" / „в целия том").
  bool get _isChitalnya => widget.book.assetPath.contains('/chitalnya/');

  /// Enter в полето: при „в целия том" — списък с намерените места.
  void _onSearchSubmit(String raw) {
    if (BookSearchSettings.where == BookSearchWhere.book) _runBookSearch(raw);
  }

  Future<void> _openSearchPanel() =>
      showBookSearchPanel(context, wholeBook: _isChitalnya).then((_) {
        if (!mounted) return;
        setState(() {});
        _prewarmBookSearch();
      });

  /// Главите за търсене в тома: (индекс, заглавие, група, суров html).
  ///
  /// ⚠ ПО ЕДИН ЗАПИС НА ФАЙЛ. Денят и първото му четиво сочат СЪЩИЯ файл
  /// (виж [chapterForHref]) — без това всяко първо четиво излизаше два пъти.
  /// Предпочита се листът (самото четиво), не дневният възел.
  List<(int, String, String, String)> _bookSearchJobs() {
    final parent = <EpubTocEntry, String>{};
    void walk(List<EpubTocEntry> list, String group) {
      for (final e in list) {
        if (group.isNotEmpty) parent[e] = group;
        walk(e.children, e.title);
      }
    }

    walk(widget.book.toc, '');
    final byHref = <String, int>{};
    for (int i = 0; i < _chapters.length; i++) {
      final e = _chapters[i];
      if (e.href.isEmpty) continue;
      final prev = byHref[e.href];
      if (prev == null ||
          (_chapters[prev].children.isNotEmpty && e.children.isEmpty)) {
        byHref[e.href] = i;
      }
    }
    final idx = byHref.values.toList()..sort();
    return [
      for (final i in idx)
        (
          i,
          _chapters[i].title,
          parent[_chapters[i]] ?? '',
          widget.book.readFile(_chapters[i].href) ?? ''
        )
    ];
  }

  Future<void> _runBookSearch(String raw) async {
    final q = fold(raw.trim()).text;
    if (!hasSearchText(q) || _bookSearching) return;
    _searchFocus.unfocus();
    var res = _bookSearchCache?.query == q ? _bookSearchCache : null;
    if (res == null) {
      setState(() => _bookSearching = true);
      try {
        res = searchBook(q, await _prepareBookTexts());
      } finally {
        if (mounted) setState(() => _bookSearching = false);
      }
      _bookSearchCache = res;
    }
    if (!mounted) return;
    final picked = await Navigator.of(context).push<(int, int)>(
      MaterialPageRoute(
        builder: (_) => BookSearchResultsScreen(
          result: res!,
          shownQuery: raw.trim(),
          lastChapter: _lastBookHitChapter,
        ),
      ),
    );
    if (picked == null || !mounted) return;
    _openFoundPlace(raw.trim(), picked.$1, picked.$2);
  }

  /// Отваря четиво [chapter] с включено търсене на [raw] и прави текущо
  /// [ordinal]-тото съвпадение — мястото, избрано в списъка.
  void _openFoundPlace(String raw, int chapter, int ordinal) {
    _lastBookHitChapter = chapter;
    _pendingHit = ordinal;
    if (!_searchOpen) {
      setState(() {
        _searchOpen = true;
        _reanchorScroll();
      });
    }
    if (_searchCtrl.text != raw) _searchCtrl.text = raw;
    if (chapter == _index) {
      _runSearch(raw);
    } else {
      _goTo(chapter); // той сам преброява наново в новото четиво
    }
  }

  /// Неподвижната лента над скрола при търсене — изчезва при затваряне
  /// (и се появява при отваряне). От 03.10.2026 тя е ЕДНА, на мястото на
  /// обикновената (като в Библията); дотогава бяха две — инструментите
  /// плюс 58 точки поле за търсене. Смятана от кръстената константа, не
  /// голо число, за да не се разминат корекцията и реалната височина.
  static const double _kSearchChromeHeight = kReaderToolbarHeight;

  /// Преброява съвпаденията и смята дела им от височината на текста.
  ///
  /// Мярката е по ПОЗИЦИЯТА В ЧИСТИЯ ТЕКСТ, а не по действително измерена
  /// височина. Главата е един непрекъснат блок с еднакъв шрифт, тъй че
  /// знак от текста ≈ еднакъв дял от височината — за чертичките по
  /// скролбара това е достатъчно точно и не иска мерене на всеки абзац.
  /// (В четеца на жития е другояче: там четивото е разделено на региони с
  /// различни шрифтове и височините се оценяват поотделно.)
  /// ⚠⚠ ДЕБОУНС: смята се 220 ms СЛЕД последната буква, не при всяка.
  ///
  /// Главата тук е ЕДИН непрекъснат блок (без виртуализация — виж
  /// `_scrollBody`), тъй че всеки `setState` пуска flutter_html да
  /// преизгради ЦЯЛОТО четиво с ново маркиране. При писане на „слънце"
  /// това ставаше шест пъти, всеки път за целия текст.
  ///
  /// ⚠ Празната заявка минава ВЕДНАГА, без изчакване: изчистването на
  /// полето трябва да махне маркирането в същия миг, инак ✕ изглежда
  /// заяло.
  Timer? _searchDebounce;
  static const _searchDebounceDelay = Duration(milliseconds: 220);

  void _runSearch(String raw) {
    _searchDebounce?.cancel();
    if (raw.trim().isEmpty) {
      _runSearchNow(raw);
      return;
    }
    _searchDebounce = Timer(_searchDebounceDelay, () {
      if (mounted) _runSearchNow(raw);
    });
  }

  void _runSearchNow(String raw) {
    final q = fold(raw.trim()).text;
    // Броим ПО РЕГИОНИ, със същата сметка, с която се и маркира (виж
    // _chapterBody). Дотук се броеше по слепения текст на цялата глава — а
    // там съвпадение можеше да „прескочи" границата между два абзаца и да
    // се появи номер, който маркирането не рисува никъде.
    final regions = _currentRegions();
    // ⚠ Буквицата влиза в броенето на СВОЯ регион. Без нея търсене на дума,
    // започваща с първата буква на четивото, връщаше нула — инициалът се
    // отрязва от текста при подготовката и се рисува отделно.
    // (Докладвано от потребителя, 02.09.2026.)
    final capForCount = _currentDropCap();
    var total = 0;
    for (final r in regions) {
      final cap = r.kind == RegionKind.dropCap ? capForCount : '';
      total += _countIn(cap + r.content, q) + _countInList(r.rest, q);
    }
    final want = _pendingHit;
    _pendingHit = null;
    setState(() {
      _query = q;
      _total = total;
      _currentHit = total == 0 ? -1 : (want ?? 0).clamp(0, total - 1);
      _hitYs = const [];
    });
    // Позициите искат построена геометрия — смятат се след кадъра.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _recomputeHitYs();
      if (_total > 0) _scrollToHit(_currentHit);
    });
  }

  /// Регионите на текущата глава — същото деление, което рисува build().
  /// Диапазонът, който да се покрие със СИН фон — цитатът, заради който
  /// четивото е отворено. -1 = няма.
  int _quoteRegion = -1;

  /// Последният регион, който цитатът засяга. Равен на [_quoteRegion] при
  /// цитат в един абзац — виж `_markQuoteHtml` за какво служи.
  int _quoteRegionEnd = -1;
  int _quoteStart = 0;
  int _quoteLength = 0;
  String _quoteText = '';

  // ---------------------------------------------------------------
  // Четене на глас (11.10.2026) — виж audiobook.dart.
  //
  // ⚠ Изречението, което звучи, се осветява със СЪЩИЯ механизъм като
  // цитата (`_quoteRegion`/`_quoteText`): той вече умее да намери откъс в
  // регионите и да го покрие с фон, включително през няколко абзаца.
  // ---------------------------------------------------------------
  late final AudioBook? _audio = AudioBook.forAsset(widget.book.assetPath);
  ReadAloud? _playback;

  // Музиката в края на беседата — виж audio_outro.dart; в томовете с
  // житията — звънът с пеенето (audio_prehod.dart, 30.10.2026).
  final AudioOutro _duduk = AudioOutro();
  final AudioPrehod _prehod = AudioPrehod();
  late final bool _prehodOn = widget.book.assetPath.contains('Жития на светиите');
  EndMusic get _outro => _prehodOn ? _prehod : _duduk;
  String get _prehodKey => '${widget.book.assetPath}|${_current.href}';
  double _outroAt = 0; // откъде в беседата влиза
  bool _outroBegun = false; // влязла ли е за тази беседа
  bool _outroPending = false; // засилване/задържане — чака да пусне следващата
  int _prehodRetries = 0; // повторни пускания на прехода под текста (за беседата)
  bool _outroCarry = false; // минаваме към следващата — музиката НЕ спира
  bool _lastPlaying = false;

  /// За всяко изречение — (блок, знак, последен блок, край) в [_quoteBlocks].
  List<(int, int, int, int)?> _sentLoc = const [];

  /// Кога човекът сам е плъзнал текста — тогава плейърът не го дърпа
  /// обратно няколко секунди.
  final SpokenFollow _follow = SpokenFollow();

  // И заглавната страница може да има звук („Разговори…“ — посвещението и
  // надписите, 11.10.2026); дали има, казва регистърът.
  String? get _audioPart => AudioBook.partOf(_current.href);
  bool get _hasAudio => _audio?.has(_audioPart) ?? false;

  void _onAudioRevision() {
    if (mounted) setState(() {});
  }

  /// Ключът на главата, докато я чете гласът на телефона — различен от
  /// този на записа, за да не се бъркат двата.
  String get _phonePart => 'phone:${_current.href}';

  /// Тап по слушалките (копче, меню, съдържание, ▶ при маркиране).
  /// Свален запис — пуска него; иначе ВЕДНАГА гласа на телефона (28.10.2026),
  /// а записът се сваля от печата „екстра". [recording] — поискан е изрично
  /// записът (екранът „Звук", етикетът в съдържанието): несвален — пита и
  /// сваля, както досега. Звучи ли вече — пауза/пускане.
  Future<void> _onAudioTap({CapturedSpot? from, bool recording = false}) async {
    final a = _audio, part = _audioPart;
    final has = a != null && part != null && a.has(part);
    if (recording && has && !a.isDownloaded(part)) {
      final ok = await downloadAudioWithPrompt(context, a, part, title: _current.title);
      if (!ok || !mounted) return;
    }
    final rec = has && a.isDownloaded(part);
    final pb = _playback;
    if (pb != null && pb.chapter.part == (rec ? part : _phonePart) && from == null) {
      await pb.toggle();
      return;
    }
    // Гласът на телефона четеше, а записът междувременно се свали —
    // записът продължава от същото изречение.
    if (rec && from == null && pb != null && pb.isPhoneVoice && pb.chapter.part == _phonePart) {
      from = _spotOfSentence(pb.sentence.value);
    }
    if (rec) {
      await _startAudio(from: from);
    } else {
      await _startPhoneVoice(from: from);
    }
  }

  CapturedSpot? _spotOfSentence(int k) {
    final loc = k >= 0 && k < _sentLoc.length ? _sentLoc[k] : null;
    return loc == null ? null : CapturedSpot(loc.$1, loc.$2, 0);
  }

  /// Печатът „екстра" (копчето или плейърът): сваля записа без питане —
  /// докосването е изричното желание. Чете ли гласът на телефона същото
  /// четиво — минава към записа от същото изречение.
  Future<void> _downloadRecording() async {
    final a = _audio, part = _audioPart;
    if (a == null || part == null || !a.has(part) || a.isDownloading(part)) return;
    final messenger = ScaffoldMessenger.of(context);
    final href = _current.href;
    final err = await a.download(part);
    if (!mounted) return;
    if (err != null) {
      messenger.showSnackBar(SnackBar(content: Text(err)));
      return;
    }
    final pb = _playback;
    if (pb != null && pb.isPhoneVoice && _current.href == href &&
        pb.chapter.part == _phonePart && pb.playing.value) {
      await _onAudioTap(from: _spotOfSentence(pb.sentence.value));
    }
  }

  /// Откъде почват тропарите и кондаците след житието (-1 — няма).
  int _prayerBlock() {
    final regions = _currentRegions();
    for (var i = 1; i < regions.length; i++) {
      if (regions[i].content.contains('class="prayerhead"')) return i;
    }
    return -1;
  }

  /// Блоковете за гласа на телефона — същият текст като [_quoteBlocks]
  /// (по него се маркира), плюс връзките и бележките от HTML-а.
  List<ReadingBlock> _speechBlocks(List<String> quote) {
    final cap = _currentDropCap();
    final regions = _currentRegions();
    return [
      for (var i = 0; i < quote.length; i++)
        () {
          if (i < regions.length) {
            final r = regions[i];
            var x = readingBlockOf(r.content)
                .prefixed(r.kind == RegionKind.dropCap ? cap : '');
            for (final y in r.rest) {
              x = x.join(readingBlockOf(y), '\n');
            }
            // Източникът накрая (`.source`) не се чете (автора, 29.10.2026).
            if (x.text == quote[i] && r.content.contains('class="source"')) {
              return ReadingBlock(x.text, const [], [(0, x.text.length)]);
            }
            if (x.text == quote[i]) return x;
            audioLogAdd('гласът на устройството: блок $i се разминава с текста — без връзките');
          }
          return ReadingBlock(quote[i]);
        }(),
    ];
  }

  Future<void> _startPhoneVoice({CapturedSpot? from, int tries = 0}) async {
    final quote = _quoteBlocks();
    if (quote.isEmpty) {
      // Главата още не е разчетена — опитай на следващия кадър.
      if (tries < 8) {
        WidgetsBinding.instance.addPostFrameCallback(
            (_) { if (mounted) _startPhoneVoice(from: from, tries: tries + 1); });
      }
      return;
    }
    final messenger = ScaffoldMessenger.of(context);
    final state = await PhoneVoice.ready();
    if (!mounted) return;
    if (state != PhoneVoiceState.ready) {
      await askPhoneVoiceInstall(context);
      return;
    }
    final pb = PhoneVoicePlayback(widget.book.assetPath, _phonePart, _speechBlocks(quote),
        prayerBlock: _prayerBlock());
    if (pb.sents.isEmpty) {
      await pb.dispose();
      return;
    }
    final loc = <(int, int, int, int)?>[for (final (b, st, en) in pb.sents) (b, st, b, en)];
    final k = from == null ? 0 : _sentenceAt(loc, from.block, from.charStart);
    await _stopAudio();
    if (!mounted) {
      await pb.dispose();
      return;
    }
    pb.onError = (msg) =>
        messenger.showSnackBar(SnackBar(content: Text('Гласът на устройството спря ($msg).')));
    // Дудукът влиза както при записа — под последното изречение (по
    // приблизителните времена на гласа; автора, 28.11.2026). Само в книгите
    // със записи („Разговори…"); в останалите — без музика, както досега.
    _wireAudio(pb, outroAt: _phoneDuduk ? outroStartOf(pb.chapter) : double.infinity);
    setState(() {
      _sentLoc = loc;
      _playback = pb;
    });
    _follow.resume();
    unawaited(AudioBackground.attach(pb,
        title: _current.title, book: widget.book.title, epub: widget.book.assetPath));
    await pb.start(fromSentence: k);
  }

  /// Слушателите на плейъра — общи за записа и гласа на телефона.
  void _wireAudio(ReadAloud pb, {required double outroAt}) {
    pb.sentence.addListener(_onSentence);
    pb.onFinished = _onAudioFinished;
    pb.position.addListener(_onAudioPosition);
    pb.onUserAction = _onAudioUserAction;
    pb.playing.addListener(_onAudioPlaying);
    _outroAt = outroAt;
    _outroBegun = false;
    _prehodRetries = 0;
    _lastPlaying = false;
  }

  Future<void> _startAudio({CapturedSpot? from, int tries = 0}) async {
    final a = _audio!, part = _audioPart!;
    if (_quoteBlocks().isEmpty) {
      // Главата още не е разчетена — опитай на следващия кадър.
      if (tries < 8) {
        WidgetsBinding.instance.addPostFrameCallback(
            (_) { if (mounted) _startAudio(from: from, tries: tries + 1); });
      }
      return;
    }
    final ch = await a.chapter(part);
    if (ch == null || !mounted) return;
    final loc = _locateSentences(ch);
    final k = from == null ? 0 : _sentenceAt(loc, from.block, from.charStart);
    final old = _playback;
    if (old != null && old.chapter.part == part) {
      await old.seekToSentence(k); // действие на човека — маха и музиката
      if (!old.playing.value) await old.toggle();
      return;
    }
    await _stopAudio();
    final pb = AudioPlayback(a, ch);
    _wireAudio(pb, outroAt: outroStartOf(ch, titlePage: part == 'title'));
    // Заглавната: надписът под иконата се прескача, а в паузата преди
    // посвещението изплува дудукът (автор, 13.10.2026).
    pb.onCaptionSkip = (to) async {
      if (part != 'title' || _outroBegun || !AudioOutroSetting.value) return Duration.zero;
      if (ch.sentences[to].kind != 'dedication') return Duration.zero;
      _outroBegun = true;
      unawaited(_outro.beginBed(outroClipFor(widget.book.assetPath, part, _index),
          seconds: OutroTiming.titleLeadIn));
      return Duration(milliseconds: (OutroTiming.titleLeadIn * 1000).round());
    };
    setState(() {
      _sentLoc = loc;
      _playback = pb;
    });
    _follow.resume();
    // Услугата „медия“ — без нея Android замразява процеса във фонов режим
    // и звукът спира след минута-две (виж audio_background.dart).
    unawaited(AudioBackground.attach(pb,
        title: _current.title, book: widget.book.title, epub: widget.book.assetPath));
    await pb.start(fromSentence: k);
  }

  /// Беседата свърши. Включено ли е [AudioAutoNext] — отваря следващата
  /// глава със звук и я пуска. ⚠ Не сваля нищо само (мрежа само по воля на
  /// човека): несвалена следваща беседа — съобщение и стоп.
  Future<void> _onAudioFinished() async {
    // Житията: преходът е винаги, щом е включен — и ако гласът свърши,
    // преди да е влязъл (кратко последно изречение).
    // ⚠ И ако е влязъл, но вече НЕ звучи (зареждането се е провалило, бил е
    // прекъснат или е отзвучал, докато гласът се бавеше) — пуска се наново,
    // иначе житието свършваше в тишина (автора, 01.01.2027).
    if (_prehodOn && AudioOutroSetting.value && (!_outroBegun || !_outro.active)) {
      if (_outroBegun) audioLogAdd('преход: в края не звучи — пускам наново');
      _outroBegun = true;
      unawaited(_outro.beginBed(_prehodKey));
    }
    // Гласът на телефона: времената са приблизителни — изговори ли се
    // по-бързо, отколкото сме смятали, дудукът влиза поне в края.
    final pb = _playback;
    if (_phoneDuduk && pb != null && pb.isPhoneVoice && AudioOutroSetting.value && !_outroBegun) {
      _outroBegun = true;
      unawaited(_outro.beginBed(_dudukClip(pb)));
    }
    if (_outroBegun && _outro.active) {
      // Гласът свърши под тихата музика: тя се засилва, звучи сама и
      // затихва, а следващата беседа почва върху затихването.
      _outroPending = true;
      await _outro.finish(onNext: () {
        if (!_outroPending || !mounted) return;
        _outroPending = false;
        _outroCarry = true;
        unawaited(_goNextAudio().whenComplete(() => _outroCarry = false));
      });
      _outroPending = false;
      return;
    }
    await _goNextAudio();
  }

  /// Музиката влиза под последното изречение (или по-рано, ако то е късо).
  void _onAudioPosition() {
    final pb = _playback;
    if (pb == null) return;
    final t = pb.position.value;
    // ⚠ Връщането назад спира музиката през `onUserAction` (превъртането е
    // действие на човека) — НЕ по позицията: около края плейърът понякога
    // дава позиция, която изглеждаше като връщане (15.10.2026).
    if (_outroBegun) {
      // Пазачът (01.01.2027): преходът е влязъл, но вече не звучи (не се е
      // заредил и след трите опита) — докато гласът още чете, опитва наново.
      if (_prehodOn && !_outro.active && !_outroPending && _prehodRetries < 2 &&
          AudioOutroSetting.value && pb.playing.value && t < pb.readEnd - 1) {
        _prehodRetries++;
        audioLogAdd('преход: под текста не звучи — пускам наново ($_prehodRetries)');
        unawaited(_outro.beginBed(_prehodKey));
      }
      return;
    }
    if (!AudioOutroSetting.value || !pb.playing.value) return;
    if (_prehodOn) {
      // Звънът влиза малко преди края на гласа (преди тропарите, ако те
      // не се четат).
      if (t >= prehodStart(_prehodKey, readEnd: pb.readEnd, phone: pb.isPhoneVoice)) {
        _outroBegun = true;
        unawaited(_outro.beginBed(_prehodKey));
      }
      return;
    }
    if (t >= _outroAt && t < pb.chapter.duration - 0.3) {
      _outroBegun = true;
      unawaited(_outro.beginBed(_dudukClip(pb)));
    }
  }

  /// Дудукът на беседата — същият и при записа, и при гласа на телефона
  /// (там ключът на главата е друг — `phone:…`).
  bool get _phoneDuduk => !_prehodOn && _audio != null;

  String _dudukClip(ReadAloud pb) => outroClipFor(
      widget.book.assetPath, pb.isPhoneVoice ? _audioPart : pb.chapter.part, _index);

  /// Пауза насред музиката — тя затихва бързо (и влиза пак при пускане);
  /// пуснато наново след края, докато музиката звучи — преходът се отменя.
  void _onAudioPlaying() {
    final pb = _playback;
    if (pb == null) return;
    final v = pb.playing.value;
    // Пуснато наново — страницата пак следва гласа (освен ако вече следва).
    if (v && !_lastPlaying && !_follow.value) _follow.resume();
    // Спряно НЕ от човека насред беседата (обаждане по телефона) — музиката
    // спира с нея. ⚠ Близо до края — НЕ: там плейърът дава мигновени
    // „спрях" и музиката се прекъсваше без причина (автора, 15.10.2026).
    if (_lastPlaying && !v && !pb.completed && _outro.active &&
        pb.position.value < math.min(pb.chapter.duration, pb.readEnd) - 2.0) {
      _cancelOutro('прекъсване на беседата');
    }
    _lastPlaying = v;
  }

  /// Пауза, превъртане, ▶ отначало — музиката в края се маха.
  void _onAudioUserAction() {
    if (_outro.active || _outroPending) _cancelOutro('действие на човека');
  }

  void _cancelOutro([String why = '']) {
    _outroPending = false;
    _outroBegun = false;
    if (_outro.active) unawaited(_outro.stop(why: why));
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    super.didChangeAppLifecycleState(state);
    if (_playback != null) {
      audioLogAdd('приложението: ${state.name}');
      // ⚠ Диагностика: какво вижда Android, щом приложението отиде във
      // фонов режим и щом се върне (след замръзване).
      if (state == AppLifecycleState.paused || state == AppLifecycleState.resumed) {
        unawaited(AudioBackground.logDiag(state.name));
      }
    }
    // Връщане в приложението — иконката ▶/⏸ се сверява с плейъра.
    if (state == AppLifecycleState.resumed) _playback?.resync();
    _watchFreeze(state);
  }

  void _watchFreeze(AppLifecycleState state) {
    if (state == AppLifecycleState.paused && _playback != null) {
      _bgTicker?.cancel();
      _bgLastTick = DateTime.now();
      _bgTicker = Timer.periodic(const Duration(seconds: 1), (_) => _bgTick());
    } else if (state == AppLifecycleState.resumed) {
      if (_bgTicker != null) _bgTick();
      _bgWaitOn?.playing.removeListener(_bgRearm);
      _bgWaitOn = null;
      _bgTicker?.cancel();
      _bgTicker = null;
      _bgLastTick = null;
      if (_bgFroze) {
        _bgFroze = false;
        unawaited(BackgroundAudio.askAfterFreeze(context));
      }
    }
  }

  void _bgTick() {
    final pb = _playback;
    if (pb != null && !pb.playing.value) {
      // На пауза няма какво да се пази, а телефонът ТРЯБВА да може да заспи
      // (не е замръзване) — броячът спира и тръгва пак със звука.
      _bgTicker?.cancel();
      _bgTicker = null;
      _bgLastTick = null;
      _bgWaitOn?.playing.removeListener(_bgRearm);
      _bgWaitOn = pb..playing.addListener(_bgRearm);
      return;
    }
    final now = DateTime.now();
    final last = _bgLastTick;
    _bgLastTick = now;
    if (last == null || pb == null) return;
    final gap = now.difference(last).inMilliseconds;
    if (gap > 5000) {
      _bgFroze = true;
      audioLogAdd('замръзване във фонов режим: $gap ms');
    }
  }

  void _bgRearm() {
    final pb = _bgWaitOn;
    if (pb == null || !pb.playing.value) return;
    pb.playing.removeListener(_bgRearm);
    _bgWaitOn = null;
    if (_bgTicker != null || pb != _playback) return;
    _bgLastTick = DateTime.now();
    _bgTicker = Timer.periodic(const Duration(seconds: 1), (_) => _bgTick());
  }

  Future<void> _goNextAudio() async {
    // Гласът на телефона — следващото четиво, каквото и да е (свален ли е
    // записът му, пуска него).
    final cur = _playback;
    if (mounted && cur != null && cur.isPhoneVoice && AudioAutoNext.value) {
      // ⚠ В томовете денят и първото му житие са два записа в
      // съдържанието с ЕДИН И СЪЩ файл — следващият запис може да е същото
      // четиво; без прескачането то почваше отначало (31.10.2026).
      var next = _index + 1;
      while (next < _chapters.length && _chapters[next].href == _current.href) {
        next++;
      }
      if (next >= _chapters.length) return;
      await _goTo(next);
      if (!mounted || _index != next) return;
      await _onAudioTap();
      return;
    }
    final a = _audio;
    if (!mounted || a == null || !AudioAutoNext.value) return;
    int? next;
    for (var j = _index + 1; j < _chapters.length; j++) {
      final part = AudioBook.partOf(_chapters[j].href);
      if (part != null && a.has(part) && _chapters[j].href != _current.href) {
        next = j;
        break;
      }
    }
    if (next == null) return;
    final part = AudioBook.partOf(_chapters[next].href)!;
    if (!a.isDownloaded(part)) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Следващата беседа („${_chapters[next].title}“) не е свалена.')));
      return;
    }
    await _goTo(next);
    if (!mounted || _index != next) return;
    await _startAudio();
  }

  Future<void> _stopAudio({bool quiet = false}) async {
    final pb = _playback;
    if (pb == null) return;
    pb.sentence.removeListener(_onSentence);
    pb.position.removeListener(_onAudioPosition);
    pb.playing.removeListener(_onAudioPlaying);
    _playback = null;
    AudioBackground.detach(pb);
    // ⚠ При преминаване към следващата беседа музиката продължава да
    // затихва върху заглавието ѝ; при всяко друго спиране си отива.
    if (!_outroCarry) _cancelOutro('спрян звук / друга глава');
    _outroBegun = false;
    _outroPending = false;
    if (!quiet && mounted) {
      setState(() {
        _quoteRegion = -1;
        _quoteRegionEnd = -1;
        _quoteText = '';
      });
    }
    await pb.dispose();
  }

  /// Къде в текста е всяко изречение. Търси се ПОРЕД, напред от предишното —
  /// едно и също изречение („Да.") може да се среща много пъти.
  List<(int, int, int, int)?> _locateSentences(AudioChapter ch) {
    final f = foldBlocks(_quoteBlocks());
    var cur = 0;
    final out = <(int, int, int, int)?>[];
    for (final st in ch.sentences) {
      final fs = foldForMatch(st.text);
      if (fs.isEmpty) {
        out.add(null);
        continue;
      }
      // ⚠⚠ ПЪРВО НАПРЕД, назад — само ако напред няма нищо (16.10.2026).
      // Дотук търсенето почваше 300 знака НАЗАД и кратко изречение („Да.“),
      // казано малко по-рано, печелеше пред истинското — светваше предишното.
      // Назад се гледа само по старата причина: предишното изречение,
      // намерено „по началото“, да е избутало показалеца (c05, 13.10.2026).
      final back = math.max(0, cur - 300);
      int find(String s) {
        final a = f.text.indexOf(s, cur);
        if (a >= 0 && a - cur <= 4000) return a;
        final b = f.text.indexOf(s, back);
        return (b >= 0 && b < cur) ? b : -1;
      }

      var i = find(fs);
      var advance = fs.length;
      if (i < 0) {
        // Изречението може да се разминава в някой знак — опит по началото.
        final head = fs.substring(0, math.min(24, fs.length));
        i = find(head);
        if (i < 0) {
          out.add(null);
          continue;
        }
        // ⚠ Намерено само по началото — показалецът не бива да прескача
        // целия (несигурен) край, инак следващото изречение остава отзад.
        advance = head.length;
      }
      final last = math.min(i + fs.length, f.text.length) - 1;
      out.add((f.ofBlock[i], f.ofChar[i], f.ofBlock[last], f.ofChar[last] + 1));
      cur = math.min(i + advance, f.text.length);
    }
    return out;
  }

  /// Изречението, което съдържа мястото (блок, знак) — или последното преди него.
  int _sentenceAt(List<(int, int, int, int)?> loc, int block, int char) {
    var best = 0;
    for (var k = 0; k < loc.length; k++) {
      final l = loc[k];
      if (l == null) continue;
      if (l.$1 < block || (l.$1 == block && l.$2 <= char)) {
        best = k;
      } else {
        break;
      }
    }
    return best;
  }

  /// Докоснато е изречение при отворен плейър — гласът скача там и тръгва.
  void _onTapText(Offset global) {
    final pb = _playback;
    if (pb == null) return;
    final spot = spotAtPoint(context, global, _quoteBlocks(),
        (i) => i >= 0 && i < _regionKeys.length ? _regionKeys[i] : null, _dropCapBlockIndex());
    if (spot == null) return;
    final k = sentenceAtSpot(_sentLoc, spot.$1, spot.$2);
    if (k < 0) return;
    unawaited(() async {
      _follow.resume(tapped: k);
      await pb.seekToSentence(k);
      if (_playback == pb && !pb.playing.value) await pb.toggle();
    }());
  }

  /// „Към четеното": страницата се връща на изречението и пак го следва.
  void _backToSpoken() {
    _follow.resume();
    _onSentence();
  }

  void _onSentence() {
    final pb = _playback;
    if (pb == null || !mounted) return;
    final k = pb.sentence.value;
    final loc = (k >= 0 && k < _sentLoc.length) ? _sentLoc[k] : null;
    if (loc == null) return;
    final (b, c, bEnd, cEnd) = loc;
    final blocks = _quoteBlocks();
    if (bEnd >= blocks.length) return;
    final capLen = (b == _dropCapBlockIndex()) ? _currentDropCap().length : 0;
    setState(() {
      _quoteRegion = b;
      _quoteRegionEnd = bEnd;
      _quoteStart = (c - capLen).clamp(0, 1 << 30);
      final parts = <String>[];
      for (var x = b; x <= bEnd; x++) {
        final raw = blocks[x];
        final from = (x == b ? c : 0).clamp(0, raw.length);
        final to = (x == bEnd ? cEnd : raw.length).clamp(from, raw.length);
        parts.add(raw.substring(from, to));
      }
      _quoteText = parts.join('\n\n');
      _quoteLength = _quoteText.length;
    });
    if (_follow.shouldGlide(k)) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _glideToLine(b, c));
    }
  }

  /// ⚠⚠ ПЛАВНО, „много плавно" (изрично от автора). Плъзга се само когато
  /// изречението излезе извън удобната ивица на екрана, и то с дълга, мека
  /// крива — текстът тръгва, не подскача.
  void _glideToLine(int region, int charInRegion, {bool again = false}) {
    if (!mounted || !_scroll.hasClients) return;
    final target = _glideTarget(region, charInRegion);
    if (target == null) return;
    final pb = _playback, k = pb?.sentence.value;
    _scroll
        .animateTo(target,
            duration: Duration(milliseconds: again ? 600 : 1400),
            curve: Curves.easeInOutCubic)
        .then((_) {
      // ⚠ Целта се смята веднъж, в началото на кривата. Мръдне ли
      // подредбата междувременно (картинка, лист, построен по-късно),
      // плъзгането спираше встрани — затова още ЕДНА проверка накрая
      // (12.10.2026). Не и ако човек е плъзнал сам или изречението вече е
      // друго.
      if (again || !mounted || !_scroll.hasClients) return;
      if (_playback != pb || pb?.sentence.value != k) return;
      if (!_follow.value) return;
      final t2 = _glideTarget(region, charInRegion);
      if (t2 != null && (t2 - _scroll.position.pixels).abs() > 8) {
        _glideToLine(region, charInRegion, again: true);
      }
    });
  }

  /// Докъде да се плъзне при четене на глас — `null`, ако не трябва.
  ///
  /// [force] — без „удобната ивица": целта се връща винаги (при завъртане).
  double? _glideTarget(int region, int charInRegion, {bool force = false}) {
    if (region < 0 || region >= _regionKeys.length) return null;
    final position = _scroll.position;
    final box = _regionKeys[region].currentContext?.findRenderObject() as RenderBox?;
    if (box == null) return null;
    // ⚠ На заглавната (листове, всеки висок колкото екрана и центриран)
    // се плъзга до ЦЕЛИЯ ЛИСТ, не до реда: изречение, вдигнато на 30% от
    // екрана, реже листа и го показва „много по-нагоре" (автора,
    // 12.10.2026). Само ако листът се побира — в легнало е по-висок.
    final sheet = _sheetKeys[_sheetOf[region]]?.currentContext?.findRenderObject()
        as RenderBox?;
    if (sheet != null && sheet.size.height <= position.viewportDimension + 1) {
      final top = RenderAbstractViewport.of(sheet).getOffsetToReveal(sheet, 0).offset
          .clamp(position.minScrollExtent, position.maxScrollExtent);
      if (!force && (top - position.pixels).abs() < 2) return null;
      return top;
    }
    final line = _lineForChar(_currentRegions(), region, charInRegion, box.size.width);
    if (line == null) return null;
    final top = RenderAbstractViewport.of(box)
        .getOffsetToReveal(box, 0, rect: Rect.fromLTWH(0, line.$1, box.size.width, line.$2))
        .offset;
    final vp = position.viewportDimension;
    final y = top - position.pixels;
    if (!force && y >= vp * 0.12 && y <= vp * 0.62) return null;
    return (top - vp * 0.3).clamp(position.minScrollExtent, position.maxScrollExtent);
  }

  /// Коя част от цитата се пада на регион [i].
  String _quotePartFor(int i) {
    if (_quoteRegionEnd == _quoteRegion) return _quoteText;
    final parts = _quoteText.split('\n\n');
    final idx = i - _quoteRegion;
    if (idx < 0 || idx >= parts.length) return '';
    return parts[idx];
  }

  /// Слага синия фон върху html-а на регион [i].
  ///
  /// ⚠ Огледално на `_markQuoteHtml` в reader_screen.dart — там е пълният
  /// довод. Накратко: `_quoteText` идва от СЛЕПЕНИЯ блок (`content` плюс
  /// всеки изтеглен абзац, съединени с „\n"), а рисуването е на парчета,
  /// тъй че търсенето на целия цитат в едно парче се проваля МЪЛЧАЛИВО.
  String _markQuoteHtml(String html, int i) {
    if (i < _quoteRegion || i > _quoteRegionEnd || _quoteText.isEmpty) {
      return html;
    }
    final part = _quotePartFor(i);
    if (part.isEmpty) return html;

    var out = wrapQuoteByText(html, part, 'quotehit',
        hintStart: i == _quoteRegion ? _quoteStart : 0);
    if (out != html) return out;

    for (final piece in part.split('\n')) {
      if (piece.trim().length < 3) continue;
      final tried = wrapQuoteByText(out, piece, 'quotehit',
          hintStart: i == _quoteRegion ? _quoteStart : 0);
      if (tried != out) out = tried;
    }
    return out;
  }

  /// Отваря на мястото на цитат — същият механизъм като в четеца на жития.
  /// Името на четивото за СПОДЕЛЕН цитат.
  ///
  /// ⚠⚠ НЕ Е просто `_current.title`. Денят и първото му четиво делят един и
  /// същ файл (виж [chapterForHref]), тъй че при цитат от първото четиво за
  /// деня заглавието излизаше „Памет на 23 август" вместо името на светията —
  /// и то само тогава, затова изглеждаше, че се мени без правило.
  /// (Докладвано от потребителя, 06.09.2026.)
  ///
  /// ⚠ Добавката „по свт. Димитрий Ростовски" е по негово искане: тя казва за
  /// какъв ВИД четиво става дума. Разпознава се по името на тома — то е
  /// единственото, което го знае, а всичките дванайсет го носят.
  String _readingTitle() {
    // ⚠ Заглавната страница носи в съдържанието кратко име („Начало" в
    // „Разговори…") — при споделяне оттам се казва заглавието на книгата.
    if (_index == 0 && _isChitalnya && widget.book.title.isNotEmpty) {
      return widget.book.title;
    }
    final e = _current;
    final base = e.children.isEmpty ? e.title : e.children.first.title;
    return widget.book.assetPath.contains('Димитрий Ростовски')
        ? '$base, по свт. Димитрий Ростовски'
        : base;
  }

  void _goToQuote(ParsedQuoteLink q, {int tries = 0}) {
    // ⚠⚠ ЛИНК КЪМ ЦЯЛОТО ЧЕТИВО — няма какво да се търси и да се маркира.
    // Четивото просто се отваря от началото. Виж [buildReadingLink]: същият
    // адрес, същият път на отваряне, само с нулева дължина и без отпечатък.
    if (q.isWholeReading) return;

    final blocks = _quoteBlocks();
    // ⚠⚠ ТИХИЯТ ОТКАЗ — платен в този проект вече няколко пъти. Тук стоеше
    // голо `return`: извикването е ЕДНО, на кадъра след `initState`, а в този
    // миг главата може още да не е разчетена. Тогава цитатът просто не се
    // маркираше — без грешка, без следа в лога, и без втори опит.
    // (Докладвано от потребителя, 06.09.2026: „няма маркиране в четеца след
    // като последваш линка".)
    if (blocks.isEmpty) {
      if (tries < 8) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (mounted) _goToQuote(q, tries: tries + 1);
        });
      }
      return;
    }

    // ⚠ Виж същото място в reader_screen.dart — търси се през цялото четиво.
    final hit = locateParsedQuote(blocks, q);
    final b = hit.block.clamp(0, blocks.length - 1);

    // ⚠ Буквицата е в `_quoteBlocks`, но не и в рисувания текст — диапазонът
    // за фона трябва да е в координатите на РИСУВАНОТО.
    final capLen =
        (b == _dropCapBlockIndex()) ? _currentDropCap().length : 0;
    final bEnd = (b + (q.anchor.blockEnd - q.anchor.block))
        .clamp(b, blocks.length - 1);
    setState(() {
      _quoteRegion = b;
      _quoteRegionEnd = bEnd;
      _quoteStart = (hit.start - capLen).clamp(0, 1 << 30);
      _quoteLength = hit.length;
      // ⚠ ВИНАГИ от блоковете по КООРДИНАТИ, и то от ЦЕЛИЯ обхват — виж
      // подробния довод на същото място в reader_screen.dart: q.text е
      // отрязан до 60 знака, а взето само от първия блок, маркирането
      // изчезва за всеки следващ регион при цитат през няколко абзаца.
      final parts = <String>[];
      for (var k = b; k <= bEnd; k++) {
        final raw = blocks[k];
        final from = (k == b ? hit.start : 0).clamp(0, raw.length);
        final to = (k == bEnd
                ? (k == b ? hit.start + hit.length : q.anchor.charEnd)
                : raw.length)
            .clamp(from, raw.length);
        parts.add(raw.substring(from, to));
      }
      _quoteText = parts.join('\n\n');
    });
    // ⚠ 0.22 — цитатът в ГОРНАТА ЧАСТ, не най-горе: залепен за ръба
    // изглежда като начало на четивото и не се вижда какво го предхожда.
    _jumpToLine(b, hit.start, alignment: 0.22);
  }

  /// Индексът на региона с БУКВИЦА в текущото четиво, или -1.
  int _dropCapBlockIndex() {
    final rs = _currentRegions();
    for (var i = 0; i < rs.length; i++) {
      if (rs[i].kind == RegionKind.dropCap) return i;
    }
    return -1;
  }

  /// Плоският текст на блоковете — за цитатите.
  ///
  /// ⚠ В региона с буквицата инициалът Е ВЪТРЕ, за разлика от рисуваното.
  /// Той се отрязва при подготовката и се изписва отделно, тъй че без него
  /// цитат от началото на четиво излиза без първата си буква. Същото както
  /// в reader_screen.dart.
  List<String> _quoteBlocks() {
    final cap = _currentDropCap();
    final out = <String>[];
    for (final r in _currentRegions()) {
      final head = r.kind == RegionKind.dropCap ? cap : '';
      out.add([
        head + _plainOf(r.content),
        for (final x in r.rest) _plainOf(x),
      ].join('\n'));
    }
    return out;
  }

  // ⚠⚠ КЕШ НА ОТВОРЕНОТО ЧЕТИВО — една глава, прочетена ВЕДНЪЖ.
  //
  // Дотук `_currentRegions()` се викаше на осем места и ВСЯКО повикване
  // разархивираше главата от .epub наново, минаваше я през `_normalize`
  // (десетина регекса върху целия текст), разцепваше буквицата и строеше
  // регионите. При търсене това става по няколко пъти на заявка — оттам
  // идваше усещането, че търсачката в „Месецослов" пълзи.
  // (Диагностицирано от потребителя, 03.09.2026.)
  //
  // ⚠ Ползата е двойна и втората е по-важна: щом текстът е в паметта,
  // достъпът до .epub-а (и до базата при житията) е КРАТЪК — отваря се,
  // прочита се, приключва. Това маха и почвата за „database is already in
  // use" между две живи инстанции на приложението.
  //
  // ⚠ Кешът е за ЕДНА глава. Смени ли се четивото („следващо"/„предишно",
  // избор от съдържанието), старото се изхвърля и новото се чете веднъж —
  // виж [_invalidateChapterCache].
  String? _cachedHref;
  String? _cachedRaw;
  String? _cachedBody;
  List<ReaderRegion>? _cachedRegions;
  String? _cachedDropCap;

  /// Изхвърля кеша — вика се при всяка смяна на четивото.
  void _invalidateChapterCache() {
    _regionWidgets.clear();
    _regionSigs.clear();
    _cachedHref = null;
    _cachedRaw = null;
    _cachedBody = null;
    _cachedRegions = null;
    _cachedDropCap = null;
  }

  /// СУРОВИЯТ текст на главата, прочетен веднъж.
  ///
  /// ⚠ Ползва се от `build()` и от PDF-а. Дотук `build()` разархивираше
  /// главата ПРИ ВСЕКИ КАДЪР — по-скъпо дори от търсенето.
  String? _currentRaw() {
    if (_cachedHref == _current.href && _cachedRaw != null) return _cachedRaw;
    if (_cachedHref != _current.href) _invalidateChapterCache();
    _cachedHref = _current.href;
    return _cachedRaw = widget.book.readFile(_current.href);
  }

  /// Нормализираният текст на текущата глава, прочетен веднъж.
  String _currentBody() {
    if (_cachedHref == _current.href && _cachedBody != null) {
      return _cachedBody!;
    }
    return _cachedBody = _normalize(_currentRaw() ?? '');
  }

  /// Буквицата на текущото четиво, или празно.
  ///
  /// ⚠ Нужна е за БРОЕНЕТО при търсене: инициалът се отрязва от текста и се
  /// рисува отделно, тъй че без него дума, започваща с първата буква на
  /// четивото, не се намираше изобщо.
  String _currentDropCap() {
    if (_cachedDropCap != null && _cachedHref == _current.href) {
      return _cachedDropCap!;
    }
    final (_, _, cap, _, _) = _splitDropCap(_currentBody());
    return _cachedDropCap = cap;
  }

  /// [splitDropCap], освен ако книгата не иска БЕЗ буквица
  /// ([EpubBook.noDropCap]) — тогава всичко е обикновен текст.
  (String, String, String, String, String) _splitDropCap(String body) =>
      widget.book.noDropCap ? (body, '', '', '', '') : splitDropCap(body);

  List<ReaderRegion> _currentRegions() {
    if (_cachedRegions != null && _cachedHref == _current.href) {
      return _cachedRegions!;
    }
    final body = _currentBody();
    // ⚠ splitDropCap сега връща и евентуална отваряща кавичка пред
    // буквицата (виж drop_cap.dart) — не се ползва тук (само за преброяване
    // на региони), затова е "_" и не се подава на computeRegions: тя строи
    // региони от текст (beforeHtml/firstP/afterHtml), не от глифа на
    // буквицата — той се подава директно на DropCapParagraph по-долу.
    final (beforeHtml, _, dropCap, firstP, afterHtml) = _splitDropCap(body);
    return _cachedRegions =
        computeRegions(beforeHtml, dropCap, firstP, afterHtml);
  }

  int _countIn(String html, String foldedQuery) {
    if (foldedQuery.isEmpty || html.isEmpty) return 0;
    final folded = fold(_plainOf(html));
    var n = 0, from = 0;
    while (true) {
      final mm = nextFoldedMatch(folded.text, foldedQuery, from);
      if (mm == null) break;
      final at = mm.$1, len = mm.$2;
      n++;
      from = at + len;
    }
    return n;
  }

  /// Сборът на [_countIn] по няколко HTML низа — за
  /// [ReaderRegion.rest] (следващите абзаци до буквицата).
  int _countInList(List<String> htmls, String foldedQuery) {
    var n = 0;
    for (final html in htmls) {
      n += _countIn(html, foldedQuery);
    }
    return n;
  }

  /// Абсолютното отместване (в скрола) на всяко съвпадение.
  ///
  /// По РЕАЛНАТА геометрия на построените региони плюс реда вътре в тях —
  /// същото, което прави четецът на жития. Дотук тук се смяташе
  /// „съотношение × maxScrollExtent", което приема, че всички редове са
  /// еднакво високи: заглавия, полета между абзаците и буквицата го
  /// разместваха.
  void _recomputeHitYs() {
    if (_query.isEmpty || !_scroll.hasClients) {
      _hitYs = const [];
      return;
    }
    final regions = _currentRegions();
    final ys = <double>[];
    for (int i = 0; i < regions.length && i < _regionKeys.length; i++) {
      final r = regions[i];
      final count = _countIn(r.content, _query) + _countInList(r.rest, _query);
      if (count == 0) continue;
      final ctx = _regionKeys[i].currentContext;
      final box = ctx?.findRenderObject() as RenderBox?;
      if (box == null) {
        for (var k = 0; k < count; k++) {
          ys.add(0);
        }
        continue;
      }
      // Две различни неща от една мярка:
      //   • за СКРОЛА — абсолютно отместване (виж getOffsetToReveal);
      //   • за ЧЕРТИЧКИТЕ — къде е това вътре в съдържанието, 0..1.
      final top =
          RenderAbstractViewport.of(box).getOffsetToReveal(box, 0.0).offset;
      // ⚠⚠ ВСИЧКИ ПОЗИЦИИ В РЕГИОНА С ЕДНО МЕРЕНЕ — виж [_lineDysForRegion].
      // Дотук се викаше `_lineOfMatch` за ВСЯКО съвпадение поотделно, а то
      // строи нов `LineLocator` (пълен TextPainter.layout на абзаца) и го
      // изхвърля. Оттам „по няколко секунди на всяка въведена буква".
      final dys = _lineDysForRegion(regions, i, count, box.size.width);
      for (int k = 0; k < count; k++) {
        ys.add(top + (k < dys.length ? dys[k] : 0));
      }
    }
    if (mounted) setState(() => _hitYs = ys);
  }

  /// Колко пъти се среща заявката в даден откъс HTML.
  int _countHits(String html) {
    if (_query.isEmpty) return 0;
    final folded = fold(_plainOf(html));
    var n = 0, from = 0;
    while (true) {
      final mm = nextFoldedMatch(folded.text, _query, from);
      if (mm == null) break;
      final at = mm.$1, len = mm.$2;
      n++;
      from = at + len;
    }
    return n;
  }

  /// Чистият текст на главата — по него се броят и разполагат съвпаденията.
  // ⚠ Разкодирай знаците (`&gt;` → `>`): на екрана flutter_html ги показва
  // разкодирани и изречението се търси там. С `-&gt;` в c11 („помисъл ->
  // словесност -> действие“) цитатът не се намираше и изречението не
  // светваше, докато се чете на глас (автора, 30.11.2026).
  static String _plainOf(String html) => decodeEntities(html
          .replaceAll(RegExp(r'<[^>]+>'), ''))
      .replaceAll(RegExp(r'\s+'), ' ')
      .trim();

  /// Отместването и височината на реда с k-тото съвпадение в региона [i].
  (double, double)? _lineOfMatch(
      List<ReaderRegion> regions, int i, int k, double width) {
    if (width <= 0 || i < 0 || i >= regions.length) return null;
    final r = regions[i];
    final lineH = ReaderFontSize.value * kReaderLineHeight;

    if (!r.isHtml) {
      final state = _dropCapKey.currentState;
      if (state == null) return null;
      // ⚠ БУКВИЦАТА СЕ БРОИ И ТУК — виж същото място в reader_screen.dart.
      // Броено само по остатъка, съвпадение в инициала отместваше всички
      // следващи с едно и обхождането скролваше до СЛЕДВАЩОТО намерено.
      final cap = _currentDropCap();
      final starts = matchStartsOf(cap + _plainOf(r.content), _query);
      if (k < starts.length) {
        final at = starts[k];
        // Съвпадение в буквицата се цели на върха на абзаца: инициалът се
        // рисува отделно и няма своя позиция в текстовия поток.
        final dy = at < cap.length ? 0.0 : state.dyForChar(at - cap.length);
        return dy == null ? null : (dy, lineH);
      }
      var remaining = k - starts.length;
      for (var pi = 0; pi < r.rest.length; pi++) {
        final startsI = matchStartsOf(_plainOf(r.rest[pi]), _query);
        if (remaining < startsI.length) {
          final dy = state.dyForCharInRest(pi, startsI[remaining]);
          return dy == null ? null : (dy, lineH);
        }
        remaining -= startsI.length;
      }
      return null;
    }

    final (base, topMargin) = _measureStyleFor(r.content);
    final locator =
        LineLocator.forHtml(html: r.content, base: base, maxWidth: width);
    try {
      final at = locator.charOfMatch(_query, k);
      if (at == null) return null;
      return (
        topMargin + locator.dyForChar(at),
        locator.lineHeightForChar(at),
      );
    } finally {
      locator.dispose();
    }
  }

  /// Отместванията на ВСИЧКИ съвпадения в един регион — с ЕДНО мерене.
  ///
  /// ⚠⚠ ЗАРАДИ ТОВА ТЪРСЕНЕТО ЗАБИВАШЕ ПРИ ВСЯКА БУКВА. `_recomputeHitYs`
  /// викаше `_lineOfMatch(regions, i, k, …)` в цикъл по `k`, а всяко
  /// повикване СТРОИ нов `LineLocator` (пълен `TextPainter.layout` на
  /// целия абзац) и веднага го изхвърля. Регион с 50 съвпадения значеше 50
  /// оформления на един и същи текст, а честа буква като „с" дава хиляди
  /// през цялото четиво — квадратично по брой съвпадения.
  /// (Докладвано от потребителя, 04.09.2026: „пишеш „слънце", а то се бави
  /// по няколко секунди на всяка буква".)
  ///
  /// Тук оформлението е ЕДНО на регион и от него се вадят всички позиции.
  /// ⚠ Резултатът е ЕДИН КЪМ ЕДИН с досегашния — същият `LineLocator`,
  /// същите `charOfMatch`/`dyForChar`; сменен е само редът на работа.
  List<double> _lineDysForRegion(
      List<ReaderRegion> regions, int i, int count, double width) {
    if (width <= 0 || i < 0 || i >= regions.length || count <= 0) {
      return const [];
    }
    final r = regions[i];
    final out = <double>[];

    if (!r.isHtml) {
      final state = _dropCapKey.currentState;
      if (state == null) return const [];
      // ⚠ Буквицата се брои и тук — виж [_lineOfMatch] за пълния довод.
      // Началата се смятат ВЕДНЪЖ за абзац, а не наново за всяко k.
      final cap = _currentDropCap();
      final starts = matchStartsOf(cap + _plainOf(r.content), _query);
      for (final at in starts) {
        if (out.length >= count) return out;
        out.add(at < cap.length ? 0.0 : (state.dyForChar(at - cap.length) ?? 0));
      }
      for (var pi = 0; pi < r.rest.length; pi++) {
        final startsI = matchStartsOf(_plainOf(r.rest[pi]), _query);
        for (final at in startsI) {
          if (out.length >= count) return out;
          out.add(state.dyForCharInRest(pi, at) ?? 0);
        }
      }
      return out;
    }

    final (base, topMargin) = _measureStyleFor(r.content);
    final locator =
        LineLocator.forHtml(html: r.content, base: base, maxWidth: width);
    try {
      // ⚠ ВСИЧКИ позиции с едно обхождане — виж [LineLocator.allMatchChars].
      final ats = locator.allMatchChars(_query);
      for (var k = 0; k < count; k++) {
        out.add(k < ats.length ? topMargin + locator.dyForChar(ats[k]) : 0);
      }
    } finally {
      locator.dispose();
    }
    return out;
  }

  /// Отместването и височината на реда със знак [charInRegion] от региона
  /// [i]. Общо за отметките и (през _lineOfMatch) за търсенето.
  (double, double)? _lineForChar(
      List<ReaderRegion> regions, int i, int charInRegion, double width) {
    if (width <= 0 || i < 0 || i >= regions.length) return null;
    final r = regions[i];
    final lineH = ReaderFontSize.value * kReaderLineHeight;
    if (!r.isHtml) {
      final dy = _dropCapKey.currentState?.dyForChar(charInRegion);
      return dy == null ? null : (dy, lineH);
    }
    final (base, topMargin) = _measureStyleFor(r.content);
    final locator =
        LineLocator.forHtml(html: r.content, base: base, maxWidth: width);
    try {
      return (
        topMargin + locator.dyForChar(charInRegion),
        locator.lineHeightForChar(charInRegion),
      );
    } finally {
      locator.dispose();
    }
  }

  /// Кой знак стои на пиксел [dy] в региона [i] — обратното на [_lineForChar].
  int? _charAtDyInRegion(
      List<ReaderRegion> regions, int i, double dy, double width) {
    if (width <= 0 || i < 0 || i >= regions.length) return null;
    final r = regions[i];
    if (!r.isHtml) return _dropCapKey.currentState?.charAtDy(dy);
    final (base, topMargin) = _measureStyleFor(r.content);
    final locator =
        LineLocator.forHtml(html: r.content, base: base, maxWidth: width);
    try {
      return locator.charAtDy(dy - topMargin);
    } finally {
      locator.dispose();
    }
  }

  /// Денят, под който стои това четиво в съдържанието.
  ///
  /// Съдържанието на томовете е двуетажно: ден → жития в него. Записът
  /// пази и двете, защото само заглавието на житието не казва кога се чете,
  /// а само денят не казва кое от четивата му е било отворено.
  String _dayTitleOf(EpubTocEntry entry) {
    for (final day in widget.book.toc) {
      if (day.children.isEmpty) continue;
      if (day.title == entry.title) return '';  // самият ден е отворен
      for (final child in day.children) {
        if (child.href == entry.href && child.anchor == entry.anchor) {
          return day.title;
        }
      }
    }
    return '';
  }

  /// (абзац, знак) на най-горния видим ред — това записва отметката.
  (int, int)? _topmostLine() {
    if (!_scroll.hasClients) return null;
    final regions = _currentRegions();
    final pixels = _scroll.position.pixels;
    for (int i = 0; i < regions.length && i < _regionKeys.length; i++) {
      final ctx = _regionKeys[i].currentContext;
      final box = ctx?.findRenderObject() as RenderBox?;
      if (box == null) continue;
      final top =
          RenderAbstractViewport.of(box).getOffsetToReveal(box, 0.0).offset;
      if (top + box.size.height <= pixels) continue; // изцяло над екрана
      final dy = pixels - top;
      if (dy < 0) return (i, 0);
      return (i, _charAtDyInRegion(regions, i, dy, box.size.width) ?? 0);
    }
    return null;
  }

  /// Стилът и горното поле, с които се РИСВА даден регион — мерещият
  /// трябва да е огледален на рисуващия (виж същото в reader_screen).
  (TextStyle, double) _measureStyleFor(String html) {
    final size = ReaderFontSize.value;
    final head = html.trimLeft();
    if (head.startsWith('<h3')) {
      return (
        TextStyle(fontFamily: kTitleFamily,
      fontFamilyFallback: kTitleFallback, fontSize: size + 12, height: 1.05),
        18.0,
      );
    }
    if (head.contains('class="memorydate"')) {
      return (
        TextStyle(
          fontFamily: kBodyFamily,
          fontSize: size - 1,
          height: kReaderLineHeight,
          fontStyle: FontStyle.italic,
        ),
        2.0,
      );
    }
    return (
      TextStyle(
        fontFamily: kBodyFamily,
        fontSize: size,
        height: kReaderLineHeight,
      ),
      8.0,
    );
  }

  /// Къде да легне чертичката: „място в текста / цялата дължина" — същата
  /// сметка като в четеца на жития (_allMatchRatios там).
  ///
  /// Палецът представя ЦЕЛИЯ екран, тъй че мястото на чертичката ВЪТРЕ в
  /// него казва къде на екрана стои намереното — горе, по средата или долу.
  /// Това е показание на уред, не украса.
  ///
  /// И излиза от сметка, не от нагласяне. Искаме
  /// `tick(Y) = палецГоре(o) + ((Y − o) / екран) × палец`. Заместим ли
  /// `палецГоре(o) = (o / maxScroll) × (път − палец)` и
  /// `палец = път × екран / съдържание`, членовете с текущата позиция `o`
  /// се съкращават напълно и остава `Y / съдържание`.
  ///
  /// ⚠ Всяко „подобрение" тук (изваждане на подравняването, поправки с
  /// дължината на палеца) РАЗВАЛЯ: залепва чертичката за единия му край.
  /// Разминаването, което гонехме, идваше от друго — лентата с чертичките
  /// беше ИЗВЪН SafeArea, а скролът вътре в нея.
  double _tickRatioFor(double matchY) {
    final p = _scroll.position;
    final content = p.maxScrollExtent + p.viewportDimension;
    if (content <= 0) return 0;
    return (matchY / content).clamp(0.0, 1.0);
  }

  /// Отстъпът отгоре на лентата с чертичките: лентата за търсене (тя е на
  /// мястото на обикновената, със същата височина) плюс луфта на скролбара.
  static const double _ticksLaneTop = kReaderToolbarHeight + 4;

  /// Колко от височината на екрана да остане НАД намереното.
  static const double _hitAlignment = 0.30;

  void _scrollToHit(int i) {
    if (i < 0 || !_scroll.hasClients) return;
    if (i >= _hitYs.length) return;
    final position = _scroll.position;
    final target = (_hitYs[i] - position.viewportDimension * _hitAlignment)
        .clamp(position.minScrollExtent, position.maxScrollExtent);
    if ((position.pixels - target).abs() < 8) return;
    _scroll.animateTo(target,
        duration: const Duration(milliseconds: 280), curve: Curves.easeOut);
  }

  void _stepHit(int delta) {
    if (_total == 0) return;
    setState(() => _currentHit = (_currentHit + delta + _total) % _total);
    _scrollToHit(_currentHit);
  }

  Future<void> _showMoreMenu() async {
    // СЪЩОТО меню като в четеца на жития — точките живеят в
    // reader_more_menu.dart (kReaderMenuItems), за да не се разминат.
    // Книга с оригинален PDF получава и точка за цялата книга.
    final items = [...kReaderMenuItems];
    final disabled = <String>{};
    {
      // Слуша се ВСЯКО четиво — без запис чете гласът на телефона.
      final String label;
      if (_audio != null && !AudioRegistry.known) {
        label = 'Провери за звук';
      } else if (_hasAudio && _audio!.isDownloaded(_audioPart)) {
        label = 'Слушай записа';
      } else {
        label = 'Слушай';
      }
      items.insert(
          0,
          ReaderMenuItem(
              icon: const Icon(Icons.headphones, size: 24, color: AppColors.textSecondary),
              label: label,
              value: _kListenValue));
      if (_hasAudio && _audio!.isDownloaded(_audioPart)) {
        items.insert(
            1,
            ReaderMenuItem(
                icon: const Icon(Icons.delete_outline, size: 24, color: AppColors.textSecondary),
                label: 'Изтрий звука (${audioSizeLabel(_audio.sizeOf(_audioPart!))})',
                value: _kDeleteAudioValue));
      }
    }
    if (widget.book.bookPdf != null) {
      items.insert(items.indexOf(kSharePdfMenuItem) + 1, kShareBookPdfMenuItem);
    }
    final choice = await showReaderMoreMenu(context, items: items, disabled: disabled);
    if (!mounted || choice == null) return;
    if (choice == _kDeleteAudioValue) {
      if (_playback?.chapter.part == _audioPart) await _stopAudio();
      if (mounted) await askAudioDelete(context, _audio!, _audioPart!, title: _current.title);
      return;
    }
    if (choice == _kListenValue) {
      if (_audio != null && !AudioRegistry.known) {
        final err = await AudioRegistry.check();
        if (!mounted) return;
        final msg = err ??
            (_hasAudio
                ? 'Тази беседа има запис — печатът до слушалките долу вдясно.'
                : 'Записи още няма — слушалките долу вдясно четат с гласа на устройството.');
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
        return;
      }
      await _onAudioTap();
    } else if (choice == kReaderSettingsMenuItem.value) {
      // Локална настройка — drawer, СЪЩИЯТ принцип като в календара; цял
      // отделен екран е само за общите настройки от главното меню.
      _scaffoldKey.currentState?.openEndDrawer();
    } else if (choice == kBookmarksMenuItem.value) {
      // Един и същи списък: там са и отметките от житията, и тукашните.
      Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => BookmarksListScreen(
          load: () => allBookmarkEntries(lookupBySlug),
        ),
      ));
    } else if (choice == kQuotesMenuItem.value) {
      openQuotesList(context, lookupBySlug);
    } else if (choice == kShareReadingMenuItem.value) {
      // ⚠ СЪЩИТЕ изрази, с които се храни QuotableSelectionArea — инак
      // споделеният цитат и споделеното четиво биха сочили различно.
      shareReading(
        source: QuoteSource.book,
        locator: '${widget.book.assetPath}|${_current.href}',
        title: _readingTitle(),
      );
    } else if (choice == kSharePdfMenuItem.value) {
      _shareAsPdf();
    } else if (choice == kShareBookPdfMenuItem.value) {
      final bytes = widget.book.bookPdf;
      if (bytes != null) {
        await Printing.sharePdf(
            bytes: bytes, filename: '${_fileSafe(widget.book.title)}.pdf');
      }
    }
  }

  /// Изнася ТЕКУЩАТА глава като PDF и отваря диалога за споделяне.
  ///
  /// Оформлението е същото като при житията — един и същ `pdf_export.dart`
  /// върху един и същ HTML, тъй че изнесеният файл изглежда като четивото.
  ///
  /// ⚠ Заглавието НЕ се подава отделно. В книгите то е вътре в главата
  /// (`<h1>` → `<h3>` след _normalize), а `sharePdf` го разпознава по
  /// `hasOwnTitle` и пропуска своето — инак излизат две заглавия едно под
  /// друго. При житията е обратното: там името идва отвън.
  Future<void> _shareAsPdf() async {
    // ⚠ Книга, която носи СВОЯ PDF на главата (изрязан от печатния
    // оригинал), споделя него — оформлението е точно като на хартия
    // (искане на автора). От заглавната страница — цялата книга.
    final own = _index == 0
        ? widget.book.bookPdf
        : widget.book.chapterPdf(_current.href);
    if (own != null) {
      await Printing.sharePdf(
          bytes: own,
          filename: '${_fileSafe(_index == 0 ? widget.book.title : _current.title)}.pdf');
      return;
    }
    final raw = _currentRaw();
    if (raw == null) return;
    await shareReaderPdf(
      context,
      title: _current.title,
      bodyHtml: _chapterHtml(raw),
      fileName: '${_fileSafe(_current.title)}.pdf',
      // Главите започват с буквица, както житията — освен в книга, която
      // иска без нея (EpubBook.noDropCap).
      withDropCap: !widget.book.noDropCap,
    );
  }

  /// Име за файл от заглавие на глава: без знаци, които някои файлови
  /// системи и приложения за споделяне не приемат.
  static String _fileSafe(String s) =>
      s.replaceAll(RegExp(r'[\\/:*?"<>|]'), ' ').trim();

  // ── Съдържанието ────────────────────────────────────────────────────────

  /// Плъзгането на панела със съдържанието.
  ///
  /// Собствен контролер, защото подразбиращият се на `showModalBottomSheet`
  /// е 250 ms навън и 200 ms навътре — при панел, висок колкото екрана, това
  /// е толкова бързо, че прибирането не се вижда като движение, а като
  /// премигване. Особено при прекъснат жест: дръпнеш ли надолу и пуснеш по
  /// средата, панелът просто изчезва.
  ///
  /// Кривите остават тези на BottomSheet — тук се разтяга само времето.
  late final AnimationController _tocSlide = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 420),
    reverseDuration: const Duration(milliseconds: 360),
  );

  /// [focusSearch] отваря панела с курсор в полето за търсене (лупата на
  /// заглавната страница — виж [_toggleSearch]). Плъзгането до маркирания
  /// ред се прави и тогава: при първия въведен знак обхождането само ще
  /// отведе другаде, а дотогава няма причина списъкът да стои на началото.
  Future<void> _showToc({bool focusSearch = false}) async {
    final palette = ReaderTheme.palette;
    _prewarmBookSearch();
    final chosen = await showModalBottomSheet<Object>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      transitionAnimationController: _tocSlide,
      backgroundColor: palette.bg,
      builder: (_) => _TocSheet(
        toc: widget.book.toc,
        chapters: _chapters,
        // ⚠ От ЗАГЛАВНАТА страница се маркира последно четеното житие, а
        // не самата тя. Дотогава маркиран стоеше най-горният ред — тоест
        // заглавната, — което не казваше нищо: човек и без това идва
        // оттам. Така съдържанието помни вместо него.
        current: _index == 0 ? (_lastRead?.chapter ?? 0) : _index,
        palette: palette,
        autofocusSearch: focusSearch,
        collapsible: widget.book.collapsibleToc,
        wholeBook: _isChitalnya,
        audio: _audio,
        beforeAudioRemove: (parts) async {
          if (parts.contains(_playback?.chapter.part)) await _stopAudio();
        },
      ),
    );
    // Число — избрано четиво; низ — Enter при „в целия том" (виж
    // _TocSheetState._submit): търсенето се пуска оттук, от четеца.
    if (chosen is int) _goTo(chosen);
    if (chosen is _ListenAt) {
      await _goTo(chosen.index);
      if (mounted) await _onAudioTap(recording: true);
    }
    if (chosen is String) _runBookSearch(chosen);
  }

  @override
  Widget build(BuildContext context) {
    final palette = ReaderTheme.palette;
    // ⚠ ОТ КЕША, не от архива: това е `build()` и се вика при всеки кадър.
    final raw = _currentRaw();

    return Scaffold(
      key: _scaffoldKey,
      // Фонът на СКЕЛЕТА е цветът на инструментите, а не на четеца — под
      // него остава само ивицата на системната лента (виж SafeArea долу).
      // Така тя стои еднакво тъмна и в светла тема, вместо да светне
      // кремава заедно със страницата. Точно както в четеца на жития.
      backgroundColor: AppColors.toolbar,
      // ЗВУК — четене на глас има само в този четец (18.10.2026).
      endDrawer: const SettingsDrawer(sections: {SettingsSection.reader, SettingsSection.audio}),
      // Мини плейърът — само докато звучи беседа (четене на глас).
      bottomNavigationBar: _playback == null
          ? null
          : AudioMiniPlayer(
              key: ObjectKey(_playback),
              playback: _playback!,
              onClose: () => _stopAudio(),
              onSeek: _follow.resume,
              recording: _playback!.isPhoneVoice && _hasAudio
                  ? AudioRecordingChip(
                      book: _audio!, part: _audioPart!, onTap: _downloadRecording)
                  : null),
      // Копчето със слушалките — при всяко четиво, докато плейърът е затворен
      // (виж AudioFab защо не е в лентата); при запис — с печата „екстра".
      floatingActionButton: _playback != null
          ? null
          : AboveResumePrompt(
              height: _promptHeight,
              child: AudioFab(
                  book: _audio,
                  part: _audioPart,
                  onTap: _onAudioTap,
                  onSeal: _downloadRecording),
            ),
      body: SafeArea(
        bottom: false,
        // Лентата се ПРИБИРА при плъзгане надолу и се връща при плъзгане
        // нагоре — същото поведение като в четеца на жития (SliverAppBar с
        // floating+snap, без pinned). При четене на дълъг текст всеки
        // изгубен ред се усеща.
        child: Container(
          // Фонът на СТРАНИЦАТА — вътре в SafeArea, за да не покрие ивицата
          // на системната лента (тя остава с цвета на инструментите).
          color: palette.bg,
          // ПРИ ТЪРСЕНЕ лентата излиза ИЗВЪН скролируемото и застава като
          // обикновен AppBar в Column — както в четеца на жития.
          //
          // Не е подредба заради подредбата: докато лентата е sliver вътре
          // в скрола, пътят на палеца започва от самия връх на екрана и
          // палецът навлиза зад полето за търсене. Изнесена, тя отрязва
          // изгледа и палецът тръгва изпод нея — оттам и чертичките лягат
          // точно срещу него.
          // Чертичките и подканата стоят НАД скрола, затова е Stack — и
          // ВЪТРЕ в SafeArea, за да мерят от същото начало като него.
          // Отвън координатите им се разминават с височината на системната
          // ивица и разминаването расте надолу.
          child: Stack(children: [
          _searchOpen
              ? Column(children: [
                  // AppBar като дете на Column не получава височина отвън —
                  // затова е в SizedBox (същото и в четеца на жития).
                  _searchBar(),
                  Expanded(
                      child: _scrollBody(palette, raw, withHeader: false)),
                ])
              : _scrollBody(palette, raw, withHeader: true),
        if (_playback != null)
          Positioned(
            left: 0,
            right: 0,
            bottom: 14,
            child: Center(child: BackToSpoken(follow: _follow, onTap: _backToSpoken)),
          ),
        // „Продължи оттам, докъдето стигна" — изскача веднъж при отваряне
        // и изчезва само, ако не го докоснат. Прозорчето е ОБЩО с четеца
        // на жития (виж reader_resume_prompt.dart).
        if (_saved != null && !_promptShown)
          Positioned(
            left: 12,
            right: 12,
            bottom: 20,
            child: ResumePrompt(
              background: palette.sheet,   // ⚠ от палитрата, не закован цвят:
                                   // в светла тема тъмният фон правеше
                                   // прозорчето нечетимо (текстът също е
                                   // тъмен), а в тъмна се сливаше със
                                   // страницата.
              ink: palette.ink,
              dim: palette.dim,
              height: _promptHeight,
              onJump: _jumpToSaved,
              onDeleted: () {
                BookPositionStore.clear(
                    widget.book.assetPath, _current.href);
                setState(() {
                  _saved = null;
                  _isBookmarked = false;
                  _savedChapter = null;
                  _savedOffset = null;
                  _awaitingDecision = false;
                });
              },
              // Затваряне без избор: отметката ОСТАВА и продължава да следи
              // — човекът просто чете оттам, докъдето е отворил.
              onClosed: () => setState(() {
                _promptShown = true;
                _awaitingDecision = false;
              }),
            ),
          ),
        // Отстъпът отгоре съвпада с височината на лентата (44) плюс тази
        // за търсене (52) — за да легнат чертичките точно върху скролбара.
        if (_searchOpen && _total > 0)
          matchTicksOverlay(
            // Съотношенията се смятат В МОМЕНТА НА РИСУВАНЕ, а не се пазят:
            // те зависят от височината на изгледа, а тя се мени (завъртане,
            // прибиране на лентата, промяна в SafeArea). Запазени веднъж,
            // остаряват тихо и чертичките се разминават с палеца.
            ratios: [for (final y in _hitYs) _tickRatioFor(y)],
            currentIndex: _currentHit,
            palette: palette,
            top: _ticksLaneTop,
          ),
          ]),
        ),
      ),
    );
  }

  /// Разширенията за flutter_html — ЕДНИ И СЪЩИ навсякъде в този четец.
  ///
  /// Не са `const`, защото картинките трябва да знаят от коя книга и от коя
  /// глава идват, за да разрешат относителния си път.
  List<HtmlExtension> get _htmlExtensions => [
        const ReaderSupExtension(),
        BookImageExtension(book: widget.book, chapterHref: _current.href),
        BookTitleExtension(
            palette: ReaderPalette(ReaderTheme.dark),
            fontSize: ReaderFontSize.value),
      ];

  /// Адресът на житието в azbyka.ru, или null.
  ///
  /// Номерът на статията е оцелял в самите томове като `id` на заглавието:
  /// `<h1 id="642" …>`. Той съвпада с номера в адреса на сайта, откъдето са
  /// свалени книгите — проверено за 1505 от 1533 записа в съдържанията
  /// (останалите 28 са заглавни страници и сборни дялове).
  ///
  /// ⚠ Чете се от СУРОВИЯ html, преди _normalize: там `<h1>` става `<h3>`
  /// и от него остава само текстът, тъй че `id`-то се губи.
  ///
  /// ⚠ Само за томовете по св. Димитрий Ростовски. Проверката е по името на
  /// файла, защото пътят в адреса (`Dmitrij_Rostovskij/zhitija-svjatykh`) е
  /// техен и на друга книга би сочил в празното.
  String? _sourceUrl(String raw) {
    if (!widget.book.assetPath.contains('Димитрий Ростовски')) return null;
    // ⚠ Приема се и „calibre_pb_N", не само голото число. При първите
    // единайсет жития на януари calibre е сложил свой знак за нова страница
    // и е презаписал оригиналния id — номерът обаче е СЪЩИЯ (сверено срещу
    // сайта за 1, 3, 7, 10, 11). Формата се среща само там и само в <h1>,
    // тъй че е безопасно да се брои за равностойна. Без нея точно първите
    // страници, които човек отваря, оставаха без източник.
    final m = RegExp(r'<h1\b[^>]*\bid="(?:calibre_pb_)?(\d+)"')
        .firstMatch(raw);
    if (m == null) return null;
    return 'https://azbyka.ru/otechnik/Dmitrij_Rostovskij/zhitija-svjatykh/'
        '${m.group(1)}';
  }

  /// HTML-ът на главата, готов за рисуване И за PDF.
  ///
  /// ⚠ ЕДНО място за двете. Дотогава сглобяването живееше вътре в
  /// [_chapterBody], тъй че PDF-ът трябваше да го повтори — и при първата
  /// поправка (нов клас, друг ред за източника) двете щяха да се разминат
  /// мълчаливо: на екрана едно, в изнесения файл друго.
  String _chapterHtml(String raw) {
    var body = _normalize(raw);
    // Редът с източника накрая — само в приложението; .epub-ите остават
    // каквито ги прави конвейерът. Класът `.source` вече се рисува от
    // reader_styles.dart (приглушен курсив с отстояние отгоре).
    final src = _sourceUrl(raw);
    if (src != null) {
      body += '<p class="source">Източник: <a href="$src">azbyka.ru</a></p>';
    }
    return body;
  }

  /// Готовите widget-и на HTML-регионите и подписът, от който са направени.
  /// ⚠ Чистят се при смяна на глава — виж [_invalidateChapterCache].
  final Map<int, Widget> _regionWidgets = {};
  final Map<int, String> _regionSigs = {};

  /// Всичко извън самата заявка, което мени вида на регион. Влиза в подписа,
  /// за да не остане кеширан widget със стария шрифт или стара тема.
  String get _regionSigPrefix => '${ReaderFontSize.value}|${ReaderTheme.dark}'
      '|${ReaderDropCapScale.value.name}|$_quoteRegion|$_quoteRegionEnd';

  Widget _chapterBody(String raw, ReaderPalette palette) {
    final body = _chapterHtml(raw);
    // Главата се дели на РЕГИОНИ (по абзац), както в четеца на жития.
    //
    // Не е подредба заради подредбата: регионът е единицата, която има свой
    // ключ и оттам реална геометрия в скрола. Без него „на кой пиксел е
    // този ред" няма спрямо какво да се смята — а и буквицата няма откъде
    // да получи втория абзац, който да изтегли до себе си.
    //
    // Маркирането се нанася ПО РЕГИОНИ, с текущо отместване на броя, за да
    // остане номерацията на съвпаденията същата като преди.
    final (beforeHtml, leadingQuote, dropCap, firstP, afterHtml) =
        _splitDropCap(body);
    final regions = computeRegions(beforeHtml, dropCap, firstP, afterHtml);
    _sheetOf.clear(); // пълни се наново от _pageGroups при всяко строене
    if (_regionKeys.length != regions.length) {
      _regionKeys = List.generate(regions.length, (_) => GlobalKey());
      // ⚠ ЗАДЪЛЖИТЕЛНО заедно с ключовете: кеширан widget носи СТАРИЯ ключ,
      // тъй че `_regionKeys[i].currentContext` би бил null и всяко
      // позициониране би отказало МЪЛЧАЛИВО (познатият капан в този проект).
      _regionWidgets.clear();
      _regionSigs.clear();
    }
    final styles = readerStyles(
      fontSize: ReaderFontSize.value,
      palette: palette,
    );
    // Заглавният блок на тома. Класът е на calibre и го има САМО в книгите,
    // затова стои тук, а не в общия reader_styles.dart. Стойностите не са
    // измислени — прочетени са от stylesheet.css вътре в .epub-а:
    // центрирано, с шрифта на заглавията. Без него подзаглавието увисва
    // ляво подравнено под центрираното заглавие.
    styles['.calibre9'] = Style(
      fontFamily: kTitleFamily,
      fontFamilyFallback: kTitleFallback,
      textAlign: TextAlign.center,
      color: palette.ink,
      // Стегнат ред. Заглавието е едро и с обичайното междуредие на четеца
      // двата му реда се разкъсват; в самия том стои 1.2, а инлайн — още
      // по-стегнато (46px при 68px шрифт). Онова инлайн междуредие се маха
      // по-горе, защото flutter_html го чете като множител, тъй че тук е
      // единственото място, където намерението може да се върне.
      lineHeight: const LineHeight(1.05),
      fontSize: FontSize(ReaderFontSize.value + 6),
    );
    // Заглавната страница на тома се разпознава по това, че НЯМА нито един
    // абзац — само заглавен блок. Белегът е структурен, а не „главата е
    // първа": в тома точно два файла са такива (тя и корицата), а всички
    // 550 заглавия делят един и същ клас, тъй че по клас не се различават.
    //
    // Там заглавието е едро и с обичайното междуредие на четеца двата му
    // реда се разкъсват на две отделни надписа.
    // ⚠ Книгите от „Читалня" дишат по-широко: въздух под заглавието на
    // главата, преди първия абзац (указание на потребителя — „всичко
    // изглежда сбито"). Свойство на четеца, тъй че важи за ВСИЧКИ книги
    // оттам, а томовете на „Месецослов" остават както са.
    if (widget.book.assetPath.contains('/chitalnya/') && body.contains('<p')) {
      styles['h3'] = styles['h3']!.copyWith(
        margin: Margins.only(top: 18, bottom: 18),
      );
    }
    if (!body.contains('<p')) {
      styles['h3'] = styles['h3']!.copyWith(
        lineHeight: const LineHeight(0.9),
        // Стегнатият ред слепва и подзаглавието за заглавието — връщаме им
        // въздуха помежду, но само тук: в главите отстоянието заглавие →
        // текст се мери другаде (виж отстоянието под заглавието в четеца).
        margin: Margins.only(top: 18, bottom: 16),
      );
    }

    final fontSize = ReaderFontSize.value;
    final lineHeightPx = fontSize * kReaderLineHeight;

    final children = <Widget>[];
    var matchOffset = 0;
    for (int i = 0; i < regions.length; i++) {
      final r = regions[i];
      if (r.isHtml) {
        // ⚠⚠ РЕГИОН, ЧИЙТО HTML НЕ СЕ Е СМЕНИЛ, НЕ СЕ СТРОИ НАНОВО.
        //
        // Главата тук е ЕДИН sliver (без виртуализация — виж
        // `SliverToBoxAdapter` по-долу), тъй че всеки `setState` караше
        // flutter_html да разпарсва и построи ВСИЧКИТЕ ~360 региона.
        // При търсене това ставаше на всяка заявка, макар че съвпаденията
        // засягат шепа от тях: при „слънце" се мени ЕДИН регион от 360.
        //
        // Подадем ли СЪЩИЯ Widget инстанс, Flutter не пуска rebuild на
        // поддървото му — затова кешът пази готовия widget срещу низа, от
        // който е направен.
        //
        // ⚠ Подписът включва и всичко извън заявката, което мени вида:
        // шрифт, тема, мащаб на буквицата. Пропуснато, регионът щеше да
        // остане със стария си облик след смяна на настройка.
        final d = () {
          var d = _query.isEmpty
              ? r.content
              : highlightHtml(r.content, _query, matchOffset, _currentHit);
              // ⚠ Синият фон на ЦИТАТА се слага НАД маркирането от търсенето,
              // не вместо него: жълтото значи „намерено сега", синьото —
              // „това поиска да видиш". Същото както в четеца на жития.
              // ⚠ ЦЕЛИЯТ обхват, не само първият регион: дотук условието
              // беше `i == _quoteRegion`, тъй че цитат през няколко абзаца
              // светваше само в първия. (03.09.2026.)
          d = _markQuoteHtml(d, i);
          return d;
        }();
        final sig = '$_regionSigPrefix|$d';
        var w = _regionWidgets[i];
        if (w == null || _regionSigs[i] != sig) {
          w = KeyedSubtree(
            key: _regionKeys[i],
            child: Html(
              data: d,
              style: styles,
              extensions: _htmlExtensions,
              onLinkTap: (u, _, _) => _onLinkTap(u),
            ),
          );
          _regionWidgets[i] = w;
          _regionSigs[i] = sig;
        }
        children.add(w);
        matchOffset += _countHits(r.content);
      } else {
        children.add(KeyedSubtree(
          key: _regionKeys[i],
          child: DropCapParagraph(
            key: _dropCapKey,
            dropCap: dropCap,
            // Отварящата кавичка (ако има) пред буквицата — виси вляво от
            // нея, виж drop_cap.dart.
            leadingQuote: leadingQuote,
            // Същата сметка като в четеца на жития: 5,5–10,5 реда височина
            // (според избрания мащаб — виж drop_cap_scale.dart), с
            // корекция за ascender-а на Bukvica.
            dropCapSize:
                lineHeightPx * ReaderDropCapScale.value.linesMultiplier * 0.82,
            offsetScale: ReaderDropCapScale.value.offsetMultiplier,
            lineHeight: lineHeightPx,
            lineFactor: kReaderLineHeight,
            firstParagraph: r.content,
            // Вече се подава: при къс първи абзац следващият се изтегля
            // вдясно от инициала, вместо там да зее празно.
            restParagraphs: r.rest,
            fontSize: fontSize,
            capColor: palette.wine,
            inkColor: palette.ink,
            linkColor: palette.link,
            // Първите редове се рисуват РЪЧНО (Text.rich), не през
            // flutter_html — значи маркирането трябва да им се подаде
            // отделно. Без това намереното в началото оставаше неоцветено.
            searchQuery: _query,
            firstGlobalMatchIndex: matchOffset,
            currentGlobalMatch: _currentHit,
            hitColor: palette.hit,
            hitCurrentColor: palette.hitCurrent,
            // ⚠⚠ И ЦИТАТЪТ — дотук го НЯМАШЕ тук изобщо.
            //
            // Регионът с буквицата се рисува РЪЧНО (`Text.rich`), не през
            // flutter_html, тъй че `wrapQuoteByText` изобщо не го докосва.
            // Търсенето вече се подаваше отделно (виж бележката отгоре), а
            // цитатът — не. Резултат: цитат в НАЧАЛОТО на четивото не се
            // маркираше, а точно там са повечето — човек маркира първите
            // изречения. В четеца на жития това е направено отдавна.
            // (Докладвано и потвърдено от потребителя, 06.09.2026:
            // „по-надолу в текста маркирането работи".)
            quoteText: (i >= _quoteRegion && i <= _quoteRegionEnd)
                ? _quoteText
                : '',
            quoteColor: palette.quoteSpan,
            // ⚠ И МЯСТОТО — инак къс цитат свети във всеки абзац на региона.
            quoteStart: (i >= _quoteRegion && i <= _quoteRegionEnd)
                ? _quoteStart
                : -1,
            onLinkTap: _onLinkTap,
          ),
        ));
        matchOffset += _countHits(r.content) + [for (final p in r.rest) _countHits(p)].fold(0, (a, b) => a + b);
      }
    }
    // В абзаците със син фон (цитатът, изречението, което звучи) —
    // по-тъмното маркиране. Обвивката е винаги (с null — наследеното), за
    // да не се мени дървото при всяко изречение.
    for (int i = 0; i < children.length && i < regions.length; i++) {
      final blue = i >= _quoteRegion && i <= _quoteRegionEnd && _quoteText.isNotEmpty;
      children[i] = DefaultSelectionStyle.merge(
          selectionColor: blue ? palette.quoteSelection : null, child: children[i]);
    }

    // Корицата (`data-cover`, предната и задната в „Разговори…") излиза
    // ИЗВЪН полетата на страницата — от край до край (указание на автора).
    // Затова главата се реже на парчета: обикновените региони — в
    // полетата, корицата — сама. Ключът на съдържанието остава на
    // ВЪНШНАТА обвивка, за да се мери от същия връх.
    bool isCover(int i) =>
        regions[i].isHtml && regions[i].content.contains('data-cover="1"');
    final covers = [for (int i = 0; i < regions.length; i++) if (isCover(i)) i];
    if (covers.isEmpty) {
      return Padding(
        key: _contentKey,
        // Долният отстъп е само дъх след последния ред — мястото на
        // системната лента за жестове вече е отнето от SafeArea (виж build).
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: _pageGroups(regions, children, 0, regions.length),
        ),
      );
    }
    final parts = <Widget>[];
    var from = 0;
    for (final c in [...covers, regions.length]) {
      if (c > from) {
        parts.add(Padding(
          // Над корица, която не е първа (задната), остава въздух — тя
          // идва след текста.
          padding: EdgeInsets.fromLTRB(
              16, from == 0 ? 12 : 0, 16, c == regions.length ? 24 : 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: _pageGroups(regions, children, from, c),
          ),
        ));
      }
      if (c < regions.length) parts.add(children[c]);
      from = c + 1;
    }
    return Column(
      key: _contentKey,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: parts,
    );
  }

  /// Заглавната част на книга от „Читалня" е от няколко ЛИСТА (корица,
  /// заглавие, икона, посвещение), разделени с `<p class="pagebreak">`.
  /// Всеки лист получава поне цял екран и съдържанието му стои в средата —
  /// инак се четат нагъчкани един в друг (указание на автора).
  ///
  /// ⚠ Регионите остават ЕДИН КЪМ ЕДИН със своите widget-и и ключове —
  /// само се увиват в групи, тъй че позиционирането по ключ не се чупи.
  /// Самата граница остава като празен регион (със своя ключ).
  /// Глава без граница минава непроменена.
  List<Widget> _pageGroups(
      List<ReaderRegion> regions, List<Widget> children, int from, int to) {
    bool isBreak(int i) =>
        regions[i].isHtml && regions[i].content.contains('class="pagebreak"');
    if (![for (int i = from; i < to; i++) isBreak(i)].contains(true)) {
      return children.sublist(from, to);
    }
    final mq = MediaQuery.of(context);
    // Видимата височина: без системните ленти и без отстъпа на главата.
    final pageH = mq.size.height - mq.padding.top - mq.padding.bottom - 36;
    // ⚠ В ЛЕГНАЛО листът е по-висок от екрана, тъй че „поне цял екран"
    // не дава въздух и листовете се долепят: адресът на обителта се четеше
    // като надпис над иконата (указание на автора). Затова там границата
    // носи явна празнина; в изправено — нищо, видът там е одобрен.
    final breakGap = mq.size.width > mq.size.height ? 72.0 : 0.0;
    final out = <Widget>[];
    var page = <Widget>[];
    var first = from;
    void flush() {
      if (page.isEmpty) return;
      out.add(ConstrainedBox(
        key: _sheetKeys.putIfAbsent(first, GlobalKey.new),
        constraints: BoxConstraints(minHeight: pageH),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: page,
        ),
      ));
      page = <Widget>[];
    }

    for (int i = from; i < to; i++) {
      if (isBreak(i)) {
        flush();
        first = i + 1;
        out.add(KeyedSubtree(
            key: _regionKeys[i], child: SizedBox(height: breakGap)));
      } else {
        page.add(children[i]);
        _sheetOf[i] = first;
      }
    }
    flush();
    return out;
  }

  /// Привежда разметката на книгата към тази на останалите четива.
  ///
  /// Томовете идват от calibre и пишат абзаците като `<div
  /// class="paragraph">`, а заглавията като `<h1 class="calibre9">` —
  /// проверено: 4372 `<div>` срещу нито един `<p>`. Стиловете ни (и
  /// splitDropCap, който търси абзаци) очакват `<p>` и `<h3>`, тъй че без
  /// това преобразуване книгата излиза със системния шрифт и без буквица.
  ///
  /// Преобразува се ТУК, при показването, а не в самите .epub-и: те са
  /// самостоятелни книги и трябва да се четат и извън приложението.
  ///
  /// Стиловете и шрифтовете на книгата се ИГНОРИРАТ — взима се само
  /// `<body>`. Иначе томът ще изглежда като чуждо тяло вътре в
  /// приложението: той си носи собствен CSS и вградени шрифтове.
  static String _normalize(String raw) {
    var body = RegExp(r'<body[^>]*>(.*)</body>', dotAll: true)
            .firstMatch(raw)
            ?.group(1) ??
        raw;

    // Редът с паметта („Памет на 1 септември") — ПЪРВО, преди общото
    // правило за абзаците. Белегът му е устойчив: цялото съдържание на
    // абзаца е един <span>, без нищо друго. Проверено — 236 от 236 глави.
    //
    // Получава собствен клас по две причини: изписва се в курсив (той е
    // указание, не част от разказа) и — понеже splitDropCap търси ГОЛ
    // `<p>` — буквицата сама прескача до следващия абзац, където ѝ е
    // мястото.
    body = body.replaceAllMapped(
      RegExp(r'<div\s+class="paragraph"[^>]*>\s*<span>(.*?)</span>\s*</div>',
          dotAll: true),
      (m) => '<p class="memorydate">${m.group(1)}</p>',
    );
    // Тропарите и кондаците накрая на житието — ПРЕДИ общото правило, инак
    // те щяха да станат обикновени абзаци и да загубят оформлението си.
    //
    // 04_build_epub.py ги бележи с data-prayer="head|csl|trans" и трите
    // стойности се превеждат едно към едно в класовете, с които стария
    // четец рисува тропарите от дневния изглед (виж _prayersBlocksHtml в
    // reader_screen.dart). Така молитвата изглежда еднакво и на двете
    // места, макар да идва от два съвсем различни източника.
    //
    // Атрибут, а не клас: в .epub-а `class` трябва да си остане точно
    // „paragraph", защото проверките на билд скрипта броят абзаците по него
    // — на техния ред виси буквицата.
    const prayerClass = {
      'head': 'prayerhead',
      'csl': 'csl',
      'trans': 'trans',
    };
    body = body.replaceAllMapped(
      RegExp(
          r'<div\s+class="paragraph"\s+data-prayer="(head|csl|trans)"[^>]*>'
          r'(.*?)</div>',
          dotAll: true),
      (m) => '<p class="${prayerClass[m.group(1)]}">${m.group(2)}</p>',
    );
    // Редът с източника, който конвейерът е сложил САМ (предговорът от
    // прп. Юстин — той няма номер на житие, от който `_chapterHtml` да
    // сглоби своя). Същият клас `.source` като при всички жития, инак PDF-ът
    // го разлива като обикновен абзац и самотното „Източник:" отива вдясно.
    // `<small>` отпада — размерът идва от класа.
    body = body.replaceAllMapped(
      RegExp(r'<div\s+class="paragraph"\s+data-role="source"[^>]*>(.*?)</div>',
          dotAll: true),
      (m) => '<p class="source">'
          '${m.group(1)!.replaceAll(RegExp(r'</?small>'), '')}</p>',
    );
    // Останалите абзаци. Вложени <div> в „paragraph" няма — проверено.
    body = body.replaceAllMapped(
      RegExp(r'<div\s+class="paragraph"[^>]*>(.*?)</div>', dotAll: true),
      (m) => '<p>${m.group(1)}</p>',
    );
    // Заглавието на ЗАГЛАВНАТА СТРАНИЦА — разпознава се и получава свой клас.
    //
    // 04_build_epub.py го пише като <span style="font-size: NNpx;
    // line-height: N;"> с три реда, разделени с <br/>. Тези числа са
    // нагласени по ОБИКНОВЕН четец и там изглеждат точно; flutter_html
    // обаче мери другояче — при 0.62 „на" опира в „СВЕТИИТЕ".
    //
    // Затова инлайн стилът се сваля и се заменя с клас `.booktitle`, чиито
    // стойности живеят в reader_styles.dart. Така .epub-ът остава
    // непокътнат — той е верен за четците, които го отварят отвън — а
    // приложението си има свои числа за същото място.
    body = body.replaceAllMapped(
      // ⚠ Хваща се ЦЕЛИЯТ <h1>, а вътрешното е ЛАКОМО (.*), не пестеливо.
      // Заглавието носи ВЛОЖЕН <span> — онзи, с който .epub-ът повдига „на"
      // за обикновените четци. С пестеливо `.*?` съвпадението спираше на
      // неговия </span>, уловените редове излизаха два вместо три и цялата
      // обработка мълчаливо се пропускаше.
      RegExp(
          r'<h1\b[^>]*>\s*<span style="font-size:\s*\d+px;[^"]*">'
          r'(.*)</span>\s*(?:<br\s*/?>)?\s*</h1>',
          dotAll: true),
      (m) {
        final lines = m
            .group(1)!
            .split(RegExp(r'<br\s*/?>'))
            .map((s) => s.replaceAll(RegExp(r'<[^>]+>'), '').trim())
            .where((s) => s.isNotEmpty)
            .toList();
        // ⚠ САМО за житията. Проверката е по самото заглавие, за да не може
        // намесата да засегне книга, добавена утре: там заглавната страница
        // минава по общия път и остава каквато я е направил конвейерът.
        final whole = lines.join(' ').toLowerCase();
        if (lines.length == 3 && whole.startsWith('жития на светиите')) {
          // Оттук нататък заглавието се рисува от book_title_extension.dart
          // с Column и Text — единственият начин средният ред да се повдигне
          // (виж коментара там кои четири пътя през HTML се провалиха).
          // Остава ВЪТРЕ в <h1>: той се превръща в <h3> малко по-надолу, а
          // правилото за h3 носи `textAlign: center`. Върнеше ли се голият
          // <booktitle>, блокът увисваше вляво.
          return '<h1><booktitle>${lines.join('|')}</booktitle></h1>';
        }
        return m.group(0)!;
      },
    );
    // Заглавието на главата. h3 е стилът за заглавие в reader_styles.dart.
    //
    // Завършващият <br/> вътре в заглавието се маха: calibre го оставя в
    // края на всеки <h1> и той добавя цял празен ред между заглавието и
    // реда с паметта под него.
    body = body.replaceAllMapped(
      RegExp(r'<h1\b([^>]*)>(.*?)</h1>', dotAll: true),
      (m) {
        // Пази се САМО клас `title…` (заглавната на „Разговори…": първият
        // ред „Разговори за" е отделен с въздух, като на корицата). Класът
        // `calibre9` и подобните от томовете отпада, както досега.
        final cls = RegExp(r'class="(title\w*)"').firstMatch(m.group(1)!);
        final open = cls == null ? '<h3>' : '<h3 class="${cls.group(1)}">';
        return '$open${m.group(2)!.replaceAll(RegExp(r'(<br\b[^>]*/?>\s*)+$'), '').trim()}</h3>';
      },
    );
    // Инлайн междуредието на calibre — маха се, но САМО когато е с мерна
    // единица.
    //
    // Не е разкрасяване, а поправка: flutter_html чете `line-height: 46px`
    // като МНОЖИТЕЛ (46 пъти размера на шрифта), не като дължина. Редът
    // става няколко хиляди пиксела висок и текстът пада далеч под екрана —
    // страницата изглежда напълно празна, без никаква грешка в лога.
    // Точно това правеше заглавната страница на всеки том невидима.
    //
    // ⚠ БЕЗРАЗМЕРНИТЕ стойности („line-height: 0.62") ОСТАВАТ. Те и по CSS
    // значат множител, тъй че flutter_html ги чете правилно — и точно с тях
    // 04_build_epub.py задава сгъстяването на заглавната страница. Триеше
    // ли се и то, същите числа даваха различен вид в приложението и в
    // обикновен четец, а те трябва да си приличат.
    body = body.replaceAll(
        RegExp(r'line-height\s*:\s*[\d.]+\s*(px|em|rem|pt|%)\s*;?'), '');
    // Празните котви на calibre (<a id="TOC_…"></a>) само шумят.
    body = body.replaceAll(
        RegExp(r'<a\s+(?![^>]*href)[^>]*>\s*</a>', dotAll: true), '');

    // Препратките към бележки идват като <a …><sup>1690</sup></a>. Обръщаме
    // вложеността на <sup><a …>1690</a></sup>, защото flutter_html рисува
    // връзката като ЕДИН отрязък и не прилага повдигане на вложеното в нея —
    // номерът излизаше наравно с текста и се четеше като част от думата
    // („Траян1679"). Отвън ли е <sup>, правилото за него се хваща.
    body = body.replaceAllMapped(
      RegExp(r'<a\b([^>]*)>\s*<sup\b[^>]*>(.*?)</sup>\s*</a>', dotAll: true),
      (m) => '<sup><a${m.group(1)}>${m.group(2)}</a></sup>',
    );
    return body;
  }

  /// Лентата за търсене — ЕДНАКВА с тази в четеца на жития: същата
  /// височина, същите отстояния, същото поле със заоблен тъмен фон и същите
  /// кръгли бутони. За потребителя двата екрана са един и същи четец.
  /// Лентата в режим ТЪРСЕНЕ — НА МЯСТОТО на обикновената, със същата
  /// височина.
  ///
  /// ⚠⚠ ЕДНО КЪМ ЕДНО С БИБЛИЯТА (`_searchBar` в bible_reader.dart): ✕ за
  /// изход, полето с брояча вътре, ‹ › и зъбното колело — същите копчета,
  /// размери и отстояния. За човека това е една търсачка, срещната на
  /// няколко места; различен вид кара окото да търси наново.
  /// Дотук тук стоеше ВТОРА лента под обикновената (58 точки).
  Widget _searchBar() {
    const fg = Colors.white;
    final stepping = _total > 0;
    final inBook = BookSearchSettings.where == BookSearchWhere.book;
    return Container(
      color: AppColors.toolbar,
      height: kReaderToolbarHeight,
      child: Row(
        children: [
          IconButton(
            icon: const Icon(Icons.close, color: fg),
            tooltip: 'Затвори търсенето',
            onPressed: _toggleSearch,
          ),
          Expanded(
            child: SizedBox(
              height: 38,
              child: TextField(
                controller: _searchCtrl,
                focusNode: _searchFocus,
                style: const TextStyle(color: fg, fontSize: 15),
                textInputAction: TextInputAction.search,
                onChanged: _runSearch,
                onSubmitted: _onSearchSubmit,
                decoration: InputDecoration(
                  isDense: true,
                  hintText: inBook
                      ? 'в цял${_isChitalnya ? "ата книга" : "ия том"} — Enter'
                      : 'търси в четивото',
                  hintStyle: TextStyle(
                      color: fg.withValues(alpha: 0.45), fontSize: 13),
                  contentPadding:
                      const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
                  filled: true,
                  fillColor: Colors.black.withValues(alpha: 0.15),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(8),
                    borderSide: BorderSide.none,
                  ),
                  suffixIcon: _searchFieldSuffix(fg),
                  suffixIconConstraints:
                      const BoxConstraints(minWidth: 0, minHeight: 0),
                ),
              ),
            ),
          ),
          const SizedBox(width: 10),
          RoundIconButton(
            icon: Icons.chevron_left,
            tooltip: 'Предишно съвпадение',
            enabled: stepping,
            size: kReaderBtnSize,
            onTap: () => _stepHit(-1),
          ),
          const SizedBox(width: 14),
          RoundIconButton(
            icon: Icons.chevron_right,
            tooltip: 'Следващо съвпадение',
            enabled: stepping,
            size: kReaderBtnSize,
            onTap: () => _stepHit(1),
          ),
          const SizedBox(width: 8),
          Tooltip(
            message: 'Настройки на търсенето',
            child: InkWell(
              onTap: _openSearchPanel,
              customBorder: const CircleBorder(),
              child: const Padding(
                padding: EdgeInsets.all(6),
                child: Icon(Icons.tune, size: 24, color: fg),
              ),
            ),
          ),
          const SizedBox(width: 2),
        ],
      ),
    );
  }

  /// Десният край на полето — като в Библията: кръгче при търсене в тома,
  /// лупа при празно, брояч с ✕ при писане.
  Widget _searchFieldSuffix(Color fg) {
    if (_bookSearching) {
      return Padding(
        padding: const EdgeInsets.only(right: 12, left: 8),
        child: SizedBox(
          width: 14,
          height: 14,
          child: CircularProgressIndicator(
              strokeWidth: 2, color: fg.withValues(alpha: 0.6)),
        ),
      );
    }
    if (_searchCtrl.text.trim().isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(right: 10, left: 6),
        child: Icon(Icons.search, size: 18, color: fg.withValues(alpha: 0.45)),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(right: 8, left: 6),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            _total > 0 ? '${_currentHit + 1}/$_total' : '0/0',
            style: TextStyle(color: fg.withValues(alpha: 0.7), fontSize: 12),
          ),
          const SizedBox(width: 8),
          InkWell(
            onTap: () {
              _searchCtrl.clear();
              _runSearch('');
              _searchFocus.requestFocus();
            },
            customBorder: const CircleBorder(),
            child:
                Icon(Icons.close, size: 18, color: fg.withValues(alpha: 0.75)),
          ),
        ],
      ),
    );
  }

  /// Копчетата в лентата — едни и същи в двата ѝ вида (sliver и закована).
  ///
  /// Целият ред стои в един `Listener`, за да може подсещането за
  /// съдържанието да спре при докосване КЪДЕТО И ДА Е по лентата, а не само
  /// върху самото копче. Listener-ът не поглъща събитието — копчетата под
  /// него работят както преди.
  List<Widget> _toolbarActions() => [
        _stopsNudge(
          child: Row(mainAxisSize: MainAxisSize.min, children: _toolbarRow()),
        ),
      ];

  /// Обвивка, която спира подсещането при докосване. Ползва се и от двете
  /// страни на лентата — важното е човек да е пипнал ЛЕНТАТА, не точно
  /// копчето за съдържание.
  Widget _stopsNudge({required Widget child}) => Listener(
        behavior: HitTestBehavior.translucent,
        onPointerDown: (_) => _stopNudge(),
        child: child,
      );

  /// Стрелката „назад" и до нея копчето за съдържание.
  ///
  /// Съдържанието стои ОТЛЯВО: така е в четците изобщо, а на широк екран
  /// разликата е осезаема. Затова и не минава през [readerToolbarActions] —
  /// то реди копчетата вдясно.
  ///
  /// ⚠ Копчето е в гнездото на СТРЕЛКАТА (с изрично `leadingWidth`), а не в
  /// това на заглавието. На телефон в изправено положение копчетата вдясно
  /// изяждат 244 от 360 dp и за средното поле остават около 40 — копчето
  /// плюс отстъпа му не се побират в тях и лентата прелива. В гнездото на
  /// стрелката мястото е сигурно, а заглавието получава каквото остане:
  /// легнало то е цялото, изправено се свива до многоточие.
  Widget _toolbarLeading() => _stopsNudge(
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            // ⚠ НЕ `BackButton` — при отваряне ПО ВЪНШЕН ЛИНК стекът е
            // изпразнен (`pushAndRemoveUntil`), а `maybePop` отказва да
            // махне последния маршрут, тъй че копчето просто не вършеше
            // нищо; работеше само системният жест, защото той стига до
            // Android. Виж [readerBackButton]. (03.09.2026.)
            readerBackButton(context),
            const SizedBox(width: _contentsGap),
            readerContentsButton(
              context: context,
              onTap: _showToc,
              nudge: widget.hintContents ? _nudge : null,
            ),
          ],
        ),
      );

  /// Луфтът между стрелката и копчето за съдържание.
  ///
  /// Нагласян е по око: стрелката е по-широка от трите точки в другия край,
  /// тъй че при слепени копчета левият край изглежда по-нагъсто от десния.
  static const double _contentsGap = 8;

  /// Ширината на онова гнездо: стрелката (48), луфтът и кръглото копче (30).
  ///
  /// ⚠ Трябва да ги събира ВСИЧКИТЕ. Веднъж го свих, за да изтегля копчето
  /// наляво — и лентата преля с точно толкова, защото луфтът беше направен с
  /// `Transform.translate`, който мести само рисуването, но не и мястото,
  /// което редът иска при разполагането.
  static const double _leadingWidth = 48 + _contentsGap + 30;

  Widget _toolbarTitle() => Text(
        _current.title,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(fontSize: 15),
      );

  List<Widget> _toolbarRow() => readerToolbarActions(
        context: context,
        onSearch: _toggleSearch,
        searchOpen: _searchOpen,
        onBookmark: _toggleBookmark,
        bookmarked: _isBookmarked,
        // ⚠ Заглавната страница не е четиво — няма какво да се отмята в
        // нея. Посивяването маха и причината за изскачащата подкана при
        // връщане: няма отметка → няма запис → няма подкана. Така не
        // трябва отделно правило, което да я потиска само тук.
        canBookmark: _index > 0,
        onThemeToggle: () =>
            setState(() => ReaderTheme.dark = !ReaderTheme.dark),
        onFontSmaller: () => _bumpFont(-ReaderFontSize.step),
        onFontBigger: () => _bumpFont(ReaderFontSize.step),
        onMore: _showMoreMenu,
      );

  /// Смяната на шрифта премества редовете — ако търсенето е активно,
  /// старите _hitYs (позициите на чертичките/скока до съвпадение) вече
  /// сочат другаде. Докладвано 22.08.2026: смяна на шрифта по средата на
  /// търсене разсинхронизираше обхождането ВЕДНАГА от първата стъпка,
  /// защото тук изобщо липсваше преизчисляване (за разлика от
  /// reader_screen._bump, който поне се опитваше). Тук е по-просто —
  /// главата се строи изцяло наведнъж (без виртуализация), тъй че няма
  /// „регионът още не е построен" усложнение като там.
  void _bumpFont(double d) {
    if (!_toolbarPinned) {
      // ⚠ Заковаваме лентата ПЪРВО, САМА, и изчакваме кадър, преди изобщо
      // да пипаме позицията — докладвано от потребителя 24.08.2026 (и в
      // двата четеца, тук по-осезаемо). Причината: „улавянето" на
      // най-горния ред става ПРЕДИ смяна на шрифта, а „връщането" —
      // СЛЕД нея; ако лентата мине от floating (евентуално скрита в
      // момента) на pinned В СЪЩИЯ преход, улавянето и връщането виждат
      // ДВЕ РАЗЛИЧНИ подредби на скрола. Изчакването на кадър тук
      // гарантира, че закованата лента вече е част от подредбата, която
      // ще вижда и улавянето, и връщането — и двете под ЕДНА И СЪЩА
      // геометрия. Виж същия лек в reader_screen.dart._bump.
      setState(() => _toolbarPinned = true);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _bumpFont(d);
      });
      return;
    }
    // Спира автоматичното отключване на лентата, докато трае целият
    // преход по-долу (вкл. финалния jumpTo) — виж бележката при
    // _toolbarPinBusy. Пуска се пак чак след като позицията е върната.
    _toolbarPinBusy = true;
    // Извън търсене — улавяме най-горния видим ред ПРЕДИ смяна на
    // шрифта (старата геометрия е още достъпна, layout-ът с новия размер
    // минава чак на следващия кадър — същият похват като при завъртане
    // на екрана, виж _restoreAfterRotation). Докладвано 22.08.2026: смяна
    // на шрифта по средата на дълго житие изгубваше читателя — тук
    // изобщо не се пазеше позицията, само чертичките за търсене.
    final searching = _searchOpen && _total > 0;
    final at = searching ? null : _topmostLine();
    setState(() {
      ReaderFontSize.nudge(d);
    });
    if (searching) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        Future.delayed(const Duration(milliseconds: 80), () {
          if (!mounted) return;
          _recomputeHitYs();
          _scrollToHit(_currentHit);
          _toolbarPinBusy = false;
        });
      });
    } else if (at != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        Future.delayed(const Duration(milliseconds: 80), () {
          if (mounted) _jumpToLine(at.$1, at.$2);
          _toolbarPinBusy = false;
        });
      });
    } else {
      _toolbarPinBusy = false;
    }
  }

  /// Скролируемото тяло. [withHeader] решава дали лентата да е вътре в него
  /// (обикновено четене, прибира се при плъзгане) или не (търсене — тогава
  /// тя е закована отвън; виж коментара в build).
  Widget _scrollBody(ReaderPalette palette, String? raw,
      {required bool withHeader}) {
    return ScrollbarTheme(
      data: readerScrollbarTheme(palette),
      child: Scrollbar(
        controller: _scroll,
        // Постоянно видим палец, докато ИМА чертички за гледане — от старта
        // на търсенето с поне едно намерено, до затварянето му. Иначе
        // чертичките стоят, а палецът (референтната точка спрямо тях)
        // избледнява и сравнението е безсмислено.
        thumbVisibility: _searchOpen && _total > 0,
        // Разрешава ВЛАЧЕНЕ на палеца с пръст; без него скролбарът е само
        // показалец. Флагът разширява и зоната за докосване.
        interactive: true,
        // Маркиране/копиране на текст — ОБЩО с четеца на жития (виж
        // reader_screen.buildScrollableBody). Липсваше тук (докладвано
        // 21.08.2026): SelectionArea просто не беше сложена, макар
        // регионите под нея да са същите Html/DropCapParagraph widget-и,
        // които вече раждат селектируеми RenderParagraph-и.
        child: Theme(
          data: Theme.of(context).copyWith(
            textSelectionTheme: TextSelectionThemeData(
              selectionColor: AppColors.sectionTitle.withValues(alpha: 0.35),
              selectionHandleColor: AppColors.sectionTitle,
              cursorColor: AppColors.sectionTitle,
            ),
          ),
          child: QuotableSelectionArea(
            source: QuoteSource.book,
            // ⚠ Адресът на четивото в тома: „път до тома|href на главата".
            // Двете заедно, защото един том носи стотици четива, а href сам
            // по себе си не казва от коя книга е.
            locator: () => '${widget.book.assetPath}|${_current.href}',
            title: _readingTitle,
            blocks: _quoteBlocks,
            dropCapBlock: _dropCapBlockIndex,
            // ⚠ Виж същото място в reader_screen.dart.
            blockKey: (i) =>
                i >= 0 && i < _regionKeys.length ? _regionKeys[i] : null,
            onListen: (spot) => _onAudioTap(from: spot),
            onTapText: _playback == null ? null : _onTapText,
            child: NotificationListener<UserScrollNotification>(
              onNotification: (n) {
                if (n.direction != ScrollDirection.idle) {
                  _follow.userScrolled(playing: _playback?.playing.value ?? false);
                }
                return false;
              },
              child: CustomScrollView(
              controller: _scroll,
              slivers: [
                if (withHeader)
                  SliverAppBar(
                    primary: false,
                    // Заковава се временно след +/- на шрифта — виж
                    // _toolbarPinned.
                    floating: !_toolbarPinned,
                    snap: !_toolbarPinned,
                    pinned: _toolbarPinned,
                    backgroundColor: AppColors.toolbar,
                    toolbarHeight: kReaderToolbarHeight,
                    leading: _toolbarLeading(),
                    leadingWidth: _leadingWidth,
                    titleSpacing: 8,
                    title: _toolbarTitle(),
                    actions: _toolbarActions(),
                  ),
                SliverToBoxAdapter(
                  child: _entering(
                    raw == null
                        ? Padding(
                            padding: const EdgeInsets.all(24),
                            child: Text('Няма ${_current.href}',
                                style: TextStyle(color: palette.dim)))
                        : _chapterBody(raw, palette),
                  ),
                ),
                // ⚠ Празнина, която избутва опашката ПОД прегъвката, но
                // само на заглавната страница. Тя е къса — орнамент,
                // заглавие и месец — тъй че без това опашката се вижда
                // още при отварянето и заглавната никога не стои сама на
                // екрана. SliverFillRemaining допълва точно колкото не
                // достига до дъното на изгледа: при дълга страница
                // добавя нула.
                if (_index == 0)
                  const SliverFillRemaining(
                    hasScrollBody: false,
                    child: SizedBox.shrink(),
                  ),
                // Опашката с навигацията — вътре в скрола, не като
                // постоянна лента: докато се чете, тя не отнема нищо от
                // екрана.
                SliverToBoxAdapter(child: _footer()),
              ],
            ),
            ),
          ),
        ),
      ),
    );
  }

  /// Обвива новото четиво в плъзгане отстрани плюс избледняване.
  ///
  /// ⚠ Отместването е малко (0,12 от ширината), не цял екран: това не е
  /// прелистване на страници, а смяна на четиво — жестът трябва да се
  /// усети, без да изглежда като че ли съдържанието „лети".
  Widget _entering(Widget child) {
    return AnimatedBuilder(
      animation: Listenable.merge([_enter, _veil]),
      builder: (context, inner) {
        final t = Curves.easeOutCubic.transform(_enter.value);
        // Двете фази се умножават: първо _veil свежда старото до нула,
        // после _enter връща новото нагоре. Едно число за двете, тъй че
        // няма как да останат разсинхронизирани.
        final opacity = (1 - _veil.value) * t;
        final dx = (1 - t) * 0.12 * (_enterFromRight ? 1 : -1);
        return Opacity(
          opacity: opacity.clamp(0.0, 1.0),
          child: FractionalTranslation(
            translation: Offset(dx, 0),
            child: inner,
          ),
        );
      },
      child: child,
    );
  }

  /// Опашката под четивото. Две подредби според това къде сме.
  Widget _footer() {
    // Заглавната страница: един изход навътре, с текст според това дали
    // томът е бил отварян.
    if (_index == 0) {
      final resume = _lastRead;
      final target = resume?.chapter ?? 1;
      if (target >= _chapters.length) return const SizedBox.shrink();
      void go() => _goTo(target);
      return ReaderFooter(
        color: ReaderTheme.palette.dim,
        // Копчето със слушалките е при ВСЯКО четиво (гласът на телефона).
        bottomGap: kFooterBottomGapWithFab,
        centerLabel: resume == null
            ? 'към първото четиво'
            : 'продължете от последно отваряното четиво',
        onCenterTap: go,
        right: FooterAction(
          icon: Icons.chevron_right,
          label: '',
          onTap: go,
        ),
      );
    }

    // Житие: назад и напред. ⚠ „Предишно" от ПЪРВОТО житие води към
    // заглавната страница — щом тя е достъпна от съдържанието, няма
    // причина да е недостъпна от навигацията.
    final prevTarget = _adjacentReading(-1);
    // Под бутоните — място колкото да излязат над копчето на звука (то е
    // при всяко четиво — гласът на телефона).
    const gap = kFooterBottomGapWithFab;
    final nextTarget = _adjacentReading(1);
    return ReaderFooter(
      color: ReaderTheme.palette.dim,
      bottomGap: gap,
      left: FooterAction(
        icon: Icons.chevron_left,
        label: 'предишно',
        // На практика винаги намира поне заглавната страница (индекс 0) —
        // резервният ?? 0 е чисто защитен, не се очаква да потрябва.
        onTap: () => _goTo(prevTarget ?? 0),
      ),
      right: nextTarget != null
          ? FooterAction(
              icon: Icons.chevron_right,
              label: 'следващо',
              onTap: () => _goTo(nextTarget),
            )
          : null,
    );
  }

}

/// Едно съвпадение при търсене в съдържанието: кой ред и кои знаци от
/// заглавието му обхваща (в ОРИГИНАЛНИЯ текст, с ударенията — виж fold).
class _TocHit {
  final int row;
  final int start;
  final int end;
  const _TocHit(this.row, this.start, this.end);
}

/// Съдържанието като плъзгащ се панел — малък самостоятелен екран.
///
/// Пази вложеността (дните са заглавия, житията под тях са с отстъп) и носи
/// собствена лента: поле за търсене по заглавие и двойка кръгчета, които са
/// „− / +" за размера, а щом търсенето намери нещо — стрелки за обхождане.
/// Двете употреби спокойно делят едно място: никой не нагласява шрифта,
/// докато търси.
class _TocSheet extends StatefulWidget {
  final List<EpubTocEntry> toc;
  final List<EpubTocEntry> chapters;
  final int current;
  final ReaderPalette palette;

  /// Курсорът застава в полето за търсене още при отварянето, тъй че
  /// клавиатурата излиза сама. Вдига се от лупата на заглавната страница.
  final bool autofocusSearch;

  /// Групите (записите с деца) са СГЪНАТИ и се разгъват с копче отдясно —
  /// виж [EpubBook.collapsibleToc]. Отворена е само групата на маркирания
  /// ред; при търсене се показва всичко.
  final bool collapsible;

  const _TocSheet({
    required this.toc,
    required this.chapters,
    required this.current,
    required this.palette,
    this.autofocusSearch = false,
    this.collapsible = false,
    this.wholeBook = false,
    this.audio,
    this.beforeAudioRemove,
  });

  /// Звукът на книгата — за етикета до всяка глава със звук.
  final AudioBook? audio;

  /// Спира плейъра, ако свири глава, чийто звук ще се изтрие.
  final Future<void> Function(Set<String>)? beforeAudioRemove;

  /// Книга от „Читалня" — само за надписите на разширеното търсене.
  final bool wholeBook;

  @override
  State<_TocSheet> createState() => _TocSheetState();
}

class _TocSheetState extends State<_TocSheet> {
  // Три различни разстояния, не едно. Заглавие на две-три строчки трябва да
  // се чете като ЕДИН блок (сбито междуредие), съседните жития — да се
  // отделят леко, а новият ден — осезаемо повече, защото той е разделителят
  // в списъка. Изравнят ли се трите, изгледът или се разлива, или се слепва.
  static const double _inside = 1.22; // междуредие ВЪТРЕ в едно заглавие
  static const double _gapLife = 4.0; // въздух над и под житие
  static const double _gapDay = 12.0; // въздух над ден
  static const double _padLeft = 16.0;
  static const double _padRight = 16.0;
  static const double _indent = 16.0;

  /// Съдържанието, разгънато в плосък списък: (запис, дълбочина). При
  /// сгъваемо съдържание — само ВИДИМИТЕ редове (виж [_rebuildRows]).
  List<(EpubTocEntry, int)> _rows = const [];

  /// Разгънатите групи (при [_TocSheet.collapsible]).
  final Set<EpubTocEntry> _openGroups = {};

  /// Мястото отдясно за копчето на групата — пази се и при мерене, инак
  /// заглавие на два реда се мери по-широко, отколкото се рисува.
  static const double _toggleW = 40.0;

  bool _isMarked(EpubTocEntry e) =>
      widget.chapters.indexWhere((c) => c.href == e.href && c.anchor == e.anchor) ==
      widget.current;

  void _rebuildRows() {
    final rows = <(EpubTocEntry, int)>[];
    final all = !widget.collapsible || _query.isNotEmpty;
    void walk(List<EpubTocEntry> list, int depth) {
      for (final e in list) {
        rows.add((e, depth));
        if (all || _openGroups.contains(e)) walk(e.children, depth + 1);
      }
    }

    walk(widget.toc, 0);
    _rows = rows;
    _measuredWidth = -1; // редовете са други — меренето е остаряло
  }

  void _toggleGroup(EpubTocEntry e) {
    setState(() {
      if (!_openGroups.remove(e)) _openGroups.add(e);
      _rebuildRows();
    });
  }

  final ScrollController _scroll = ScrollController();
  final TextEditingController _searchCtrl = TextEditingController();

  /// Изгладеният низ за сравнение — без ударения и регистър (виж fold()).
  String _query = '';
  List<_TocHit> _hits = const [];
  int _currentHit = -1;

  /// Горният ръб на всеки ред в пространството на списъка.
  ///
  /// Смята се наново при промяна на ширината или на размера на шрифта.
  /// Нужен е, защото `ListView.builder` не строи невидимите редове —
  /// `Scrollable.ensureVisible` няма за какво да се хване, когато
  /// намереното е на стотния ред.
  List<double> _tops = const [];
  double _measuredWidth = -1;
  double _measuredSize = -1;

  @override
  void initState() {
    super.initState();
    // Отворена е групата, в която е маркираният ред (или самата тя).
    if (widget.collapsible) {
      for (final g in widget.toc) {
        if (_isMarked(g) || g.children.any((c) => c.flattened().any(_isMarked))) {
          _openGroups.add(g);
        }
      }
    }
    _rebuildRows();
    TocFontSize.loadOnce().then((_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    // Последната промяна на размера иначе се губи, ако панелът се затвори
    // преди изтичането на трите секунди покой.
    TocFontSize.flush();
    // Изтритото в режима за избор влиза в сила и когато съдържанието се
    // затвори направо (плъзгане надолу), без ✕.
    _commitPending();
    _scroll.dispose();
    _searchCtrl.dispose();
    super.dispose();
  }

  /// Стилът на един ред. ЕДНО място — по него и се рисува, и се мери.
  TextStyle _styleOf(bool isDay) => TextStyle(
        color: isDay ? AppColors.sectionTitle : widget.palette.ink,
        // Денят стои с една степен по-едро от житията под него — разликата в
        // ръста го прави разделител и без линия.
        fontSize: TocFontSize.value + (isDay ? TocFontSize.dayBonus : 0),
        height: _inside,
        fontWeight: isDay ? FontWeight.w600 : FontWeight.normal,
        // БЕЗ fontFamily — нарочно. Съдържанието е указател, не четиво: стои
        // със системния шрифт на телефона, както дневният и месечният
        // изглед. Charis SIL остава за самия текст на житията.
      );

  /// Пресмята горните ръбове на редовете със същия стил и същата ширина, с
  /// които се и рисуват. Мерещият трябва да е огледален на рисуващия —
  /// затова редовете се рисуват с `RichText`, а не с `Text`: `Text` слива
  /// стила по подразбиране от контекста, а мерещият не го вижда.
  // ── Изборът на глави за изтриване на звука (12.10.2026) ──────────────
  //
  // Като редакцията в списъка с отметки: задържане върху етикета (или
  // „Избери за изтриване" от ⋮) влиза в режима, лентата горе става ✕ /
  // „Избрани: N · MB" / всички / кошче, а етикетите на свалените глави —
  // отметки. `null` — режимът е изключен.
  Set<String>? _selected;

  /// Изтритото в режима, още НЕ изтрито от диска — като в списъка с
  /// отметки, промените влизат в сила при излизане от редакцията, а
  /// дотогава „отмени" ги връща (искане на автора, 12.10.2026). Затова
  /// „Изтрий звука" тук не пита.
  final List<String> _pending = [];
  final List<List<String>> _undo = [];

  bool get _selecting => _selected != null;

  /// Свалените глави, без чакащите за изтриване.
  List<String> get _selectable => [
        for (final p in widget.audio!.downloadedParts())
          if (!_pending.contains(p)) p
      ];

  void _startSelecting([String? part]) =>
      setState(() => _selected = {?part});

  void _stopSelecting() {
    _commitPending();
    setState(() => _selected = null);
  }

  /// Трие наистина. Вика се при излизане от режима и при затваряне на
  /// съдържанието (dispose) — тогава без чакане, затова плейърът се спира
  /// първо.
  void _commitPending() {
    if (_pending.isEmpty) return;
    final parts = [..._pending];
    _pending.clear();
    _undo.clear();
    final a = widget.audio!;
    () async {
      await widget.beforeAudioRemove?.call(parts.toSet());
      await a.removeMany(parts);
    }();
  }

  void _toggleSelected(String part) => setState(() {
        if (!_selected!.remove(part)) _selected!.add(part);
      });

  void _deleteSelected() => setState(() {
        final parts = [for (final p in _selectable) if (_selected!.contains(p)) p];
        if (parts.isEmpty) return;
        _pending.addAll(parts);
        _undo.add(parts);
        _selected = {};
      });

  void _undoLast() => setState(() {
        if (_undo.isEmpty) return;
        final back = _undo.removeLast();
        _pending.removeWhere(back.contains);
        _selected = back.toSet();
      });

  /// Лентата в режима за избор — на мястото на търсенето, в същата височина.
  /// Устроена като лентата на списъка с отметки в редакция: ✕ вляво,
  /// надпис, копчетата вдясно с отстъп 8 от ръба; мъртвото копче е сиво
  /// ([AppColors.textMuted]), не скрито.
  Widget _selectBar(BuildContext context) {
    final fg = AppBarTheme.of(context).foregroundColor ?? Colors.white;
    final a = widget.audio!;
    final all = _selectable;
    final sel = [for (final p in all) if (_selected!.contains(p)) p];
    final everything = sel.length == all.length && all.isNotEmpty;
    return Container(
      color: AppColors.toolbar,
      padding: const EdgeInsets.fromLTRB(4, 0, 8, 2),
      child: SizedBox(
        height: 54,
        child: Row(children: [
          IconButton(
            tooltip: 'Готово',
            icon: Icon(Icons.close, color: fg),
            onPressed: _stopSelecting,
          ),
          // Слушалките отпред казват, че се избира ЗВУКЪТ, а не главите
          // (бележка на автора: голо кошче в съдържанието се чете като
          // „изтрий главата").
          const Icon(Icons.headphones, size: 18, color: AppColors.sectionTitle),
          const SizedBox(width: 6),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(sel.isEmpty ? 'Избери звук' : 'Избрани: ${sel.length}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                        color: fg, fontSize: 16, fontWeight: FontWeight.w500, height: 1.15)),
                if (sel.isNotEmpty)
                  Text(audioSizeLabel(a.bytesOf(sel)),
                      maxLines: 1,
                      style: TextStyle(
                          color: fg.withValues(alpha: 0.7), fontSize: 12.5, height: 1.15)),
              ],
            ),
          ),
          // Цветът е ИЗРИЧЕН и сив без стъпка за връщане — както в
          // списъка с отметки.
          IconButton(
            tooltip: 'Отмени',
            icon: Icon(Icons.undo, color: _undo.isEmpty ? AppColors.textMuted : fg),
            onPressed: _undo.isEmpty ? null : _undoLast,
          ),
          IconButton(
            tooltip: everything ? 'Махни избора' : 'Избери всички',
            icon: Icon(everything ? Icons.deselect : Icons.select_all,
                color: all.isEmpty ? AppColors.textMuted : fg),
            onPressed: all.isEmpty
                ? null
                : () => setState(() => _selected = everything ? {} : all.toSet()),
          ),
          // С НАДПИС, не голо кошче — виж слушалките по-горе.
          TextButton.icon(
            onPressed: sel.isEmpty ? null : _deleteSelected,
            style: TextButton.styleFrom(
              foregroundColor: fg,
              disabledForegroundColor: AppColors.textMuted,
              padding: const EdgeInsets.symmetric(horizontal: 6),
              visualDensity: VisualDensity.compact,
            ),
            icon: const Icon(Icons.headset_off, size: 20),
            label: const Text('Изтрий звука', style: TextStyle(fontSize: 14.5)),
          ),
        ]),
      ),
    );
  }

  /// Отметката на мястото на етикета — само за СВАЛЕНИ глави; несвалените
  /// остават без нищо (няма какво да се трие). Цветовете са от палитрата на
  /// четеца, тъй че се четат и в светла, и в тъмна тема; запълнена е в
  /// синьото на „свалено" ([AppColors.sectionTitle]) — същото като иконката
  /// на сваления етикет.
  Widget? _selectBox(String part) {
    if (!widget.audio!.isDownloaded(part)) return null;
    // Изтрита в режима (още може да се отмени) — угасени слушалки.
    if (_pending.contains(part)) {
      return Padding(
        padding: const EdgeInsets.only(left: 10, top: 2),
        child: Icon(Icons.headset_off, size: 16, color: widget.palette.dim),
      );
    }
    // В рамката на етикета и до слушалките му — изборът се чете като избор
    // на ЗВУКА, а не на главата.
    return Padding(
      padding: const EdgeInsets.only(left: 10, top: 2),
      child: Transform.translate(
        offset: const Offset(0, -2),
        child: Container(
          padding: const EdgeInsets.fromLTRB(7, 1, 2, 1),
          decoration: BoxDecoration(
            color: widget.palette.ink.withValues(alpha: 0.07),
            borderRadius: BorderRadius.circular(5),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            AudioHeadphones(high: widget.audio!.isHigh(part)),
            SizedBox(
              width: 26,
              height: 22,
              child: Checkbox(
                value: _selected!.contains(part),
                onChanged: (_) => _toggleSelected(part),
                materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                visualDensity: const VisualDensity(horizontal: -4, vertical: -4),
                activeColor: AppColors.sectionTitle,
                checkColor: Colors.white,
                side: BorderSide(color: widget.palette.dim, width: 1.5),
              ),
            ),
          ]),
        ),
      ),
    );
  }

  void _measure(double width) {
    if (width == _measuredWidth && TocFontSize.value == _measuredSize) return;
    _measuredWidth = width;
    _measuredSize = TocFontSize.value;

    final tops = List<double>.filled(_rows.length + 1, 0);
    double y = 0;
    for (int i = 0; i < _rows.length; i++) {
      final (entry, depth) = _rows[i];
      final isDay = _isGroup(entry, depth);
      final painter = TextPainter(
        text: TextSpan(text: entry.title, style: _styleOf(isDay)),
        textDirection: TextDirection.ltr,
      )..layout(
          maxWidth: width - (_padLeft + depth * _indent) - _padRight -
              (_hasToggle(entry) ? _toggleW : 0));
      tops[i] = y;
      y += painter.height + (isDay && i > 0 ? _gapDay : _gapLife) + _gapLife;
      painter.dispose();
    }
    tops[_rows.length] = y;
    _tops = tops;

    // Първото измерване е и мигът, в който вече може да се скролне до
    // маркирания ред: дотогава няма позиции, по които да се цели.
    if (!_revealedCurrent) {
      _revealedCurrent = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _revealCurrent();
      });
    }
  }

  /// Скролването до маркираното става ВЕДНЪЖ, при отваряне. Инак всяко
  /// премерване (смяна на размера на шрифта, завъртане) би дърпало списъка
  /// обратно и човек не би могъл да го разгледа.
  bool _revealedCurrent = false;

  // ── Търсенето ───────────────────────────────────────────────────────
  //
  // Живо: от първия въведен знак, наново при всяка промяна. Списъкът НЕ се
  // филтрира — намереното се маркира и се обхожда, точно както в четеца.
  // Така човек вижда къде в тома попада заглавието, а не изваден от
  // подредбата откъслек.

  void _runSearch(String raw) {
    final q = fold(raw.trim()).text;
    // При сгъваемо съдържание търсенето вижда ВСИЧКО — номерата на
    // редовете в намереното трябва да са на редовете, които се рисуват.
    if (widget.collapsible && q.isEmpty != _query.isEmpty) {
      _query = q;
      _rebuildRows();
    }
    final hits = <_TocHit>[];
    if (q.isNotEmpty) {
      for (int i = 0; i < _rows.length; i++) {
        final folded = fold(_rows[i].$1.title);
        int from = 0;
        while (true) {
          final mm = nextFoldedMatch(folded.text, q, from);
          if (mm == null) break;
          final at = mm.$1, len = mm.$2;
          hits.add(_TocHit(
            i,
            folded.origIndex[at],
            folded.origIndex[at + len - 1] + 1,
          ));
          from = at + len;
        }
      }
    }
    setState(() {
      _query = q;
      _hits = hits;
      _currentHit = hits.isEmpty ? -1 : 0;
    });
    if (hits.isNotEmpty) {
      // Геометрията се строи с кадъра — скачаме след него.
      WidgetsBinding.instance.addPostFrameCallback((_) => _revealHit());
    }
  }

  /// Enter: при „в целия том" листът се затваря и връща заявката на
  /// четеца, който пуска търсенето и показва списъка.
  void _submit(String raw) {
    if (BookSearchSettings.where != BookSearchWhere.book) return;
    if (!hasSearchText(fold(raw.trim()).text)) return;
    Navigator.pop(context, raw.trim());
  }

  void _stepHit(int delta) {
    if (_hits.isEmpty) return;
    setState(() {
      _currentHit = (_currentHit + delta) % _hits.length;
      if (_currentHit < 0) _currentHit += _hits.length;
    });
    _revealHit();
  }

  /// Придвижва списъка, за да застане текущото съвпадение в ГОРНАТА част на
  /// видимото.
  ///
  /// Две уговорки, всяка от които е струвала по един неверен изглед:
  ///
  /// • Клавиатурата НЕ смалява изгледа — тя ляга върху него. Мери ли се по
  ///   `viewportDimension`, „видимо" излиза и това, което стои зад нея, и
  ///   намереното редовно се озовава точно под клавиатурата.
  /// • Не всяко натискане мести списъка. Стои ли редът вече в горната
  ///   половина, нищо не мърда — съседните заглавия често са през два реда и
  ///   прескачането при всяко натискане прави обхождането накъсано.
  void _revealHit() {
    if (_currentHit < 0 || _tops.isEmpty || !_scroll.hasClients) return;
    final row = _hits[_currentHit].row;
    final pos = _scroll.position;
    final visible = pos.viewportDimension - MediaQuery.viewInsetsOf(context).bottom;
    if (visible <= 0) return;

    const margin = 28.0; // въздух, за да не опира редът в ръба
    final top = _tops[row];
    final bottom = _tops[row + 1];

    // Удобната зона: от горния ръб до средата на видимото.
    final inBand = top >= pos.pixels + margin &&
        bottom <= pos.pixels + visible * 0.5;
    if (inBand) return;

    // Иначе редът се изкарва на четвърт от височината — достатъчно високо,
    // за да се види и следващото под него, без да е залепен за лентата.
    final target = top - visible * 0.25;
    _scroll.animateTo(
      target.clamp(0.0, pos.maxScrollExtent),
      duration: const Duration(milliseconds: 420),
      curve: Curves.easeInOutCubic,
    );
  }

  /// Изкарва МАРКИРАНИЯ ред (последно четеното житие) на видно място при
  /// отваряне на съдържанието.
  ///
  /// ⚠ Без това маркирането е безполезно в дълъг том: последното четено е
  /// някъде на осемдесетия ред, човек отваря съдържанието, вижда началото
  /// и не разбира, че изобщо има отбелязано място. Скролът го подсеща, а
  /// маркирането после задържа погледа му.
  ///
  /// Ако редът и без това се вижда, нищо не мърда — както при
  /// обхождането на намереното.
  void _revealCurrent() {
    final row = _rows.indexWhere((r) {
      final at = widget.chapters
          .indexWhere((c) => c.href == r.$1.href && c.anchor == r.$1.anchor);
      return at == widget.current;
    });
    if (row <= 0 || _tops.isEmpty || !_scroll.hasClients) return;
    if (row + 1 >= _tops.length) return;

    final pos = _scroll.position;
    final visible = pos.viewportDimension;
    if (visible <= 0) return;
    const margin = 28.0;
    final top = _tops[row];
    final bottom = _tops[row + 1];
    if (top >= pos.pixels + margin && bottom <= pos.pixels + visible * 0.8) {
      return; // вече се вижда
    }
    // ⚠ ВИДИМО плъзгане, не скок. Самото движение е подсещането: то казва
    // „списъкът се премести, защото има отбелязано място". Скочи ли
    // наготово, човек вижда просто едно съдържание, отворено някъде по
    // средата, и маркираният ред не се свързва с нищо.
    //
    // Изчаква панела да изплува (420 ms в _tocSlide) — инак двете
    // движения се засичат и нито едното не се чете.
    Future.delayed(const Duration(milliseconds: 460), () {
      if (!mounted || !_scroll.hasClients) return;
      // ⚠ Отменя се, ако човекът вече е започнал да търси. При лупата на
      // заглавната страница клавиатурата излиза веднага и първият знак
      // може да дойде преди тези 460 ms — тогава обхождането на
      // намереното дърпа списъка на едно място, а това плъзгане на друго.
      // Търсенето печели: то е по-новото желание.
      if (_query.isNotEmpty) return;
      _scroll.animateTo(
        (top - visible * 0.3).clamp(0.0, _scroll.position.maxScrollExtent),
        duration: const Duration(milliseconds: 620),
        curve: Curves.easeInOutCubic,
      );
    });
  }

  /// Изход от търсенето: полето се изчиства, клавиатурата се прибира и
  /// кръгчетата се връщат към размера на шрифта.
  void _clearSearch() {
    _searchCtrl.clear();
    FocusScope.of(context).unfocus();
    setState(() {
      _query = '';
      _hits = const [];
      _currentHit = -1;
      if (widget.collapsible) _rebuildRows();
    });
  }

  /// Ред, оформен като раздел (получер, синьо, повече въздух над него) —
  /// само ГРУПА: запис от първо ниво С ПОДЗАПИСИ (денят в „Месецослов",
  /// дялът у Дебольски). В плоски книги (Златоуст, Оптинските) всеки ред е
  /// на първо ниво и иначе целият списък излизаше като заглавия
  /// (докладвано от потребителя).
  static bool _isGroup(EpubTocEntry e, int depth) =>
      depth == 0 && e.children.isNotEmpty;

  bool _hasToggle(EpubTocEntry e) =>
      widget.collapsible && _query.isEmpty && e.children.isNotEmpty;

  // ── Видът ───────────────────────────────────────────────────────────

  /// Каквото стои в десния край НА САМОТО поле: сивата лупа, докато полето е
  /// празно, и броячът с ✕, щом се пише. Лупата е знак какво е това поле, не
  /// копче — затова отстъпва мястото, щом полето заработи.
  Widget _fieldSuffix(Color fg) {
    if (_query.isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(right: 10, left: 6),
        child: Icon(Icons.search, size: 18, color: fg.withValues(alpha: 0.45)),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(right: 8, left: 6),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            _hits.isEmpty ? '0/0' : '${_currentHit + 1}/${_hits.length}',
            style: TextStyle(color: fg.withValues(alpha: 0.7), fontSize: 12),
          ),
          const SizedBox(width: 8),
          InkWell(
            onTap: _clearSearch,
            customBorder: const CircleBorder(),
            child: Icon(Icons.close,
                size: 18, color: fg.withValues(alpha: 0.75)),
          ),
        ],
      ),
    );
  }

  Widget _bar(BuildContext context) {
    final fg = AppBarTheme.of(context).foregroundColor ?? Colors.white;
    // Двойката кръгчета сменя занятието си, а не вида си: щом има намерено,
    // „− +" стават „‹ ›" на същото място и със същия размер.
    final stepping = _hits.isNotEmpty;
    return Container(
      color: AppColors.toolbar,
      // Отдясно 0 — последно е зъбното колело с отстъпите си (виж там).
      padding: const EdgeInsets.fromLTRB(12, 6, 0, 8),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _searchCtrl,
              // Лупата на заглавната страница отваря панела готов за
              // писане — виж _BookReaderState._toggleSearch.
              autofocus: widget.autofocusSearch,
              style: TextStyle(color: fg, fontSize: 15),
              textInputAction: TextInputAction.search,
              onChanged: _runSearch,
              onSubmitted: _submit,
              decoration: InputDecoration(
                isDense: true,
                hintText: BookSearchSettings.where == BookSearchWhere.book
                    ? 'в цял${widget.wholeBook ? "ата книга" : "ия том"} — Enter'
                    : 'търси заглавие',
                hintStyle:
                    TextStyle(color: fg.withValues(alpha: 0.45), fontSize: 13),
                contentPadding:
                    const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
                filled: true,
                fillColor: Colors.black.withValues(alpha: 0.15),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(8),
                  borderSide: BorderSide.none,
                ),
                suffixIcon: _fieldSuffix(fg),
                suffixIconConstraints:
                    const BoxConstraints(minWidth: 0, minHeight: 0),
              ),
            ),
          ),
          const SizedBox(width: 10),
          RoundIconButton(
            icon: stepping ? Icons.chevron_left : Icons.remove,
            tooltip: stepping ? 'Предишно съвпадение' : 'По-дребен шрифт',
            enabled: stepping || TocFontSize.value > TocFontSize.min,
            onTap: () => stepping
                ? _stepHit(-1)
                : setState(() => TocFontSize.nudge(-TocFontSize.step)),
            size: kReaderBtnSize,
          ),
          const SizedBox(width: 18),
          RoundIconButton(
            icon: stepping ? Icons.chevron_right : Icons.add,
            tooltip: stepping ? 'Следващо съвпадение' : 'По-едър шрифт',
            enabled: stepping || TocFontSize.value < TocFontSize.max,
            onTap: () => stepping
                ? _stepHit(1)
                : setState(() => TocFontSize.nudge(TocFontSize.step)),
            size: kReaderBtnSize,
          ),
          // Зъбното колело — ЕДНО КЪМ ЕДНО с указателя на Библията: 10 до
          // двойката, иконка 24 в кутия с по 6 отстъп, 2 до ръба.
          const SizedBox(width: 10),
          Tooltip(
            message: 'Настройки на търсенето',
            child: InkWell(
              onTap: () =>
                  showBookSearchPanel(context, wholeBook: widget.wholeBook)
                      .then((_) => mounted ? setState(() {}) : null),
              customBorder: const CircleBorder(),
              child: Padding(
                padding: const EdgeInsets.all(6),
                child: Icon(Icons.tune, size: 24, color: fg),
              ),
            ),
          ),
          const SizedBox(width: 2),
        ],
      ),
    );
  }

  /// Заглавието на реда, с маркирани съвпадения.
  InlineSpan _spanFor(int i) {
    final (entry, depth) = _rows[i];
    final base = _styleOf(_isGroup(entry, depth));
    if (_query.isEmpty) return TextSpan(text: entry.title, style: base);

    final parts = <InlineSpan>[];
    int at = 0;
    for (int h = 0; h < _hits.length; h++) {
      final hit = _hits[h];
      if (hit.row != i) continue;
      if (hit.start > at) {
        parts.add(TextSpan(text: entry.title.substring(at, hit.start)));
      }
      parts.add(TextSpan(
        text: entry.title.substring(hit.start, hit.end),
        style: TextStyle(
          backgroundColor: h == _currentHit
              ? widget.palette.hitCurrent
              : widget.palette.hit,
        ),
      ));
      at = hit.end;
    }
    if (at < entry.title.length) {
      parts.add(TextSpan(text: entry.title.substring(at)));
    }
    return TextSpan(children: parts, style: base);
  }

  Widget _row(int i) {
    final (entry, depth) = _rows[i];
    final at = widget.chapters.indexWhere(
        (c) => c.href == entry.href && c.anchor == entry.anchor);
    final isCurrent = at == widget.current;
    final isDay = _isGroup(entry, depth);
    final part = AudioBook.partOf(entry.href);
    final VoidCallback? tap = _selecting
        ? (part != null &&
                (widget.audio?.isDownloaded(part) ?? false) &&
                !_pending.contains(part)
            ? () => _toggleSelected(part)
            : null)
        : at < 0
            ? null
            : () => Navigator.of(context).pop(at);
    return InkWell(
      onTap: tap,
      child: Container(
        color: isCurrent ? widget.palette.here : null,
        padding: EdgeInsets.fromLTRB(
          _padLeft + depth * _indent,
          // Първият ред няма какво да отделя от предходния.
          isDay && i > 0 ? _gapDay : _gapLife,
          _padRight,
          _gapLife,
        ),
        child: _hasToggle(entry)
            ? Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(child: RichText(text: _spanFor(i))),
                ?_audioChip(entry, at),
                // Тапът по ЗАГЛАВИЕТО отваря четивото, а по стрелката —
                // само разгъва групата.
                SizedBox(
                  width: _toggleW,
                  child: InkWell(
                    onTap: () => _toggleGroup(entry),
                    customBorder: const CircleBorder(),
                    child: Icon(
                      _openGroups.contains(entry)
                          ? Icons.expand_less
                          : Icons.expand_more,
                      color: AppColors.sectionTitle,
                    ),
                  ),
                ),
              ])
            : switch (_audioChip(entry, at)) {
                final chip? => Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [Expanded(child: RichText(text: _spanFor(i))), chip]),
                null => RichText(text: _spanFor(i)),
              },
      ),
    );
  }

  /// Етикетът със звука вдясно от главата — тих, като този с езиците в
  /// молитвослова. Свалено — тапът отваря главата и я пуска; несвалено —
  /// пита (колко MB, безплатно) и сваля на място, без да затваря списъка.
  Widget? _audioChip(EpubTocEntry entry, int at) {
    final a = widget.audio;
    final part = AudioBook.partOf(entry.href);
    if (a == null || part == null || at < 0 || !a.has(part)) return null;
    if (_selecting) return _selectBox(part);
    return Padding(
      padding: const EdgeInsets.only(left: 10),
      child: Transform.translate(
        offset: const Offset(0, -2),
        child: AudioChip(
          book: a,
          part: part,
          ink: widget.palette.ink,
          title: entry.title,
          onTap: () async {
            if (a.isDownloaded(part)) {
              Navigator.of(context).pop(_ListenAt(at));
            } else {
              await downloadAudioWithPrompt(context, a, part, title: entry.title);
            }
          },
          // Задържането вече НЕ пита за една глава, а влиза в избора —
          // с тази глава отметната (12.10.2026).
          onLongPress: () => _startSelecting(part),
        ),
      ),
    ).withDownloadAll(at == 0 ? a : null,
        ink: widget.palette.ink,
        onSelect: _startSelecting,
        beforeRemove: widget.beforeAudioRemove);
  }

  @override
  Widget build(BuildContext context) {
    // В режима за избор системното „назад" само излиза от него — като в
    // списъка с отметки, — а не затваря съдържанието.
    return PopScope(
      canPop: !_selecting,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _stopSelecting();
      },
      child: _body(context),
    );
  }

  Widget _body(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Дръжката и лентата са ЕДИН блок в цвета на инструментите.
        //
        // Иначе при светла тема отгоре стои кремава ивица, под нея тъмна
        // лента, а после пак кремаво — изгледът се насича на пояси. Ъглите
        // повтарят тези на панела (28), инак в двата горни края наднича
        // кремавото под тях.
        Container(
          decoration: const BoxDecoration(
            color: AppColors.toolbar,
            borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                margin: const EdgeInsets.symmetric(vertical: 10),
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  // Светла на тъмното — една и съща в двете теми, защото и
                  // подложката ѝ е една и съща.
                  color: Colors.white.withValues(alpha: 0.32),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              _selecting ? _selectBar(context) : _bar(context),
            ],
          ),
        ),
        Flexible(
          child: LayoutBuilder(
            builder: (context, constraints) {
              _measure(constraints.maxWidth);
              final height =
                  constraints.maxHeight.isFinite ? constraints.maxHeight : 600.0;
              return ListView.builder(
                controller: _scroll,
                // Опашка празно място под последното заглавие. Тя не е
                // украса: без нея краят на списъка не може да се вдигне до
                // горната част на изгледа и последните няколко съвпадения
                // при обхождане увисват долу. Плюс мястото на клавиатурата,
                // която покрива последните редове тъкмо при търсене.
                padding: EdgeInsets.only(
                  bottom: MediaQuery.viewInsetsOf(context).bottom +
                      height * 0.55,
                ),
                itemCount: _rows.length,
                itemBuilder: (context, i) => _row(i),
              );
            },
          ),
        ),
      ],
    );
  }
}

/// Бележка под линия — изскачащ панел, не цял екран.
///
/// В един том има стотици бележки; ако всяка отваряше страница, четенето
/// щеше да се накъсва. Панелът се плъзга обратно с един жест и оставя
/// читателя точно там, където е бил.
class _NoteSheet extends StatelessWidget {
  final String html;
  final ReaderPalette palette;
  final List<HtmlExtension> extensions;
  final void Function(String url) onLinkTap;

  const _NoteSheet(
      {required this.html,
      required this.palette,
      required this.extensions,
      required this.onLinkTap});

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          margin: const EdgeInsets.symmetric(vertical: 10),
          width: 40,
          height: 4,
          decoration: BoxDecoration(
            color: palette.dim,
            borderRadius: BorderRadius.circular(2),
          ),
        ),
        Flexible(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 28),
            // ⚠ И маркирането — бележката е текст като всеки друг и човек
            // иска да копира адрес или име от нея. Цветовете са тези на
            // четеца, за да изглежда селекцията еднакво.
            child: Theme(
              data: Theme.of(context).copyWith(
                textSelectionTheme: TextSelectionThemeData(
                  selectionColor: AppColors.sectionTitle.withValues(alpha: 0.35),
                  selectionHandleColor: AppColors.sectionTitle,
                ),
              ),
              child: SelectionArea(
            child: Html(
              data: html,
              extensions: extensions,
              onLinkTap: (u, _, _) {
                if (u != null) onLinkTap(u);
              },
              // Бележката е пояснение, не част от разказа: една степен
              // по-дребна и в курсив, за да се различава от текста, от
              // който току-що е дошъл читателят.
              style: () {
                final size = ReaderFontSize.value - ReaderFontSize.step;
                final s = readerStyles(fontSize: size, palette: palette);
                s['p'] = s['p']!.copyWith(fontStyle: FontStyle.italic);
                return s;
              }(),
            ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

/// (заглавие, ден) за отметката. ⚠ Отворен ли е САМИЯТ ДЕН („Памет на 20
/// октомври"), а първото му житие е същият файл — отметката е на житието:
/// иначе в списъка стоеше денят без светията (автора, 03.11.2026).
(String, String) epubEntryTitles(EpubBook book, String href, String title) {
  for (final day in book.toc) {
    if (day.title == title &&
        day.children.isNotEmpty &&
        day.children.first.href == href) {
      return (day.children.first.title, day.title);
    }
  }
  return (title, '');
}
