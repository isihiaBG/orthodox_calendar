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

  /// Преди всяко отваряне на избора: стилът на календара може да е сменен.
  static void prepare() {
    enabled = true;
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
