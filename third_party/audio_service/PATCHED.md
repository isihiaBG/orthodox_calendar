# audio_service 0.18.19 — локално копие с кръпка

Копие от pub.dev (без `example/` и `test/`), включено през
`dependency_overrides` в `pubspec.yaml`. Единствената промяна е в
`android/.../AudioService.java`, метод `stop()`: вика `exitForegroundState()`.

Защо: с `androidStopForegroundOnPause: false` (нужно ни е, виж
`lib/audio_background.dart`) преходът към `idle` не сваляше услугата от преден
план и не пускаше wake lock-а, а `stopSelf()` не я унищожава, докато
MediaBrowser-ът на плъгина е свързан (т.е. докато приложението е живо).
Резултат: затворен плейър, но известие/„остров“ и буден процесор (автора,
19.12.2026).

При обновяване на audio_service: провери дали горното е поправено нагоре;
ако не е — пренеси кръпката.
