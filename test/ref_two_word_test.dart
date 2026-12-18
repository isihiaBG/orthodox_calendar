import 'package:flutter_test/flutter_test.dart';
import 'package:orthodox_calendar/phone_voice.dart';
import 'package:orthodox_calendar/speech_text.dart';

// „(срв. Прем. Солом. 4:9)" в житието на свт. Николай: изречението се делеше
// след „Прем." и препратката не се разгъваше (автора, 18.12.2026).
void main() {
  const s = 'Епископът, приемайки този юношески старец, имащ „белоса на мъдростта“ '
      '(срв. Прем. Солом. 4:9), го възведе в презвитерски сан. Така стана.';
  const shown = 'Прем. Солом. 4:9';
  final a = s.indexOf(shown);
  final links = <SpeechLink>[
    (a, a + shown.length, 'https://azbyka.ru/biblia/?Solom.4:9&bg~utfcs'),
  ];

  List<String> parts(List<SpeechLink> l) =>
      [for (final (x, y) in splitSentences(s, l)) s.substring(x, y).trim()];

  test('с връзка — едно изречение до „сан.“', () {
    final p = parts(links);
    print(p);
    expect(p.length, 2);
    expect(p.first, endsWith('сан.'));
  });

  test('и без връзка — „Прем.“ не свършва изречение', () {
    expect(parts(const []).length, 2);
  });

  test('с връзка — разгъва се', () {
    final (x, y) = splitSentences(s, links).first;
    final sl = [for (final (p, q, h) in links) if (p >= x && q <= y) (p - x, q - x, h)];
    expect(sl.length, 1);
    final t = speechText(s.substring(x, y), links: sl).text;
    print(t);
    expect(t, contains('Премъдрост Соломонова'));
    expect(t, isNot(contains('Прем.')));
  });
}
