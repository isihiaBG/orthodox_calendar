// style_note_sheet.dart
//
// Пояснение „За църковния и гражданския календар“ — отваря се от тап върху
// иконките (църквица / телевизорче) в заглавната лента на дневния и месечния
// изглед. При календар „нов стил“ иконките ги няма, значи и пояснението е
// недостъпно (автора, 29.12.2026). Изградено върху info_sheet.dart.
//
// ⚠ Текстът е на автора (йером. Калиник), дословно от неговия документ —
// не се „поправя“. „(църква)“ и „(телевизор)“ в документа са знаците —
// тук се рисуват като самите иконки. Иконата на Христос е от „Разговори…“
// (image20 в razgovori.epub → assets/icons/pantokrator.webp).

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';

import 'app_drawer.dart' show appSettingsChangedHook;
import 'app_settings.dart';
import 'calendar_style_picker.dart';

import 'app_theme.dart';
import 'info_sheet.dart';
import 'settings_screen.dart' show ShowWelcomeSetting;

const String _title = 'За църковния и гражданския календар';

const String _p1 =
    'В България това разделение започва през 1916 година, когато по указ на цар '
    'Фердинанд денят 31 март остава последен, броен по стария стил и от следващия '
    'след него ден веднага влиза в сила новият стил с дата 14 април 1916 г., като '
    'начало на новото времеброене в царството.';

const String _p2 =
    'В българската православна църква обаче за още пет десетилетия ръководен при '
    'честването на всички (подвижни и неподвижни) празници остава юлианският '
    'календар, наричан вече "стар стил".';

const String _p3a =
    'Заради повсеместната употреба на новия, папски календар постепенно започва да '
    'изглежда сякаш в държавата ни православните празници стават уж на други, '
    'различни от посочените в богослужебните книги дати. Например, че Рождество '
    'Христово е на 7 януари, тогава, когато по юлианския църковен календар е точно '
    '25 декември. Също, че честването на св. Василий Велики е на 14 януари, когато '
    'именно е църковният 1 януари. Ето защо в настоящия календар е предвидена '
    'специална възможност (при избора на водеща дата от ';
const String _p3link = 'настройките';
const String _p3b =
    '), на първо място по достойнство от ляво да може да се постави църковната дата '
    'до знака ';
const String _p3c = ', а гражданската дата „нов стил" - след нея, справочно в дясно до знака ';
const String _p3d =
    '. Все пак за удобство е оставена и обратната възможност, защото практиката '
    'показва, че повечето хора се объркват ако на първо място не стои гражданската '
    'дата. В този случай църковната дата остава справочно в дясно.';

const String _p4 =
    'И така: когато по телевизията например кажат: "Днес е 27 септември", тогава в '
    'Църквата е 14 септември и тогава в нашия манастир Зограф, цялата Света Гора, '
    'съседна Сърбия, голяма Русия и на самия Гроб Господен всички православни '
    'християни празнуваме Въздвижението на Честния Кръст.';

/// Иконката като знак в реда — с големината на шрифта, на основната линия.
InlineSpan _znak(IconData icon, TextStyle base) => WidgetSpan(
      alignment: PlaceholderAlignment.middle,
      child: Transform.translate(
        offset: const Offset(0, -1.5), // малко по-горе спрямо текста (автора)
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 2),
          child: Icon(icon, size: (base.fontSize ?? 15) * 1.15, color: AppColors.textPrimary),
        ),
      ),
    );

/// „настройките“ в текста → втори слой отдолу, върху пояснението: само изборът
/// на календар (трите корици от настройките). Пояснението НЕ се затваря —
/// човек сменя избора и се връща в текста (автора, 29.12.2026; като
/// препратките към псалмите в богослужебните книги).
Future<void> _openStylePicker(BuildContext context) async {
  await showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (c) => ConstrainedBox(
      constraints: BoxConstraints(maxHeight: MediaQuery.of(c).size.height * 0.9),
      child: Container(
        decoration: const BoxDecoration(
          color: AppColors.drawerBackground,
          borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
        ),
        child: SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(16, 0, 16, 16 + MediaQuery.of(c).padding.bottom),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Center(
                child: Container(
                  margin: const EdgeInsets.only(top: 8, bottom: 12),
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: AppColors.textMuted,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              CalendarStylePicker(onChanged: appSettingsChangedHook),
              const SizedBox(height: 24),
              const ShowWelcomeSetting(),
            ],
          ),
        ),
      ),
    ),
  );
  // Чакащият избор (отлагането от 1 s) се прилага при затваряне на слоя —
  // dispose() на избора го прави, тук само записваме.
  flushPendingCalendarStylePick?.call();
  AppSettings.saveNow();
}

void showStyleNoteSheet(BuildContext context) {
  // ⚠ Навигаторът — СЕГА: иконката, от която идва context, може да изчезне,
  // докато пояснението е отворено (смяна на стила в слоя отгоре).
  final NavigatorState nav = Navigator.of(context);
  showInfoSheet(
    context: context,
    title: _title,
    items: [
      const InfoSheetItem(description: _p1),
      const InfoSheetItem(description: _p2),
      InfoSheetItem(
        rich: (base) => TextSpan(style: base, children: [
          const TextSpan(text: _p3a),
          TextSpan(
            text: _p3link,
            style: const TextStyle(
              color: AppColors.sectionTitle,
              decoration: TextDecoration.underline,
              decorationColor: AppColors.sectionTitle,
            ),
            recognizer: TapGestureRecognizer()..onTap = () => _openStylePicker(nav.context),
          ),
          const TextSpan(text: _p3b),
          _znak(Icons.church, base),
          const TextSpan(text: _p3c),
          _znak(Icons.live_tv, base),
          const TextSpan(text: _p3d),
        ]),
      ),
      InfoSheetItem(
        rich: (base) => TextSpan(
          text: _p4,
          style: base.copyWith(color: AppColors.textPrimary, fontWeight: FontWeight.w600),
        ),
      ),
      InfoSheetItem(
        child: Padding(
          padding: const EdgeInsets.only(top: 6, bottom: 4),
          child: Center(
            child: Image.asset('assets/icons/pantokrator.webp',
                width: 150, filterQuality: FilterQuality.medium,
                semanticLabel: 'Христос Вседържител'),
          ),
        ),
      ),
    ],
  );
}

/// Иконката на стила в заглавната лента, но докосваема — отваря пояснението.
/// Полето за докосване (радиус 22 dp) е по-голямо от иконката.
class StyleNoteIcon extends StatelessWidget {
  final IconData icon;
  final Color color;
  final double size;

  const StyleNoteIcon(this.icon, {super.key, this.color = AppColors.textPrimary, this.size = 24});

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: 'За църковния и гражданския календар',
      child: InkResponse(
        onTap: () => showStyleNoteSheet(context),
        radius: 22,
        child: Icon(icon, color: color, size: size),
      ),
    );
  }
}
