# cod-ghosts-nx

**Work in progress — source preview only. Not a playable release.**

An unofficial native Nintendo Switch (first-generation) port of Call of Duty: Ghosts, based on the Xbox 360 version. Development currently targets the Russian TU0 disc version, using static recompilation with ReXGlue and the reNut/deko3d rendering stack.

## Development status (2026-12-28)

The campaign reaches real-time 3D gameplay on a physical Switch. This is still experimental: lighting/texture artifacts and significant performance limits remain.

| Internal build | Measured campaign FPS |
| --- | ---: |
| boot-22 | 3.32 |
| boot-23 | 6.75 |
| boot-24 | 7.26 |
| boot-25 | 8.05 |

Boot-24 and boot-25 were measured at the same elevated CPU/GPU/memory clocks (1963.5 / 614.4 / 2400 MHz). These are not stock-clock results, and scenes across other builds are not necessarily identical. Boot-26 completed PC checks but has not yet been validated on Switch. Target: stable gameplay and correct graphics before a public build.

Boot-25 showed 303 shader-cache hits and no misses during the measured scene. Shader-cache persistence is working, but rendering artifacts are still under investigation.

## Contents of this preview

This initial snapshot includes the frame-rate measurement, frame-cap and vertex declaration-cache components, local log tools and synthetic tests. It is intentionally **not the complete buildable port**; other source components and dependencies are being reviewed for publication separately.

The source-only tests do not require a console or a copy of the game:
- Python: python -B -m unittest discover -s tools/tests -p test_ghosts_logs.py
- C++: cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure (C++20 compiler required; add -C Debug or -C Release for multi-configuration generators).

## Game files and releases

No original or translated game code, assets, shaders, game-derived binaries, title updates, saves, raw logs or console credentials are distributed here. A compatible, legally obtained copy of the Xbox 360 game will be required for a future build. There is no downloadable NRO or release yet.

This is an unofficial fan project, not affiliated with or endorsed by Activision, Infinity Ward or Nintendo.

## Author and development

**Project created and led by [0033333King (Goida)](https://github.com/0033333King).** Developed with assistance from ChatGPT and Codex (OpenAI), including coding, debugging and testing. This is Goida's independent fan project, not an official OpenAI or game-publisher project.

## Acknowledgments

Development builds upon the work of [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk) and [reNut](https://github.com/ChanseyIsTheBest/renut-nx). Their original notices and licenses apply to their components if included in a later source distribution. The local project uses the GNU GPL version 3 license, reproduced in LICENSE.

---

Разработка продолжается. Это предварительная публикация только проверенной части исходников, без готовой сборки и файлов игры. Кампания уже запускается на реальном Switch; исправляются графика и скорость. Полный исходный код и инструкция сборки будут добавлены после проверки.
