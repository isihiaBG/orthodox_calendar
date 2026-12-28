import 'dart:async';
import 'audio_manage_screen.dart';
import 'audiobook.dart';
import 'package:flutter/material.dart';

import 'test_mode.dart';
import 'style_dates.dart';
import 'database_helper.dart';
import 'db_platform.dart';
import 'app_theme.dart';
import 'quote_incoming.dart';
import 'saint_expandable_tile.dart' show lookupBySlug;
import 'app_settings.dart';
import 'open_day.dart';
import 'calendar_style_picker.dart';
import 'settings_screen.dart';
import 'app_drawer.dart';
import 'app_update.dart';
import 'update_download_overlay.dart';
import 'bookmarks.dart';
import 'bookmarks_all.dart';
import 'quotes_list.dart';
import 'reader_more_menu.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'search_screen.dart';
import 'welcome_screen.dart';
import 'day_screen.dart';
import 'day_reference_sheet.dart' show pickCalendarDate;
import 'date_picker_jul/julian.dart' show JulDigits;
import 'month_screen.dart';

void main() async {
  // Настройките се четат ПРЕДИ първия кадър: DatabaseHelper избира базата
  // (стар/нов стил) по AppSettings.isOldStyle, така че стойността трябва
  // да е налична още преди приложението да е тръгнало — иначе стартира с
  // подразбирането и после би се наложило да превключва базата.
  WidgetsFlutterBinding.ensureInitialized();
  // ⚠ ПРЕДИ всяко отваряне на база — в браузъра подменя фабриката на sqflite.
  initDatabasePlatform();
  await AppSettings.load();
  // Тестовият режим (lib/test_mode.dart) — без чакане; менюто при маркиране
  // го пита по-късно.
  unawaited(TestMode.loadOnce());
  unawaited(VoiceSetting.loadOnce());
  unawaited(AudioAutoNext.loadOnce());
  unawaited(VoiceBibleRefs.loadOnce());
  unawaited(VoiceTroparia.loadOnce());
  unawaited(JulDigits.load());
  // ⚠ ПРЕДИ runApp: „назад" първо свива прозореца на свалянето, а не
  // затваря екрана под него (наблюдателите се питат по реда на записване).
  AppUpdate.installBackHandler();
  runApp(const OrthodoxCalendarApp());
}

class OrthodoxCalendarApp extends StatefulWidget {
  const OrthodoxCalendarApp({super.key});

  /// ⚠ Ключ, а не BuildContext: входящ линк към цитат може да дойде когато си
  /// иска — включително докато приложението е на заден план — а контекст,
  /// уловен при пускането, отдавна е разрушен. Виж [IncomingQuoteLinks].
  ///
  /// Статичен, защото го ползва и главният екран, за да отвори чакащия линк
  /// след първия кадър.
  static final navigatorKey = GlobalKey<NavigatorState>();

  @override
  State<OrthodoxCalendarApp> createState() => _OrthodoxCalendarAppState();
}

class _OrthodoxCalendarAppState extends State<OrthodoxCalendarApp> {


  @override
  void initState() {
    super.initState();
    AppUpdate.navigatorKey = OrthodoxCalendarApp.navigatorKey;
    IncomingQuoteLinks.start(
      navigatorKey: OrthodoxCalendarApp.navigatorKey,
      lookup: lookupBySlug,
    );
  }

  @override
  void dispose() {
    IncomingQuoteLinks.stop();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      navigatorKey: OrthodoxCalendarApp.navigatorKey,
      title: 'Православен Календар',
      debugShowCheckedModeBanner: false,
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: const [
        Locale('bg', 'BG'),
        Locale('en', 'US'),
      ],
      locale: const Locale('bg', 'BG'),
			theme: ThemeData(
			  useMaterial3: true,
			  scaffoldBackgroundColor: AppColors.background,
			  colorScheme: const ColorScheme.dark(
          primary: AppColors.sectionTitle,
        ),
        progressIndicatorTheme: ProgressIndicatorThemeData(
          color:   AppColors.sectionTitle,
        ),
        visualDensity: VisualDensity.compact ,
        textButtonTheme: TextButtonThemeData(
          style: TextButton.styleFrom(
            textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
          ),
        ),
			  iconButtonTheme: IconButtonThemeData(
				style: ButtonStyle(
				  padding: WidgetStateProperty.all(
					  const EdgeInsets.symmetric(horizontal: 2)),
				  minimumSize: WidgetStateProperty.all(const Size(36, 36)),
				),
			  ),
			),
      home: const CalendarPageView(),
      // Свалянето на новата версия — над ВСИЧКИ екрани (кръгчето под ☰).
      builder: (context, child) => Stack(children: [
        ?child,
        const Positioned.fill(child: UpdateDownloadOverlay()),
      ]),
    );
  }
}

class CalendarPageView extends StatefulWidget {
  const CalendarPageView({super.key});

  @override
  State<CalendarPageView> createState() => _CalendarPageViewState();
}

class _CalendarPageViewState extends State<CalendarPageView> {
  // _startDate и _totalDays НЕ са вече final константи — стартират с
  // точни временни граници (изчислени синхронно, мигновено), а после
  // тихо се коригират в background с реалните граници от базата
  // (DatabaseHelper.dataMinDate/dataMaxDate), без потребителят да забележи.
  late DateTime _startDate;
  late int _totalDays;
  late PageController _pageController;
  late int _currentPage;
  late DateTime _currentDate;
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  bool _isMonthView = false;

  /// Прозорчето „Има нова версия" (app_update.dart) — горе, над деня.
  bool _updateBanner = false;
  final GlobalKey<MonthScreenState> _monthScreenKey = GlobalKey<MonthScreenState>();
  //int _settingsVersion = 0; //ползвах я в опит да обновява екрана при промяна, но намерих по-добро решение

  @override
  void initState() {
    // Връзка „day://…" в четиво отваря календара на този ден (open_day.dart).
    openCalendarAtDate = (d) => _navigateToDate(d, flash: true);
    super.initState();
    // ⚠ Логото в менюто се зарежда предварително: иначе при първо отваряне
    // на менюто то изникваше със закъснение, а в браузъра — след секунди.
    // (Забелязано при проверката на уеб версията, 30.09.2026.)
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        precacheImage(const AssetImage('assets/icon_drawer.png'), context);
      }
      // Проверката за актуализация — веднъж на ден, мълчаливо при неуспех.
      // ⚠ Малко след старта: първо се показва денят, мрежата е второстепенна.
      Future.delayed(const Duration(milliseconds: 1500), () {
        AppUpdate.start((_) {
          if (mounted) setState(() => _updateBanner = true);
        });
      });
    });
    final today = DateTime.now();

    // Точни временни граници за мигновен старт, преди реалните данни
    // от базата да са известни: 1 януари [текуща година] минус 14 дни,
    // до 31 декември [текуща година] плюс 14 дни. 14-дневният буфер
    // съответства точно на изместването стар/нов стил (13-14 дни),
    // покривайки коректно и преходния период около Нова година.
    final currentYear = today.year;
    _startDate = DateTime.utc(currentYear, 1, 1).subtract(const Duration(days: 14));
    final tempEnd = DateTime.utc(currentYear, 12, 31).add(const Duration(days: 14));
    _totalDays = tempEnd.difference(_startDate).inDays + 1;

    _currentPage = DateTime.utc(today.year, today.month, today.day)
        .difference(DateTime.utc(_startDate.year, _startDate.month, _startDate.day))
        .inDays;
    _currentDate = _dateForPage(_currentPage);
    _pageController = PageController(initialPage: _currentPage);

    // Background — зарежда реалната база (бързо, тъй като вече е на
    // диска от предишно стартиране) и заменя временните граници с
    // точните MIN/MAX от calendar_days, тихо, без потребителят да
    // забележи (освен ако точно в този миг се опита да превърти
    // отвъд временната граница — много рядък случай).
    // print('today: ${DateTime.now()}');
    // print('_startDate: $_startDate');
    // print('_currentPage: $_currentPage');
    // print('_currentDate: $_currentDate');


    _refineDateBoundsFromDatabase();

    // Менюто вече е общо за всички екрани (виж app_drawer.dart) и може да
    // бъде отворено и от вторичен екран. Реакцията при промяна на
    // настройките обаче живее ТУК (нуждае се от състоянието на календара —
    // страници, контролер), затова я регистрираме като hook.
    appSettingsChangedHook = _onSettingsChanged;
    // Вика се от settings_screen.dart ПРЕДИ да смени isOldStyle — за да
    // запомним кой ден потребителят гледа в момента (виж
    // AppSettings.captureMonthMiddleDate).
    AppSettings.captureMonthMiddleDate =
        () => _isMonthView ? _monthScreenKey.currentState?.getMiddleDate() : null;

    // Посрещането — изборът на стил. Показва се СЛЕД първия кадър, а не
    // вместо календара: така екранът отдолу вече е построен и при затваряне
    // не се вижда как се сглобява. Ако човек смени стила там, връщаме се
    // през същия път, по който минава и смяната от настройките.
    // ⚠ ВХОДЯЩ ЛИНК ИМА ПРЕВЕС НАД ПОСРЕЩАНЕТО. Човек, дошъл по споделен
    // цитат, е тръгнал да види конкретно място в конкретно четиво — изборът
    // на календар там е спънка, а не услуга. (Искане на потребителя,
    // 03.09.2026.) Настройката не се губи: посрещането ще се появи при
    // следващото обикновено пускане.
    // ⚠ ЧАКА СЕ ПРОВЕРКАТА ЗА ЛИНК, преди каквото и да е решение.
    // `getInitialLink` е асинхронен; питано веднага, `hasPending` още е false
    // и посрещането се показва, а линкът пристига подире му.
    IncomingQuoteLinks.ready.future.then((_) {
      if (!mounted) return;
      if (IncomingQuoteLinks.hasPending) {
        // ⚠ Чака се и КАДЪР: дотук базата още се копира от assets и четецът
        // оставаше на безкраен спинър.
        WidgetsBinding.instance.addPostFrameCallback((_) {
          IncomingQuoteLinks.openPending(
            navigatorKey: OrthodoxCalendarApp.navigatorKey,
            lookup: lookupBySlug,
          );
        });
      } else if (AppSettings.showWelcome) {
        WidgetsBinding.instance.addPostFrameCallback((_) => _showWelcome());
      }
    });
  }

  Future<void> _showWelcome() async {
    if (!mounted) return;
    final before = (AppSettings.isOldStyle, AppSettings.oldStyleFirst);
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => const WelcomeScreen(),
      fullscreenDialog: true,
    ));
    if (!mounted) return;
    final after = (AppSettings.isOldStyle, AppSettings.oldStyleFirst);
    // Само при РЕАЛНА промяна: иначе календарът би се презареждал всеки
    // път, когато човек просто е потвърдил това, което вече е избрано.
    if (before != after) _onSettingsChanged(true);
  }

  Future<void> _refineDateBoundsFromDatabase() async {
    await DatabaseHelper.database; // гарантира, че границите са изчислени
    final minDate = DatabaseHelper.dataMinDate;
    final maxDate = DatabaseHelper.dataMaxDate;
    
    if (minDate == null || maxDate == null) return;
    
    final newStart = DateTime.utc(minDate.year, minDate.month, minDate.day);
    final newEnd = DateTime.utc(maxDate.year, maxDate.month, maxDate.day);
    final newTotalDays = newEnd.difference(newStart).inDays + 1;
    
    // Ако границите вече съвпадат — нищо за правене.
    if (newStart == _startDate && newTotalDays == _totalDays) return;

    // Запазваме потребителя визуално на същия ден, само индексите
    // се преизчисляват спрямо новата (по-точна) начална точка.
    final dateBeforeUpdate = _currentDate;
    final wasMonthView = _isMonthView;

    setState(() {
      _startDate = newStart;
      _totalDays = newTotalDays;
    });

    

    if (!wasMonthView) {
      final newPage = DateTime.utc(
              dateBeforeUpdate.year, dateBeforeUpdate.month, dateBeforeUpdate.day)
          .difference(_startDate)
          .inDays
          .clamp(0, _totalDays - 1);
      // Пресъздаваме контролера тихо, без анимация, на същата дата.
      _pageController.dispose();
      _pageController = PageController(initialPage: newPage);
      setState(() => _currentPage = newPage);
      // print('refineBounds: newStart=$newStart, dateBeforeUpdate=$dateBeforeUpdate, newPage=$newPage');
    }
  }

  @override
  void dispose() {
    if (openCalendarAtDate != null) openCalendarAtDate = null;
    _pageController.dispose();
    super.dispose();
  }

  DateTime _dateForPage(int page) {
    final d = _startDate.add(Duration(days: page));
    return DateTime(d.year, d.month, d.day);
  }

  int _pageForDate(DateTime date) {
    return DateTime.utc(date.year, date.month, date.day)
        .difference(DateTime.utc(_startDate.year, _startDate.month, _startDate.day))
        .inDays;
  }

  // Изчислява целевата страница при смяна на стила
  // При смяна стар→нов: +13 дни; нов→стар: -13 дни
  // При смяна само на oldStyleFirst: без промяна
  void _onSettingsChanged(bool styleChanged, [DateTime? capturedMiddleDate]) {
    if (styleChanged) {
			final date = _dateForPage(AppSettings.currentPage);
      int targetPage;
      if (AppSettings.isOldStyle) {
        // Преминахме КЪМ стар стил → -13 дни
        targetPage = _pageForDate(toChurchDate(date));
      } else {
        // Преминахме КЪМ нов стил → +13 дни
        targetPage = _pageForDate(toCivilDate(date));
      }
      targetPage = targetPage.clamp(0, _totalDays - 1);
      setState(() {});
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _pageController.jumpToPage(_currentPage);
      });
      // Презареждаме месечния изглед с новата база — без да губим
      // скрол позицията и без премигване (старите данни се виждат
      // докато новите се заредят в кеша). Ако имаме уловен "среден ден"
      // (значи бяхме в месечен изглед) — изчакваме презареждането да
      // приключи, после навигираме+флашваме точно до него и синхронизираме
      // _currentDate, за да отвори точно този ден при преминаване към
      // дневен изглед. Без уловен ден просто презареждаме — потребителят
      // не е в месечен изглед в момента.
      if (capturedMiddleDate != null) {
        _monthScreenKey.currentState?.refreshAfterSettingsChange().then((_) {
          if (!mounted) return;
          setState(() => _currentDate = capturedMiddleDate);
          _monthScreenKey.currentState?.navigateToDate(capturedMiddleDate, flash: true);
        });
      } else {
        _monthScreenKey.currentState?.refreshAfterSettingsChange();
      }
      // Преизчисляваме границите за новата база (стар/нов стил могат
      // да имат различен реален обхват от данни).
      _refineDateBoundsFromDatabase();
    } else {
      // Смяна на oldStyleFirst — средният ден е УЛОВЕН ОТВЪН (в
      // settings_screen.dart), ПРЕДИ мутацията. Тук НЕ бива да викаме
      // getMiddleDate() наново — AppSettings.oldStyleFirst вече е новата
      // стойност, а текущо показаните редове са построени/тълкувани при
      // старата; повторно улавяне СЕГА би конвертирало през грешната
      // настройка и би дало двойно изместена (грешна) дата.
      if (_isMonthView && capturedMiddleDate != null) {
        setState(() => _currentDate = capturedMiddleDate);
        WidgetsBinding.instance.addPostFrameCallback((_) {
          _monthScreenKey.currentState?.navigateToDate(capturedMiddleDate, flash: true);
        });
      } else {
        setState(() {});
      }
    }
  }


  // Флаг за пропускане на първото onPageChanged след превключване от месечен към дневен изглед
  bool _skipNextPageChange = false;

  // Централизирана навигация до дата — работи и в дневен и в месечен изглед
  // Обновява _currentDate при всяка навигация
  void _navigateToDate(DateTime date, {bool flash = true}) {
    setState(() => _currentDate = date);
    if (_isMonthView) {
      _monthScreenKey.currentState?.navigateToDate(date, flash: flash);
    } else {
      final page = DateTime.utc(date.year, date.month, date.day)
          .difference(DateTime.utc(_startDate.year, _startDate.month, _startDate.day))
          .inDays;
      _pageController.animateToPage(
        page.clamp(0, _totalDays - 1),
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  void _showSearch(BuildContext context) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      // Без това панелът има право да влезе ПОД системната лента и при много
      // резултати полето за въвеждане се качва върху часовника и батерията.
      // Сметка отвътре (в SearchBottomSheet) не стига: isScrollControlled му
      // дава цялата височина на екрана, тъй че ограничението трябва да дойде
      // оттук, от самото отваряне.
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (_) => SearchBottomSheet(
        onDateSelected: (date) {
          // Навигираме до избраната дата и обновяваме _currentDate
          _navigateToDate(DateTime(date.year, date.month, date.day));
        },
      ),
    );
  }

  /// Менюто зад трите точки в календара — ОБЩОТО на четците, само с
  /// трите точки, които имат смисъл тук.
  Future<void> _showMainMenu() async {
    final appDot = AppUpdate.available.value != null ? kUpdateRed : null;
    // ⚠ В менюто точката стои, докато има остаряло (audioOutdated), не само
    // невидяното: менюто не е пред очите постоянно, а напомня къде е
    // обновлението. На ⋮ (главния екран) — само невидяното (автора, 24.12.2026).
    final audioDot = AppUpdate.audioOutdated.value > 0 ? kUpdateOrange : null;
    final choice = await showReaderMoreMenu(context, items: [
      ReaderMenuItem(
        icon: withUpdateDot(kReaderSettingsMenuItem.icon, appDot),
        label: kReaderSettingsMenuItem.label,
        value: kReaderSettingsMenuItem.value,
      ),
      kBookmarksMenuItem,
      kQuotesMenuItem,
      // Звукът (13.10.2026, искане на автора) — проверка и управление.
      const ReaderMenuItem(
        icon: Icon(Icons.cloud_sync_outlined, size: 24, color: AppColors.textSecondary),
        label: 'Провери за звук',
        value: 'audio_check',
      ),
      ReaderMenuItem(
        icon: withUpdateDot(
            const Icon(Icons.headphones_outlined, size: 24, color: AppColors.textSecondary),
            audioDot),
        label: 'Звук — свалени и налични',
        value: 'audio_manage',
      ),
    ]);
    if (!mounted || choice == null) return;
    if (choice == 'audio_check') {
      final messenger = ScaffoldMessenger.of(context);
      final err = await AudioRegistry.check();
      final msg = err ?? await audioSummary();
      messenger.showSnackBar(SnackBar(content: Text(msg)));
      return;
    }
    if (choice == 'audio_manage') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AudioManageScreen()));
      return;
    }
    if (choice == kReaderSettingsMenuItem.value) {
      _scaffoldKey.currentState?.openEndDrawer();
    } else if (choice == kBookmarksMenuItem.value) {
      Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => BookmarksListScreen(
          load: () => allBookmarkEntries(lookupBySlug),
        ),
      ));
    } else if (choice == kQuotesMenuItem.value) {
      openQuotesList(context, lookupBySlug);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      key: _scaffoldKey,
      drawer: const AppDrawer(),
      onEndDrawerChanged: (isOpen) {
        if (!isOpen) {
          // Флъш ПРЕДИ saveNow — ако графичният избор на стил чака
          // отлагането си (виж CalendarStylePicker), затварянето не бива
          // да го остави да увисне цяла секунда след като панелът вече не
          // се вижда.
          flushPendingCalendarStylePick?.call();
          setState(() {});
          AppSettings.saveNow();
        }
      },
      endDrawer: SettingsDrawer(
        onChanged: _onSettingsChanged,
        sections: const {SettingsSection.app, SettingsSection.calendar},
      ),
      appBar: AppBar(
        backgroundColor: AppColors.toolbar,
        toolbarHeight:   AppSizes.toolbarHeight, // 40 >> височина на toolbar-а 
        titleSpacing: 0,
        // ================ Меню бутон =================
        leading: IconButton(
          // Червена точка: има нова версия — зъбното колело в менюто води до нея.
          icon: ValueListenableBuilder<UpdateInfo?>(
            valueListenable: AppUpdate.available,
            builder: (_, a, _) => withUpdateDot(
                const Icon(Icons.menu, color: AppColors.textPrimary, size: 28),
                a != null ? kUpdateRed : null),
          ),
          onPressed: () => _scaffoldKey.currentState?.openDrawer(),
        ),
        actions: [
          // ================ Месец | Ден превключвател =================
          Padding(
            padding: const EdgeInsets.only(right: 8),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                // Бутон МЕСЕЦ — превключва към месечен изглед и флашва текущата дата
                GestureDetector(
                  onTap: () {
                    if (!_isMonthView) {
                      setState(() => _isMonthView = true);
                      WidgetsBinding.instance.addPostFrameCallback((_) {
                        _monthScreenKey.currentState?.navigateToDate(_currentDate, flash: true, animated: false);
                      });
                    }
                  },
                  child: Text('Месец',
                    style: TextStyle(
                      color: _isMonthView ? AppColors.textPrimary : AppColors.textMuted,
                      fontSize: 15,
                      fontWeight: _isMonthView ? FontWeight.bold : FontWeight.normal,
                    )),
                ),
                Text('  |  ',
                  style: TextStyle(color: AppColors.textMuted, fontSize: 15)),
                // Бутон ДЕН — превключва към дневен изглед
                GestureDetector(
                  onTap: () {
                    if (_isMonthView) {
                      // Пресъздаваме контролера на правилната страница от _currentDate
                      final page = _pageForDate(_currentDate).clamp(0, _totalDays - 1);
                      _pageController.dispose();
                      _pageController = PageController(initialPage: page);
                      setState(() {
                        _isMonthView = false;
                        _currentPage = page;
                      });
                    }
                  },
                  child: Text('Ден',
                    style: TextStyle(
                      color: !_isMonthView ? AppColors.textPrimary : AppColors.textMuted,
                      fontSize: 15,
                      fontWeight: !_isMonthView ? FontWeight.bold : FontWeight.normal,
                    )),
                ),
              ],
            ),
          ),
          // ================ Търсене =================
          IconButton(
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
            icon: const Icon(Icons.search, color: AppColors.textPrimary, size: 24),
            onPressed: () => _showSearch(context),
          ),
          // ================ Днес Бутон =================
          IconButton(
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
            icon: const Icon(Icons.today, color: AppColors.textPrimary, size: 24),
            onPressed: () {
              final today = DateTime.now();
              final todayDate = DateTime(today.year, today.month, today.day);
              // Централизирана навигация — обновява _currentDate автоматично
              _navigateToDate(todayDate, flash: true);
            },
          ),
          // ================ Дата Пикър =================
          IconButton(
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
            icon: const Icon(Icons.calendar_month, color: AppColors.textPrimary, size: 24),
            onPressed: () async {
              // Общо с „Справка за деня" (day_reference_sheet.dart).
              final picked = await pickCalendarDate(context,
                  initial: _currentDate,
                  first: _startDate,
                  last: _startDate.add(Duration(days: _totalDays - 1)));
              if (picked != null) {
                // Централизирана навигация — обновява _currentDate автоматично
                _navigateToDate(picked, flash: true);
              }
            },
          ),
          // ================ Трите точки =================
          // ⚠ Като в четците (предложение на потребителя, 28.09.2026):
          // настройките са първа точка, а отметките и любимите цитати се
          // стигат и от календара, без да се влиза в четиво.
          IconButton(
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
            // Червена (приложението) над оранжева (звукът).
            icon: ListenableBuilder(
              listenable: Listenable.merge([AppUpdate.available, AppUpdate.audioUnseen]),
              builder: (_, _) => withUpdateDot(
                  const Icon(Icons.more_vert, color: AppColors.textPrimary, size: 24),
                  AppUpdate.menuDotColor),
            ),
            tooltip: 'Още',
            onPressed: _showMainMenu,
          ),
        ],
      ),
      // ⚠ САМО ляво/дясно, НЕ SafeArea. SafeArea би "изял" MediaQuery.padding.top
      // за наследниците (замества го с 0, след като веднъж го е компенсирала
      // визуално) — а MonthScreen.getMiddleVisibleDate() чете точно тази
      // стойност за toolbarOffset (виж month_screen.dart) и разчита тя да е
      // НЕПОКътната. Обикновен Padding не пипа MediaQuery, само добавя място,
      // тъй че съществуващата сметка остава вярна. Горе/долу не се пипат — там
      // проблем не е докладван (лентата с инструменти вече е добре), а само
      // ляво/дясно е нужно в легнало положение, докато изрезът на камерата
      // застане отстрани (докладвано 21.08.2026).
      body: Stack(children: [
        Padding(
        padding: EdgeInsets.only(
          left: MediaQuery.of(context).padding.left,
          right: MediaQuery.of(context).padding.right,
        ),
        child: _isMonthView
          ? MonthScreen(
              key: _monthScreenKey,
							initialDate: _isMonthView
								? (_monthScreenKey.currentState?.currentDate ?? _dateForPage(_currentPage))
								: _dateForPage(_currentPage),
              // Същите граници като дневния изглед (вижте
              // _refineDateBoundsFromDatabase) — без тях PageView-ът на
              // месеца не можеше да достигне година извън закованата 2026
              // (докладвано 22.08.2026, напр. при скок от резултат на
              // търсене в друга година).
              startDate: _startDate,
              endDate: _startDate.add(Duration(days: _totalDays - 1)),

              onDateSelected: (date) {
                // Навигираме до избрания ден и обновяваме _currentDate.
                // Важно: ползваме _dateForPage след clamp за да е сигурно
                // че _currentDate е валидна дата от базата (не извън границите).
                // Това оправя бъга при клик на дата извън базата — дневният
                // изглед правилно ни поставя на последния валиден ден, и при
                // връщане в месечен изглед се хайлайтва именно той.
                final page = DateTime.utc(date.year, date.month, date.day)
                    .difference(DateTime.utc(_startDate.year, _startDate.month, _startDate.day))
                    .inDays;
                final clampedPage = page.clamp(0, _totalDays - 1);
                setState(() {
                  _isMonthView = false;
                  _currentDate = _dateForPage(clampedPage); // винаги валидна дата
                  _currentPage = clampedPage;
                  _skipNextPageChange = true; // пропускаме onPageChanged
                });
                WidgetsBinding.instance.addPostFrameCallback((_) {
                  _pageController.jumpToPage(clampedPage);
                });
              },
            )
          : PageView.builder(
              //key: ValueKey(AppSettings.isOldStyle),
              key: ValueKey('${AppSettings.isOldStyle}_${_startDate.millisecondsSinceEpoch}'),
              controller: _pageController,
              onPageChanged: (page) {
                // Пропускаме първото извикване след превключване от месечен към дневен
                if (_skipNextPageChange) {
                  _skipNextPageChange = false;
                  return;
                }
                final newDate = _dateForPage(page);
                // Обновяваме само ако датата реално се е сменила от потребителя
                setState(() {
                  _currentPage = page;
                  _currentDate = newDate; // синхронизираме _currentDate
                  AppSettings.currentPage = page;
                });
              },
              itemCount: _totalDays,
              itemBuilder: (context, index) => DayScreen(
                key: ValueKey('\${AppSettings.isOldStyle}_\$index'),
                date: _dateForPage(index),
              ),
            ),
        ),
        // ⚠ Плава НАД деня, не го избутва: подредбата отдолу (и сметката
        // на месечния изглед за средния ред) остава непокътната.
        if (_updateBanner)
          Positioned(
            top: 10,
            left: 12,
            right: 12,
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 520),
                child: UpdateBanner(
                  onClose: () => setState(() => _updateBanner = false),
                ),
              ),
            ),
          ),
      ]),
    );
  }
}

// ─── Разгъваща се секция ───────────────────────────────────────────────────
