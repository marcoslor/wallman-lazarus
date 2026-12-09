<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/logo-dark.svg">
  <img src="docs/readme/logo-light.svg" width="112" alt="WallMan Lazarus icon: two fanned poster cards, a sun over a hill">
</picture>

# WallMan Lazarus

**The Pixel live wallpapers, back from the dead on Android 16.**

[![Download](https://img.shields.io/github/v/release/marcoslor/wallman-lazarus?label=Download&style=for-the-badge&color=3B4BC2)](https://github.com/marcoslor/wallman-lazarus/releases/latest)
<a href="https://buymeacoffee.com/marcoslor"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"/></a>

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
![targetSdk 36](https://img.shields.io/badge/targetSdk-36%20(Android%2016)-3DDC84?logo=android&logoColor=white)
![Tested on Snapdragon 8 Elite](https://img.shields.io/badge/tested%20on-Snapdragon%208%20Elite-C8102E?logo=qualcomm&logoColor=white)
[![Live weather](https://github.com/marcoslor/WallManAssets/actions/workflows/live-weather.yml/badge.svg)](https://github.com/marcoslor/WallManAssets/actions/workflows/live-weather.yml)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.webp">
  <img src="docs/readme/hero-light.webp" width="900" alt="Three WallMan Lazarus screens: Categories, Explore with the Selenite wallpaper, and Selenite's details">
</picture>

</div>

## 🎨 Material You Expressive

A fork of [**WallMan** by Colorata](https://gitlab.com/colorata/wallman), redesigned with
[Material 3 Expressive](https://m3.material.io/).

<div align="center">

<img src="docs/readme/screens.webp" width="100%" alt="Five screens: the wallpaper grid, the Appulse category, Selenite's actions, the More tab and About">

</div>

## ✨ Live wallpapers that work again

The original live-wallpaper packs were built for Android 8 to 10. On a modern phone they fail to
install, crash or drain the battery. Lazarus fixes all of that:

- **📱 Android 16 ready.** The app and all 10 packs target SDK 36, are aligned for 16 KB pages,
  and share one signing key, so they install and update cleanly.
- **🔥 Snapdragon fixes.** *Planet red* and *New horizon* no longer crash on the Adreno 830 GPU
  (Galaxy S25 family).
- **🌦️ Live weather is back.** Google's feeds stopped updating in 2019 and 2021.
  - **Wind and lightning:** a free open-data feed rebuilds the wind maps and lightning points from
    NOAA's global forecast every 6 hours
    ([`live-weather`](https://github.com/marcoslor/WallManAssets/tree/live-weather)).
  - **Satellite clouds:** served over HTTPS, so the Earth wallpapers keep live cloud cover.
- **🧭 Compass place search without Google.** Search uses the free, keyless
  [Open-Meteo](https://open-meteo.com/) geocoder.
- **🔋 Easier on the battery.**
  - Wallpapers render at 60 Hz instead of 120 Hz.
  - Graphics stay loaded across lock and unlock instead of being rebuilt every time.
  - *Compass* asks for a GPS fix at most once a minute, instead of nonstop.
  - The *Fold* videos were re-encoded, shrinking that pack from 47 MB to 17 MB.
- **📍 One-tap location permission.** Wallpapers that follow the sun can no longer ask for
  location from the background, so WallMan adds a button that opens the right settings page.

## 📲 Install

1. Download **WallMan Lazarus** from
   [**Releases**](https://github.com/marcoslor/wallman-lazarus/releases/latest) and install it.
2. Open a wallpaper and tap **Download**. WallMan fetches its pack from
   [WallManAssets](https://github.com/marcoslor/WallManAssets/releases/tag/v1.0-android16-snapdragon)
   and checks its SHA-256.
3. Tap **Install**. The first time, Android asks you to allow WallMan to install apps.
4. Tap **Apply**.

The app installs as `com.marcoslor.wallman`, so it lives side by side with the original WallMan.
Built and tested on a Galaxy S25+ (Snapdragon 8 Elite, Android 16).

**Known issue:** in the *Compass* (Pixel 4) settings, tapping **Location** doesn't open the
place picker, because Android blocks wallpapers from opening screens from the background.

## 🏗️ Build

- **The app:** see [docs/build-android.md](docs/build-android.md).
- **The wallpaper packs:** every patch lives in [`scripts/port-apks`](scripts/port-apks). It
  decodes the original packs, patches them, then rebuilds, signs and verifies all 10. See
  [scripts/port-apks/README.md](scripts/port-apks/README.md).

## 🙏 Credits

- [**Colorata**](https://gitlab.com/colorata/wallman) for WallMan and its wallpaper collection.
  All the credit for the original app goes there.
- The live wallpapers were made by Google and their original creators. Lazarus only patches them
  so they run on current Android.
- Wind and lightning data: [NOAA GFS](https://www.ncei.noaa.gov/products/weather-climate-models/global-forecast),
  public domain. Place search: [Open-Meteo](https://open-meteo.com/).

Licensed under [GPL v3](LICENSE), like the original.

<div align="center">

If this brought your favourite wallpaper back to life, consider buying me a coffee ☕

<a href="https://buymeacoffee.com/marcoslor"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"/></a>

</div>
