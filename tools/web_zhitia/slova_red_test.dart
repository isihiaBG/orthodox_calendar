// Редът на словата на свт. Димитрий Ростовски по църковната година (1 септ. – 31 авг., стар стил) за
// няколко години напред → tools/web_zhitia/slova_red.json, за тома „Слова и поучения“ на сайта.
//
//     flutter test tools/web_zhitia/slova_red_test.dart
//
// ⚠ През СЪЩАТА сметка като приложението (LivesPlusDb.addressesFor, виж dmitryChronology) — подвижните
// дни не се смятат втори път на друг език. Пуска се наново само ако словата или адресите им се сменят.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:orthodox_calendar/lives_plus.dart';
import 'package:orthodox_calendar/readings_lookup.dart';
import 'package:orthodox_calendar/style_dates.dart';

void main() {
  test('редът на словата', () {
    final r = Process.runSync('sqlite3', [
      '-separator', '\t', 'assets/db/lives_plus.db',
      "SELECT d.address, s.id FROM slovo_days d JOIN slova s ON s.id=d.id WHERE s.book IN ('nepe','pril','vosk')",
    ]);
    expect(r.exitCode, 0, reason: '${r.stderr}');
    final poAdres = <String, List<String>>{};
    final vsichki = <String>{};
    for (final red in const LineSplitter().convert(r.stdout as String)) {
      final c = red.split('\t');
      poAdres.putIfAbsent(c[0], () => []).add(c[1]);
      vsichki.add(c[1]);
    }
    final izhod = <String, List<List<Object>>>{};
    for (var y = 2026; y <= 2040; y++) {
      final from = civilDateOfChurch(y, 9, 1, oldStyle: true);
      final to = civilDateOfChurch(y + 1, 8, 31, oldStyle: true);
      final vidyani = <String>{};
      final spisak = <List<Object>>[];
      for (var d = DateTime.utc(from.year, from.month, from.day);
          !d.isAfter(to);
          d = d.add(const Duration(days: 1))) {
        final c = toChurchDate(d);
        final key = '${c.month.toString().padLeft(2, '0')}-${c.day.toString().padLeft(2, '0')}';
        for (final a in LivesPlusDb.addressesFor(d, key, oldStyle: true)) {
          for (final id in poAdres[a] ?? const <String>[]) {
            if (vidyani.add(id)) spisak.add([c.month * 100 + c.day, id]);
          }
        }
      }
      izhod['$y'] = spisak;
      // ignore: avoid_print
      print('$y: ${spisak.length}; няма: ${vsichki.difference(vidyani).join(', ')}');
    }
    File('tools/web_zhitia/slova_red.json').writeAsStringSync(jsonEncode(izhod));
  });
}
