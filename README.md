# cod-ghosts-nx

**Work in progress — source preview only. Not a playable release.**

An unofficial native Nintendo Switch (first-generation) port of Call of Duty: Ghosts, based on the Xbox 360 version. Development currently targets the Russian TU0 disc version, using static recompilation with ReXGlue and the reNut/deko3d rendering stack.

## Development status (2027-01-01)

The port reaches real-time campaign gameplay on a physical Switch. Internal build boot-47 passed PC checks on 1 January. In the latest hands-on session, the project lead reported that the sky artifacts had disappeared, the character eyes appeared improved, and gameplay reached the beginning of the space sequence before a voluntary exit. This is a progress report, not a completed campaign or release.

| Earlier internal build | Measured campaign FPS | Test conditions |
| --- | ---: | --- |
| boot-25 | 8.05 | Elevated clocks (1963.5 / 614.4 / 2400 MHz) |
| boot-28 | 17.44 | Stock clocks |
| boot-36 | 15.29 | Stock clocks, restored geometry |
| boot-37 | 15.49 | Stock clocks |

These are measurements from earlier internal tests, not directly comparable benchmarks or a promise of performance in the current build. In the latest user test at elevated clocks, gameplay was estimated at 15–20 FPS with dips to 10. Shader caching persists across launches, but new shader compilations can still cause stutters.

Current priorities: eliminate flicker during menu transitions and scripted events, correct lighting and transparent objects, resolve audio/video desynchronization during stalls, and reach a stable 30 real FPS. The first mission and the rest of the campaign have not yet been confirmed complete.

## Contents of this preview

This preview includes frame-rate measurement, frame-cap and vertex declaration-cache components, local log tools, and synthetic tests. It now also includes standalone diagnostic reports for texture block transfers and material sampler observations. It is intentionally **not the complete buildable port**; other source components and dependencies are being reviewed for publication separately.

The source-only tests do not require a console or a copy of the game:
- Python: python -B -m unittest discover -s tools/tests -p "test_ghosts_*.py"
- C++: cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure (C++20 compiler required; add -C Debug or -C Release for multi-configuration generators).

## Game files and releases

No original or translated game code, assets, shaders, game-derived binaries, title updates, saves, raw logs or console credentials are distributed here. A compatible, legally obtained copy of the Xbox 360 game will be required for a future build. There is no downloadable NRO or release yet.

This is an unofficial fan project, not affiliated with or endorsed by Activision, Infinity Ward or Nintendo.

## Author and development

**Project created and led by [0033333King (Goida)](https://github.com/0033333King).** Developed with assistance from ChatGPT and Codex (OpenAI), including coding, debugging and testing. This is Goida's independent fan project, not an official OpenAI or game-publisher project.

## Acknowledgments

Development builds upon the work of [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk) and [reNut](https://github.com/ChanseyIsTheBest/renut-nx). Their original notices and licenses apply to their components if included in a later source distribution. The local project uses the GNU GPL version 3 license, reproduced in LICENSE.

---

Разработка продолжается. Это предварительная публикация проверенной части исходников, без готовой сборки и файлов игры. В последнем тесте на реальном Switch исчезли артефакты неба, игрок дошёл до начала космической сцены. Остаются мерцание, проблемы освещения и прозрачности, рассинхрон звука при фризах и просадки FPS. Текущая цель — исправить графику и добиться стабильных 30 FPS. Полное прохождение не подтверждено.
