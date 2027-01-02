// lives_plus.dart
//
// „СЛОВА ЗА ДЕНЯ" — словата и поученията на свт. Димитрий Ростовски, които
// НЕ са жития: проповеди за неделите по Петдесетница, за Триода и Великия
// пост, за неподвижните празници и за паметта на светии.
//
// ⚠⚠ ВСИЧКИТЕ СА В ЕДНА СЕКЦИЯ, а не закачени за светията на деня. Мерено
// преди да се реши (13.09.2026): от 101 слова само 23 падат на ден, който
// изобщо known запис със слъг — и то без да е сигурно, че слъгът е на ВЕРНИЯ
// светия, а тъкмо тази засечка по име вече е струвала скъпо в този проект
// (виж `tools/match_dmitry_lives/`). Останалите 78 нямат за какво да се
// закачат: неделите по Петдесетница нямат ред в `saints` изобщо.
//
// ⚠ АДРЕСЪТ Е СЪЩИЯТ КАТО НА ЧЕТИВАТА (`readings_lookup.dart`) — нарочно, за
// да няма втора система:
//
//     W<седм>:<ден>  по Петдесетница      ММ-ДД                 church дата
//     T<седм>:<ден>  Триод                ММ-ДД|ден|before      закотвена
//     P<седм>:<ден>  Пентикостар                    |after      събота/неделя
//
// ⚠ Базата е ОТДЕЛНА и не се ATTACH-ва — както `teofan.db` и `optina.db`.

import 'package:flutter/foundation.dart' show kIsWeb;

import 'asset_db.dart';
import 'style_dates.dart';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

import 'readings_lookup.dart';
import 'saint_expandable_tile.dart';

/// Префиксът на слъга — пази отметките и цитатите на словата настрани от
/// тези на светиите и на справочника.
///
/// ⚠ Разпознава се в `lookupBySlug`. Без това отметка към слово се записва,
/// но не се отваря — капанът, платен веднъж при справочните четива.
const String kSlovoSlugPrefix = 'slovo-';

bool isSlovoSlug(String slug) => slug.startsWith(kSlovoSlugPrefix);

/// Главите от „Дни богослужения" на прот. Григорий Дебольски.
///
/// ⚠ Слъгът Е самият id в таблицата `dni` („dni-0061") — без добавен
/// префикс. Живеят в СЪЩАТА база като словата, но в свои таблици
/// (`dni`, `dni_days`), тъй че `lives_plus/03_build_db.py` не ги трие.
const String kDniSlugPrefix = 'dni-';

bool isDniSlug(String slug) => slug.startsWith(kDniSlugPrefix);

/// Указанията на Типикона за един ден (`tools/tipikon/`).
///
/// ⚠ Слъгът Е id-то в таблицата `tipikon` — „tip-09-14" за Месецослова,
/// „tip-pascha-m48" / „tip-pascha-p13" за Триода и Пентикостара. Живеят в
/// СЪЩАТА база като словата, в свои таблици (`tipikon`, `tipikon_days`).
const String kTipikonSlugPrefix = 'tip-';

bool isTipikonSlug(String slug) => slug.startsWith(kTipikonSlugPrefix);

/// Заглавието на групата в „Слова за деня" — по книгата, тоест по автора.
///
/// ⚠ Трите книги на свт. Димитрий (`vosk`, `nepe`, `pril`) са една група.
/// Непозната книга пада при него — така беше и досега.
String slovoAuthorHeading(String book) => switch (book) {
      'justin' => 'Слово от прп. Юстин (Попович)',
      'zl-svyatii' || 'zlat' => 'Слова от свт. Йоан Златоуст',
      _ => 'Слова от свт. Димитрий Ростовски',
    };

/// Един ден от Типикона — БЕЗ тялото (то се вади при отваряне).
class TipikonDay {
  final String id;
  final String title;

  /// `menaion`, `triodion` или `pentecostarion`.
  final String part;
  const TipikonDay(this.id, this.title, this.part);
}

/// Едно слово — БЕЗ тялото.
///
/// ⚠ Тялото е десетки хиляди знака, а списъкът се чете за ВСЕКИ отворен ден,
/// само за да се реши дали секцията изобщо да се покаже. Затова се вади при
/// отваряне ([LivesPlusDb.bodyOf]), не наготово.
class Slovo {
  final String id;
  final String title;
  final String address;

  /// Коя книга — оттам и авторът, по който се групира в „Слова за деня"
  /// (виж [slovoAuthorHeading]).
  final String book;

  const Slovo({
    required this.id,
    required this.title,
    required this.address,
    this.book = '',
  });

  // ⚠ Главите на Дебольски носят слъга си в самия id („dni-0061"); словата —
  // не („vosk-001"), затова им се долепя префиксът.
  String get slug => isDniSlug(id) ? id : '$kSlovoSlugPrefix$id';
}

/// Слово, ПРИКРЕПЕНО КЪМ СВЕТИЯ — ред в разгънатата му плочка, редом с
/// житието и сказанията по свт. Димитрий Ростовски.
///
/// ⚠ Етикетът НЕ е заглавието на словото. Заглавието е дълго и не казва
/// чие е словото („Похвала за света великомъченица Дросида, и относно
/// паметта за смъртта"), а редът трябва да се чете от пръв поглед — затова
/// в базата стои отделно поле („Похвално слово от свт. Йоан Златоуст").
/// Заглавието си остава в четеца.
class SaintSlovo {
  final Slovo slovo;
  final String label;

  const SaintSlovo({required this.slovo, required this.label});
}

/// Слово по свт. Димитрий Ростовски на своя ден в църковната година.
class DmitrySlovoDay {
  final Slovo slovo;

  /// Гражданската дата тази година и църковната ѝ съответна.
  /// И двете са null за слово, чиято неделя тази година не се пада.
  final DateTime? civil, church;
  const DmitrySlovoDay(this.slovo, this.civil, this.church);
}

class LivesPlusDb {
  static Database? _db;
  static Future<Database>? _opening;

  /// ⚠ Single-flight, както при [BibleDb]: две едновременни повиквания иначе
  /// влизат заедно, първото трие файла, а второто гърми с
  /// `PathNotFoundException` — и то само когато екранът се отвори по път,
  /// който не минава през обичайното зареждане.
  static Future<Database> get database {
    if (_db != null) return Future.value(_db!);
    return _opening ??= _open().whenComplete(() => _opening = null);
  }

  static Future<Database> _open() async {
    // ⚠ Копирането е в asset_db.dart — общо за телефона и браузъра.
    // Дотук базата живееше в getApplicationSupportDirectory(), каквато в
    // браузъра няма; сега е при останалите, в папката на базите. Старото
    // копие (9 MB) се трие веднъж, за да не остане заседнало на телефона.
    if (!kIsWeb) {
      try {
        final dir = await getApplicationSupportDirectory();
        await deleteDatabase(p.join(dir.path, 'lives_plus.db'));
      } catch (_) {
        // няма го — точно каквото искахме
      }
    }
    return _db = await openAssetDatabase('lives_plus.db');
  }

  /// Всички addrs, на които може да падне този ден.
  ///
  /// ⚠ ЦЪРКОВНАТА дата се подава отвън — тя се смята от гражданската по
  /// правилото на СТИЛА и това вече живее на едно място
  /// ([SaintTexts.churchDateOf]). Втора сметка тук би се разминала с него.
  static List<String> addressesFor(DateTime date, String churchMonthDay,
      {required bool oldStyle}) {
    final out = <String>[readingAddress(date).key, churchMonthDay];
    // Закотвените — по същата сметка като [anchoredFor], за да не се
    // разминат при първата промяна в нея.
    final d = DateTime.utc(date.year, date.month, date.day);
    if (d.weekday == DateTime.saturday || d.weekday == DateTime.sunday) {
      for (final feast in kAnchorFeasts) {
        final m = int.parse(feast.substring(0, 2));
        final day = int.parse(feast.substring(3));
        for (final y in [d.year - 1, d.year, d.year + 1]) {
          final fd = civilDateOfChurch(y, m, day, oldStyle: oldStyle);
          final diff = d.difference(fd).inDays;
          // „Най-близката неделя" — като в [anchoredFor].
          if (d.weekday == DateTime.sunday && diff.abs() <= 3) {
            out.add('$feast|7|nearest');
          }
          if (diff.abs() > 7 || diff == 0) continue;
          out.add('$feast|${d.weekday}|${diff < 0 ? 'before' : 'after'}');
        }
      }
    }
    // ⚠⚠ НЕДЕЛЯТА И ПО СВОЕТО ЕВАНГЕЛИЕ: „G:Лк.30".
    //
    // Главите на прот. Григорий Дебольски и поученията на свт. Димитрий
    // Ростовски за неделите от 17-та нататък тълкуват НЕДЕЛНОТО ЕВАНГЕЛИЕ, а
    // номерът им е по реда на евангелията. След Въздвижение той се
    // разминава с броя на неделите след Петдесетница (Лукиният скок — виж
    // [gospelWeekFor]), тъй че закачени за „W20:7" те излизаха в деня на
    // ДРУГО евангелие: през 2026 г. на 18.X (Лк. 6:31-36) се показваше
    // главата за наинската вдовица (Лк. 7:11-16), която се чете на 25.X.
    // (Докладвано от потребителя, 30.09.2026.)
    //
    // Затова те са закачени за самото евангелие, а тук денят го предлага —
    // ПРЕЗ СЪЩАТА сметка, с която секцията „Евангелие и Апостол" показва
    // четивата. Двете не могат да се разминат по устройство.
    if (d.weekday == DateTime.sunday) {
      for (final r in readingsFor(date, churchMonthDay, oldStyle: oldStyle)) {
        if (r.type != 'gospel') continue;
        final g = gospelAddressOf(r.ref);
        if (g != null && !out.contains(g)) out.add(g);
      }
    }
    return out;
  }

  /// „Лк. 30 (7:11-16)" → „G:Лк.30" — адресът на глава, закачена за
  /// евангелие. Книгата е както я пише [readingsFor]: „Мат.", „Марк.",
  /// „Лк.", „Иоан".
  static String? gospelAddressOf(String ref) {
    final m = RegExp(r'^\s*([^\d\s(.]+)\.?\s*(\d+)').firstMatch(ref);
    return m == null ? null : 'G:${m.group(1)}.${m.group(2)}';
  }

  /// Словата за деня, или празен списък.
  static Future<List<Slovo>> forDate(DateTime date, String churchMonthDay,
      {required bool oldStyle}) async {
    final addrs = addressesFor(date, churchMonthDay, oldStyle: oldStyle);
    final db = await database;
    // ⚠⚠ ПИТА СЕ `slovo_days`, НЕ `slova.address`. Едно слово може да се
    // пада на НЯКОЛКО дни — „Поучение през светите пости" върви на началото
    // на всеки от четирите поста. `slova.address` пази само първия и
    // търсене по него би показало словото само в един от тях.
    // ⚠ GROUP BY: едно слово може да се падне на ДВА от адресите на деня
    // (словото на прп. Юстин е и на 1 юни ц., и във втората неделя след
    // Петдесетница — а през 2026 г. двете са един и същ ден). Без групиране
    // излизаше два пъти.
    final rows = await db.rawQuery('''
      SELECT s.id, s.title_bg, s.book, MIN(d.address) AS address
      FROM slovo_days d JOIN slova s ON s.id = d.id
      WHERE d.address IN (${List.filled(addrs.length, '?').join(',')})
      GROUP BY s.id
      ORDER BY s.id
    ''', addrs);
    return [
      for (final r in rows)
        Slovo(
          id: r['id'] as String,
          title: r['title_bg'] as String,
          address: r['address'] as String,
          book: (r['book'] as String?) ?? '',
        ),
    ];
  }

  /// Главите от „Дни богослужения" за деня, или празен списък.
  ///
  /// ⚠ Същите литургични адреси като при словата ([addressesFor]), тъй че
  /// излизат верни за всяка година и по двата стила.
  ///
  /// ⚠ Стар билд без таблицата `dni` връща празно, не гърми — инак би
  /// отнесъл целия ден.
  static Future<List<Slovo>> dniForDate(DateTime date, String churchMonthDay,
      {required bool oldStyle}) async {
    final addrs = addressesFor(date, churchMonthDay, oldStyle: oldStyle);
    final db = await database;
    try {
      final rows = await db.rawQuery('''
        SELECT n.id, n.title_bg, MIN(d.address) AS address
        FROM dni_days d JOIN dni n ON n.id = d.id
        WHERE d.address IN (${List.filled(addrs.length, '?').join(',')})
        GROUP BY n.id
        ORDER BY n.ord
      ''', addrs);
      return [
        for (final r in rows)
          Slovo(
            id: r['id'] as String,
            title: r['title_bg'] as String,
            address: r['address'] as String,
          ),
      ];
    } on DatabaseException {
      return const [];
    }
  }

  /// Указанията на Типикона за деня — празно, ако няма.
  ///
  /// ⚠ Същите литургични адреси като при словата ([addressesFor]). В деня,
  /// в който се падат и Месецословът, и Триодът, записите са ДВА —
  /// подвижният върви пръв, защото в поста и в Пентикостара той води.
  ///
  /// ⚠ Стар билд без таблицата връща празно, не гърми.
  static Future<List<TipikonDay>> tipikonForDate(
      DateTime date, String churchMonthDay,
      {required bool oldStyle}) async {
    final addrs = addressesFor(date, churchMonthDay, oldStyle: oldStyle);
    final db = await database;
    try {
      final rows = await db.rawQuery('''
        SELECT t.id, t.title, t.part
        FROM tipikon_days d JOIN tipikon t ON t.id = d.id
        WHERE d.address IN (${List.filled(addrs.length, '?').join(',')})
        ORDER BY CASE t.part WHEN 'menaion' THEN 1 ELSE 0 END, t.ord
      ''', addrs);
      return [
        for (final r in rows)
          TipikonDay(r['id'] as String, r['title'] as String,
              r['part'] as String),
      ];
    } on DatabaseException {
      return const [];
    }
  }

  /// Гражданските дати в обхвата, които knownт поне едно слово.
  ///
  /// ⚠⚠ ЗАЩО НЕ Е EXISTS В SQL. `lives_plus.db` НЕ се ATTACH-ва към
  /// календарната (както `teofan.db` и `optina.db`), тъй че подзаявка към
  /// нея е невъзможна. Затова множеството дати се смята тук и се подава на
  /// търсенето като `s.date IN (…)`.
  ///
  /// ⚠ Адресите са ЛИТУРГИЧНИ („W27:7", „T5:7", church „ММ-ДД"), тъй че
  /// кои ГРАЖДАНСКИ дати им отговарят зависи от годината И от стила —
  /// затова се обхожда самият обхват, а не се пази готов списък.
  ///
  /// ⚠ Евтино е: addrsте са около сто, а дните в базата — към хиляда.
  static Future<Set<String>> datesWithSlova({
    required DateTime from,
    required DateTime to,
    required bool oldStyle,
  }) async {
    final db = await database;
    final rows = await db.rawQuery('SELECT DISTINCT address FROM slovo_days');
    final known = {for (final r in rows) r['address'] as String};
    if (known.isEmpty) return const {};
    final out = <String>{};
    for (var d = DateTime.utc(from.year, from.month, from.day);
        !d.isAfter(to);
        d = d.add(const Duration(days: 1))) {
      final church =
          oldStyle ? toChurchDate(d) : d;
      final key = '${church.month.toString().padLeft(2, '0')}-'
          '${church.day.toString().padLeft(2, '0')}';
      final addrs = addressesFor(d, key, oldStyle: oldStyle);
      if (addrs.any(known.contains)) {
        out.add(d.toIso8601String().substring(0, 10));
      }
    }
    return out;
  }

  /// Словата по свт. Димитрий Ростовски в ХРОНОЛОГИЯ на текущата
  /// ЦЪРКОВНА година — от 1 септември (църковно новолетие) до 31 август.
  /// Томът „Слова" в „Месецослов" (slova_volume.dart).
  ///
  /// ⚠ Подвижните (неделите, Триодът, Пентикостарът) нямат постоянна дата,
  /// затова мястото им се смята за ТАЗИ година — по същите адреси и по
  /// същата сметка, с които ги намира дневният изглед ([addressesFor]).
  /// Слово на няколко дни (постното поучение) стои при ПЪРВИЯ от тях.
  static Future<List<DmitrySlovoDay>> dmitryChronology({required bool oldStyle}) async {
    final db = await database;
    final rows = await db.rawQuery('''
      SELECT d.address, s.id, s.title_bg, s.book
      FROM slovo_days d JOIN slova s ON s.id = d.id
      WHERE s.book IN ('nepe', 'pril', 'vosk')
    ''');
    final byAddr = <String, List<Slovo>>{};
    for (final r in rows) {
      byAddr.putIfAbsent(r['address'] as String, () => []).add(Slovo(
            id: r['id'] as String,
            title: r['title_bg'] as String,
            address: r['address'] as String,
            book: (r['book'] as String?) ?? '',
          ));
    }
    final now = DateTime.now();
    final churchNow = oldStyle ? toChurchDate(now) : now;
    final y = churchNow.month >= 9 ? churchNow.year : churchNow.year - 1;
    final from = civilDateOfChurch(y, 9, 1, oldStyle: oldStyle);
    final to = civilDateOfChurch(y + 1, 8, 31, oldStyle: oldStyle);
    final seen = <String>{};
    final out = <DmitrySlovoDay>[];
    for (var d = DateTime.utc(from.year, from.month, from.day);
        !d.isAfter(to);
        d = d.add(const Duration(days: 1))) {
      final church = oldStyle ? toChurchDate(d) : d;
      final key = '${church.month.toString().padLeft(2, '0')}-'
          '${church.day.toString().padLeft(2, '0')}';
      for (final a in addressesFor(d, key, oldStyle: oldStyle)) {
        for (final sl in byAddr[a] ?? const <Slovo>[]) {
          if (seen.add(sl.id)) out.add(DmitrySlovoDay(sl, d, church));
        }
      }
    }
    // Подвижните, чиито недели тази година остават извън 1.IX–31.VIII, идват
    // накрая без дата, за да не липсват от тома (автора, 02.01.2027; както в
    // сайта). Взимат се от `slova`, не от `slovo_days` — и слово без ден.
    final vsichki = await db.rawQuery('''
      SELECT id, title_bg, book FROM slova
      WHERE book IN ('nepe', 'pril', 'vosk') ORDER BY id
    ''');
    for (final r in vsichki) {
      final id = r['id'] as String;
      if (!seen.add(id)) continue;
      out.add(DmitrySlovoDay(
          Slovo(id: id, title: r['title_bg'] as String, address: '', book: r['book'] as String),
          null,
          null));
    }
    return out;
  }

  /// Всички слъгове — за разгъването на отпечатъка в споделен цитат.
  ///
  /// ⚠ Отпечатъкът в адреса е 4 байта и НЕ е обратим; единственият начин да
  /// се намери слъгът е да се обходят познатите. Виж `_slugForFingerprint`
  /// в `quote_locator.dart`.
  static Future<List<String>> allSlugs() async {
    final db = await database;
    final rows = await db.rawQuery('SELECT id FROM slova');
    final out = [for (final r in rows) '$kSlovoSlugPrefix${r['id']}'];
    // ⚠ И главите на Дебольски — инак споделен цитат от тях се разчита, но
    // отсреща умира с „Това четиво го няма" (виж `_slugForFingerprint`).
    try {
      final dni = await db.rawQuery('SELECT id FROM dni');
      out.addAll([for (final r in dni) r['id'] as String]);
    } on DatabaseException {
      // Стар билд без таблицата.
    }
    // ⚠ И дните от Типикона — по същата причина.
    try {
      final tip = await db.rawQuery('SELECT id FROM tipikon');
      out.addAll([for (final r in tip) r['id'] as String]);
    } on DatabaseException {
      // Стар билд без таблицата.
    }
    return out;
  }

  /// Словата, прикрепени към тези светии — слъг → редове.
  ///
  /// ⚠⚠ ТОВА Е ДРУГО ОТ [forDate]. Там словото се пада на ДЕНЯ и излиза в
  /// секцията „СЛОВА ЗА ДЕНЯ"; тук е прикрепено към САМИЯ СВЕТИЯ и става
  /// ред в плочката му. Двете таблици са независими нарочно — впише ли се
  /// едно слово и в `slovo_days`, то ще излезе на двете места наведнъж.
  /// (Изрично искане на потребителя, 18.09.2026.)
  ///
  /// ⚠ Заявката е по СЛЪГ, а не JOIN откъм календарната база: `lives_plus.db`
  /// не се ATTACH-ва (както `teofan.db` и `optina.db`).
  static Future<Map<String, List<SaintSlovo>>> forSaints(
      Iterable<String> slugs) async {
    final list = slugs.where((s) => s.isNotEmpty).toSet().toList();
    if (list.isEmpty) return const {};
    final db = await database;
    // ⚠ Таблицата може да я няма: `tools/lives_plus/scripts/03_build_db.py`
    // сглобява базата наново и нашата стъпка се пуска СЛЕД него. Пропусне
    // ли се, липсващата таблица би гръмнала целия ден — затова се проверява
    // веднъж и при липса се връща празно.
    _hasSaintLinks ??= (await db.rawQuery(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name='slovo_saints'"))
            .isNotEmpty;
    if (_hasSaintLinks != true) return const {};
    final rows = await db.rawQuery('''
      SELECT ss.slug AS saint, s.id, s.title_bg, ss.label
      FROM slovo_saints ss JOIN slova s ON s.id = ss.id
      WHERE ss.slug IN (${List.filled(list.length, '?').join(',')})
      ORDER BY ss.ord, s.id
    ''', list);
    final out = <String, List<SaintSlovo>>{};
    for (final r in rows) {
      out.putIfAbsent(r['saint'] as String, () => <SaintSlovo>[]).add(
            SaintSlovo(
              slovo: Slovo(
                id: r['id'] as String,
                title: r['title_bg'] as String,
                address: '',
              ),
              label: r['label'] as String,
            ),
          );
    }
    return out;
  }

  static bool? _hasSaintLinks;

  /// Текстът на бележка под линия — по слъга на словото и номера ѝ.
  ///
  /// ⚠ Бележките са СВОИ записи, не опашка в четивото: изписани най-долу,
  /// същият текст стоеше два пъти и прекъсваше четенето. Номерът в текста е
  /// връзка „note://N", а четецът показва това в изскачащ панел отдолу —
  /// както в четеца на книги.
  static Future<String?> noteOf(String slug, String n) async {
    if (!isSlovoSlug(slug)) return null;
    final db = await database;
    try {
      final r = await db.query('slovo_notes',
          columns: ['text'],
          where: 'id = ? AND n = ?',
          whereArgs: [slug.substring(kSlovoSlugPrefix.length), n],
          limit: 1);
      return r.isEmpty ? null : r.first['text'] as String?;
    } on DatabaseException {
      // Стар билд без тази таблица — по-добре нищо, отколкото срив.
      return null;
    }
  }

  /// Тялото на едно слово — вади се при ОТВАРЯНЕ.
  static Future<SaintTexts?> load(String slug) async {
    if (isDniSlug(slug)) return _loadDni(slug);
    if (isTipikonSlug(slug)) return _loadTipikon(slug);
    if (!isSlovoSlug(slug)) return null;
    final db = await database;
    final rows = await db.query('slova',
        columns: ['title_bg', 'body', 'source'],
        where: 'id = ?',
        whereArgs: [slug.substring(kSlovoSlugPrefix.length)],
        limit: 1);
    if (rows.isEmpty) return null;
    return SaintTexts(
      name: rows.first['title_bg'] as String,
      lifeHtml: rows.first['body'] as String,
      slug: slug,
      // ⚠ Адресът на ОРИГИНАЛА в azbyka.ru — четецът го изписва накрая през
      // `_sourceHtml()`. Сайтът изисква коректно цитиране, а общ надпис за
      // цялата книга не сочи къде точно е това слово.
      source: (rows.first['source'] as String?) ?? '',
    );
  }

  /// Тялото на една глава от „Дни богослужения".
  static Future<SaintTexts?> _loadDni(String slug) async {
    final db = await database;
    try {
      final rows = await db.query('dni',
          columns: ['title_bg', 'body', 'source'],
          where: 'id = ?', whereArgs: [slug], limit: 1);
      if (rows.isEmpty) return null;
      return SaintTexts(
        name: rows.first['title_bg'] as String,
        lifeHtml: rows.first['body'] as String,
        slug: slug,
        source: (rows.first['source'] as String?) ?? '',
      );
    } on DatabaseException {
      return null;
    }
  }

  /// Тялото на един ден от Типикона.
  ///
  /// ⚠ Текстът стои И в `sluzhba`, И в `lifeHtml`. Отваря се в режим
  /// `sluzhba` (без буквица — уставът не е разказ), но споделен цитат и
  /// любимите отварят четивото в режим `life` и четат `lifeHtml`; празно,
  /// то би дало празен екран.
  static Future<SaintTexts?> _loadTipikon(String slug) async {
    final db = await database;
    try {
      final rows = await db.query('tipikon',
          columns: ['title', 'body', 'source'],
          where: 'id = ?', whereArgs: [slug], limit: 1);
      if (rows.isEmpty) return null;
      final body = rows.first['body'] as String;
      return SaintTexts(
        name: rows.first['title'] as String,
        lifeHtml: body,
        sluzhba: body,
        slug: slug,
        source: (rows.first['source'] as String?) ?? '',
      );
    } on DatabaseException {
      return null;
    }
  }
}
