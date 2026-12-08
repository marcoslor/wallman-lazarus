<div align="center">

<a href="https://buymeacoffee.com/marcoslor"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"/></a>

<img src="https://github.com/Colorata/Assets/assets/79582543/f0baf3d4-c053-482e-8d21-66b5d5b489f7"/>

# WallMan Lazarus

**Back from the dead: the Pixel live wallpapers, alive again on Android 16 and Snapdragon.**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
![targetSdk 36](https://img.shields.io/badge/targetSdk-36%20(Android%2016)-3DDC84?logo=android&logoColor=white)
![Tested on Snapdragon 8 Elite](https://img.shields.io/badge/tested%20on-Snapdragon%208%20Elite-C8102E?logo=qualcomm&logoColor=white)
[![Live weather](https://github.com/marcoslor/WallManAssets/actions/workflows/live-weather.yml/badge.svg)](https://github.com/marcoslor/WallManAssets/actions/workflows/live-weather.yml)

</div>

---

## 🍴 A fork of WallMan

This is a fork of [**WallMan** by Colorata](https://gitlab.com/colorata/wallman), a beautiful
Material You app for installing static and live wallpapers. All the credit for the app goes to
the original project. This fork keeps it working on current phones.

The fork installs as `com.marcoslor.wallman`, so it lives side by side with the original.

## ✨ What it adds

The original live-wallpaper packs were built for Android 8 to 10. On a modern phone they fail
to install, crash or drain the battery. This fork fixes all of that:

- **📱 Android 16 ready.** The app and all 10 live-wallpaper packs target SDK 36, are aligned
  for 16 KB pages, and are signed with a single key, so they install and update cleanly.
- **🔥 Snapdragon fixes.** *Planet red* and *New horizon* no longer crash on the Adreno 830 GPU
  (Galaxy S25 family).
- **🔋 Easier on the battery.**
  - Wallpapers render at 60 Hz instead of 120 Hz.
  - Graphics stay loaded across lock and unlock instead of being rebuilt every time.
  - *Compass* asks for a GPS fix at most once a minute, instead of nonstop.
  - The *Fold* videos were re-encoded, shrinking that pack from 47 MB to 17 MB.
- **🌦️ Live weather is back.**
  - **Wind and lightning:** a free open-data feed rebuilds the wind maps and lightning
    points from NOAA's global forecast every 6 hours
    ([`live-weather`](https://github.com/marcoslor/WallManAssets/tree/live-weather)).
    Google's own feeds stopped updating in 2019 and 2021. 🚧 The packs switch to the new
    feed in the next release.
  - **Satellite clouds:** served over HTTPS, so the Earth wallpapers keep live cloud cover.
- **🧭 Compass place search without Google.** 🚧 Coming in the next release: search moves to
  the free, keyless [Open-Meteo](https://open-meteo.com/) geocoder.
- **📍 One-tap location permission.** Wallpapers that follow the sun can no longer ask for
  location from the background, so WallMan adds a button that opens the right settings page.
- **🛠️ Reproducible.** Every patch lives in [`scripts/port-apks`](scripts/port-apks): it
  decodes the original packs, patches them, then rebuilds, signs and verifies all 10.

## 📲 Install

Download `WallMan` and the wallpaper packs from
[**Releases**](https://github.com/marcoslor/wallman-lazarus/releases). Built and tested on a
Galaxy S25+ (Snapdragon 8 Elite, Android 16).

## 🏗️ Build

- **The app:** see [docs/build-android.md](docs/build-android.md).
- **The wallpaper packs:** see [scripts/port-apks/README.md](scripts/port-apks/README.md).

## 🙏 Credits

- [**Colorata**](https://gitlab.com/colorata/wallman) for WallMan and its wallpaper collection.
- The live wallpapers were made by Google and their original creators. This fork only patches
  them so they run on current Android.
- Wind and lightning data: [NOAA GFS](https://www.ncei.noaa.gov/products/weather-climate-models/global-forecast),
  public domain. Place search: [Open-Meteo](https://open-meteo.com/).

Licensed under [GPL v3](LICENSE), like the original.

<div align="center">

If this brought your favourite wallpaper back to life, consider buying me a coffee ☕

<a href="https://buymeacoffee.com/marcoslor"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"/></a>

</div>
