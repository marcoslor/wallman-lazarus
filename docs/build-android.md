# Building WallMan Lazarus for Android

WallMan Lazarus is a revival of [WallMan](https://github.com/Colorata/WallMan) by Colorata.

## Toolchain

| Component | Version |
|---|---|
| JDK (Gradle JVM) | 17 |
| Gradle (wrapper) | 9.9.3 |
| Android Gradle Plugin | 9.5.3 (built-in Kotlin; library modules use `com.android.kotlin.multiplatform.library`) |
| Kotlin | 2.5.0 |
| compileSdk / targetSdk / minSdk | 37 / 36 / 26 |
| Compose UI / foundation | 1.12.1 |
| Compose Material3 | 1.5.0 (stable Material 3 Expressive APIs) |
| Navigation Compose | 2.10.2 |

Versions live in `gradle/libs.versions.toml`. Material3 1.5.0 requires compileSdk 37, so the
`android-37` platform must be installed (`sdkmanager "platforms;android-37"`).

## Creating local files

Create `local.properties` with the `sdk.dir` property (your Android SDK path):

```
sdk.dir=/home/user/Android/Sdk
```

Make sure Gradle runs on JDK 17. In Android Studio this is
`Settings -> Build, Execution, Deployment -> Build tools -> Gradle -> Gradle JDK`; on the command
line, point `JAVA_HOME` at a JDK 17 install.

## Common tasks

```
./gradlew :app:assembleDebug        # debug APK -> app/build/outputs/apk/debug/
./gradlew test                      # unit tests in every module
./gradlew :app:lintDebug            # lint report -> app/build/reports/lint-results-debug.html
./gradlew :app:assembleRelease -PwallmanKeystoreEnv=/absolute/path/to/keystore.env
```

## Release signing

Release builds are signed when signing material is provided, and built unsigned otherwise.
Signing never lives in the repository: pass a `keystore.env` file with `KEYSTORE_PATH`,
`KEYSTORE_ALIAS`, `KEYSTORE_PASS` and `KEY_PASS`, either through the environment or through
`-PwallmanKeystoreEnv=/absolute/path/to/keystore.env`. The release APK is written to
`app/build/outputs/apk/release/`. Verify it with `apksigner verify --print-certs <apk>`.

The `applicationId` is `com.marcoslor.wallman`. The code namespace stays `com.colorata.wallman`.

## Baseline profile

To generate the baseline profile, use the predefined `Generate Baseline Profile` run configuration.
Before running it, connect an Android device with API >= 28. Below API 33 you need `adb root`, which
won't work on most physical devices, so use an emulator. From API 33 no extra setup is needed and a
physical device works. Profile generation does not work on security-hardened Android builds such as
GrapheneOS.

## UI

The UI uses Material 3 Expressive (`MaterialExpressiveTheme` with `MotionScheme.expressive()`).

- **Colour** comes from the wallpapers. Before any wallpaper has loaded, the app uses the
  platform's dynamic colour on Android 12+ and a tonal-spot fallback from the brand seed otherwise.
  Once Explore loads, the whole app takes its colours from the featured wallpaper in the hero
  carousel (`LocalAppWallpaper` / `ProvideAppWallpaperTheme`). Swiping the carousel changes the
  colours with an effects spring. Each wallpaper details screen, category card and category page
  uses colours from its own wallpaper (`WallManContentTheme`).
- **Type** uses Roboto Flex. Display and headline roles use a condensed, heavy "poster" cut
  (`theme/Type.kt`). Title, body and label roles keep the regular cut.
- **Motion** is used only for direct feedback (press springs), navigation (child screens slide in
  along X and switching tabs is instant) and state changes (download progress, button labels,
  colour changes). There are no fade-ins, no staggered entrance animations and no animation
  settings screen.

- **Icon**: two fanned poster cards with a sun over a hill. The launcher icon
  (`common/core/ui/src/androidMain/res/drawable/ic_launcher_foreground.xml`, colours in
  `values*/ic_launcher_colors.xml`) uses the system accent on Android 12+, which follows the
  home-screen wallpaper. It has a monochrome layer for themed icons and a brand-seed palette
  on older versions. In the app, `components/WallManMark.kt` draws the same mark from the current
  colour scheme. Keep the two geometries in sync.

Shared building blocks live in `common/core/ui` (`theme/`, `components/TopBars.kt`,
`components/ListItem.kt`, `components/SettingsScaffold.kt`, `components/WallpaperPalette.kt`,
`components/ThemeSourceCard.kt`, `components/WallManMark.kt`).
