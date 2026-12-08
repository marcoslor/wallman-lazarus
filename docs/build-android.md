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
Colours come from the platform's dynamic colour on Android 12+, with a tonal-spot fallback from the
brand seed. The wallpaper details screen is tinted from the wallpaper itself. Shared building blocks
live in `common/core/ui` (`theme/`, `components/TopBars.kt`, `components/ListItem.kt`,
`components/SettingsScaffold.kt`, `shapes/ExpressiveShapes.kt`).
