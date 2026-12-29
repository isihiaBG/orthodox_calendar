// Датите по стар стил (юлиански календар) в избора на дата (автора,
// 28.12.2026): до всяка дата — дребно, горе вдясно — датата по стар стил;
// при писане с молива — превключвател „нов / стар стил“.
//
// Изборът на дата е ДОСЛОВНО копие на вградения във Flutter 3.44.0
// (packages/flutter/lib/src/material, BSD лиценз — виж горе във файловете):
// date_picker.dart (само частта за една дата), calendar_date_picker.dart,
// input_date_picker_form_field.dart. Пипнати са само местата с „ЮЛ:“.
// test/date_picker_jul_test.dart сверява пиксел по пиксел, че без сините
// цифри копието е същото като вграденото.

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../app_settings.dart';
import '../app_theme.dart';

/// Юлианската дата (стар стил) за гражданската (григорианска) дата.
/// През юлианския ден — вярно за всички векове, не само за +13 дни.
/// ⚠ DateTime не може да носи юлианското 29 февруари на 1900/2100 (тогава
/// по граждански няма такъв ден) — извън годините на календара.
DateTime julianOf(DateTime g) {
  final a = (14 - g.month) ~/ 12;
  final y = g.year + 4800 - a;
  final m = g.month + 12 * a - 3;
  final jdn = g.day + (153 * m + 2) ~/ 5 + 365 * y + y ~/ 4 - y ~/ 100 + y ~/ 400 - 32045;
  // юлиански ден → юлианска дата
  final c = jdn + 32082;
  final d = (4 * c + 3) ~/ 1461;
  final e = c - 1461 * d ~/ 4;
  final mm = (5 * e + 2) ~/ 153;
  return DateTime(d - 4800 + mm ~/ 10, mm + 3 - 12 * (mm ~/ 10), e - (153 * mm + 2) ~/ 5 + 1);
}

/// Гражданската (григорианска) дата за юлианската ден/месец/година.
DateTime gregorianFromJulian(int y, int m, int d) {
  final a = (14 - m) ~/ 12;
  final yy = y + 4800 - a;
  final mm = m + 12 * a - 3;
  final jdn = d + (153 * mm + 2) ~/ 5 + 365 * yy + yy ~/ 4 - 32083;
  final f = jdn + 32044;
  final b = (4 * f + 3) ~/ 146097;
  final c = f - 146097 * b ~/ 4;
  final dd = (4 * c + 3) ~/ 1461;
  final e = c - 1461 * dd ~/ 4;
  final m5 = (5 * e + 2) ~/ 153;
  return DateTime(100 * b + dd - 4800 + m5 ~/ 10, m5 + 3 - 12 * (m5 ~/ 10), e - (153 * m5 + 2) ~/ 5 + 1);
}

/// Настройките на сините цифри. Помни се изборът на потребителя; докато
/// не е избирал — включено при стар стил, изключено при нов.
class JulDigits {
  static const _kShow = 'datepicker_julian_digits';
  static final show = ValueNotifier<bool>(false);

  /// В избора на дата от календара — да. Другаде (ако някога се ползва
  /// копието) — без цифрите и без превключвателя.
  static bool enabled = false;

  /// При писане с молива: true — въведеното е по стар стил.
  static final inputJulian = ValueNotifier<bool>(false);

  static bool? _saved; // изборът на потребителя; null — още не е избирал

  /// При пускане на приложението (main.dart), след AppSettings.load().
  static Future<void> load() async {
    final p = await SharedPreferences.getInstance();
    _saved = p.getBool(_kShow);
  }

  /// Води ли старият стил (автора, 29.12.2026): тогава мрежата е по юлиански
  /// месеци ([JulianCalendarDelegate]) — основните числа са по стар стил, а
  /// сините (справочните) — по нов. Иначе е обратното.
  static bool leadOld = false;

  /// Справочната дата за дата от мрежата: при водещ нов стил — юлианската,
  /// при водещ стар — гражданската.
  static DateTime ref(DateTime d) => leadOld ? gregorianFromJulian(d.year, d.month, d.day) : julianOf(d);

  /// Обратното: справочна дата → дата от мрежата.
  static DateTime unref(DateTime d) => leadOld ? julianOf(d) : gregorianFromJulian(d.year, d.month, d.day);

  /// Преди всяко отваряне на избора: стилът на календара може да е сменен.
  static void prepare() {
    // Календар „нов стил“ (не е стар стил): за човека има само един календар —
    // никъде „нов/стар стил“: без сините цифри, легендата и превключвателя при
    // писане; изборът е като стандартния (автора, 29.12.2026).
    enabled = AppSettings.isOldStyle;
    leadOld = AppSettings.isOldStyle && AppSettings.oldStyleFirst;
    show.value = _saved ?? AppSettings.isOldStyle;
    // По подразбиране — водещият стил на календара.
    inputJulian.value = AppSettings.isOldStyle && AppSettings.oldStyleFirst;
  }

  static Future<void> toggle() async {
    show.value = !show.value;
    _saved = show.value;
    final p = await SharedPreferences.getInstance();
    await p.setBool(_kShow, show.value);
  }

  // Цветовете: синьото от темата (както „нов стил / стар стил“ в дневния
  // изглед); дните от предишния юлиански месец — избледнели.
  static const color = AppColors.sectionTitle;
  static final colorOther = AppColors.sectionTitle.withValues(alpha: 0.45);

  static const _months = ['яну', 'фев', 'мар', 'апр', 'май', 'юни', 'юли', 'авг', 'сеп', 'окт', 'ное', 'дек'];
  static String monthShort(int m) => _months[m - 1];
}


/// Мрежата по юлиански месеци — при водещ стар стил (автора, 29.12.2026).
/// Датите са `DateTime` с юлианските година/месец/ден („голи“ — DateTime не знае,
/// че са юлиански). Затова всичко, което зависи от деня от седмицата или от
/// поредицата на дните, минава през гражданската дата.
class JulianCalendarDelegate extends CalendarDelegate<DateTime> {
  const JulianCalendarDelegate();

  DateTime _civil(DateTime j) => gregorianFromJulian(j.year, j.month, j.day);

  @override
  DateTime now() => julianOf(DateTime.now());

  @override
  DateTime dateOnly(DateTime date) => DateTime(date.year, date.month, date.day);

  @override
  int monthDelta(DateTime startDate, DateTime endDate) =>
      (endDate.year - startDate.year) * 12 + endDate.month - startDate.month;

  @override
  DateTime addMonthsToMonthDate(DateTime monthDate, int monthsToAdd) =>
      DateTime(monthDate.year, monthDate.month + monthsToAdd);

  @override
  DateTime addDaysToDate(DateTime date, int days) {
    final c = _civil(date);
    return julianOf(DateTime(c.year, c.month, c.day + days));
  }

  @override
  int firstDayOffset(int year, int month, MaterialLocalizations localizations) {
    // като DateUtils.firstDayOffset, но денят от седмицата — от гражданската дата
    final int weekdayFromMonday = gregorianFromJulian(year, month, 1).weekday - 1;
    final int firstDayOfWeekIndex = (localizations.firstDayOfWeekIndex - 1) % 7;
    return (weekdayFromMonday - firstDayOfWeekIndex) % 7;
  }

  @override
  int getDaysInMonth(int year, int month) {
    if (month == 2) return year % 4 == 0 ? 29 : 28;   // юлианско: всяка четвърта
    return const <int>[31, -1, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1];
  }

  @override
  DateTime getMonth(int year, int month) => DateTime(year, month);

  @override
  DateTime getDay(int year, int month, int day) => DateTime(year, month, day);

  // Във формата с ден от седмицата („чт, 31.12“) денят е от гражданската дата,
  // а числата — от юлианската.
  String _sDnem(String sDen, String sChisla) {
    final int i = sDen.indexOf(', '), k = sChisla.indexOf(', ');
    return i < 0 || k < 0 ? sChisla : sDen.substring(0, i) + sChisla.substring(k);
  }

  @override
  String formatMonthYear(DateTime date, MaterialLocalizations localizations) =>
      localizations.formatMonthYear(date);

  @override
  String formatMediumDate(DateTime date, MaterialLocalizations localizations) =>
      _sDnem(localizations.formatMediumDate(_civil(date)), localizations.formatMediumDate(date));

  @override
  String formatShortMonthDay(DateTime date, MaterialLocalizations localizations) =>
      localizations.formatShortMonthDay(date);

  @override
  String formatShortDate(DateTime date, MaterialLocalizations localizations) =>
      localizations.formatShortDate(date);

  @override
  String formatFullDate(DateTime date, MaterialLocalizations localizations) =>
      _sDnem(localizations.formatFullDate(_civil(date)), localizations.formatFullDate(date));

  @override
  String formatCompactDate(DateTime date, MaterialLocalizations localizations) =>
      localizations.formatCompactDate(date);

  @override
  DateTime? parseCompactDate(String? inputString, MaterialLocalizations localizations) =>
      localizations.parseCompactDate(inputString);

  @override
  String dateHelpText(MaterialLocalizations localizations) => localizations.dateHelpText;
}
