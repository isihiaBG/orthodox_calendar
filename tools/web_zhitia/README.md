# Уеб сайтът „Жития и слова — за слушане“

Автора, 02.01.2027. Статичен сайт в `docs/zhitia/` (GitHub Pages:
https://isihiabg.github.io/orthodox_calendar/zhitia/), до страницата за сваляне.
Само четивата от „Жития на светиите“, които имат запис (Azure/ElevenLabs). Системният глас
на телефона тук НЕ се ползва (автора). „Разговори…“ — на по-късен етап.

    python3 tools/web_zhitia/build.py      # src/ + данните → docs/zhitia/ (трие и прави наново)

⚠ `docs/zhitia/` е ИЗДЕЛИЕ — пипа се `src/` и `build.py`, после build.

- Списъкът — от `assets/audio_index.json`; текстът и времената — `tools/tts/out/<книга>/<част>.json`,
  сверени с качения отпечатък `v`. Несверено четиво не влиза (build казва кое).
- Звукът — ОТКЛЮЧЕНИТЕ копия `<част>.mp3` в изданията `zhitiaNN-audio-v1`
  (`publish_audio.py` ги качва до шифрованите от 02.01.2027; старите — с `--otkliuchi`).
  `<audio>` ги пуска от чужд адрес; json-ите са в сайта заради CORS.
- Шрифтовете — тези на приложението: Charis (../fonts), Tamburin Modern и Bukvica (src/fonts,
  подрязани): `pyftsubset "assets/fonts/Tamburin Modern.ttf" --unicodes="U+0020-007E,U+00A0-00FF,U+0300-0301,U+0400-045F,U+2010-2027,U+2116,U+2212" --flavor=woff2`;
  Bukvica — само главните букви.
- Адресите: `#/`, `#/m/06` (месец), `#/zhitia06/index_split_536` (четиво), `…/42` (от изречение 42).
- Помни в браузъра: темата (папирус / нощно синьо), шрифта, скоростта и докъде е слушано.

Новото качено четиво: `publish_audio.py <книга>` → обнови `assets/audio_index.json` → `build.py` → commit.

## Прегледът при споделяне

`spodelyane.py` (от build.py): страничка `c/<книга>/<част>.html` за всяко четиво с широка картинка в `og/`.
Картинката на началото е снимка на сайта: `python3 og_snimka.py` СЛЕД build.py (headless Chrome, квадратна като на телефон, юни в средата, избледняващи краища).
