// style_note_sheet.dart
//
// Пояснение за календара по стар стил — отваря се от тап върху иконките
// (църквица / телевизорче) в заглавната лента на дневния и месечния изглед.
// При календар „нов стил“ иконките ги няма, значи и пояснението е
// недостъпно (автора, 29.12.2026). Изградено върху info_sheet.dart.

import 'package:flutter/material.dart';

import 'app_theme.dart';
import 'info_sheet.dart';

// ⚠ Текстът е от автора — пиши го дословно, абзаците са с празен ред.
const String _styleNoteTitle = 'Стар и нов стил';
const String _styleNoteText = 'Текстът на пояснението предстои.';

void showStyleNoteSheet(BuildContext context) {
  showInfoSheet(
    context: context,
    title: _styleNoteTitle,
    items: [
      for (final p in _styleNoteText.split('\n\n')) InfoSheetItem(description: p.trim()),
    ],
  );
}

/// Иконката на стила в заглавната лента, но докосваема — отваря пояснението.
/// Голямото поле за докосване (44 dp) е невидимо; рисува се само иконката.
class StyleNoteIcon extends StatelessWidget {
  final IconData icon;
  final Color color;
  final double size;

  const StyleNoteIcon(this.icon, {super.key, this.color = AppColors.textPrimary, this.size = 24});

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: 'Пояснение за стария и новия стил',
      child: InkResponse(
        onTap: () => showStyleNoteSheet(context),
        radius: 22,
        child: Icon(icon, color: color, size: size),
      ),
    );
  }
}
