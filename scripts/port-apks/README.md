# port-apks

Reproducible APK pipeline that ports the 10 live-wallpaper packs to `targetSdk 36`
and re-signs them for the WallMan fork.

The contract is [`PORTING_SPEC.md`](../../../wallman-apks/PORTING_SPEC.md) Part A
(`/Users/marcos/dev/wallman-apks/PORTING_SPEC.md`). Implemented as specified:
every patch has an anchor, an expected match count, and a failing assertion when
the count differs. All patches run on a fresh `apktool d` tree under
`<apks-root>/work/`, never on `orig/`, `s25-backup/` or `decompiled/`.

## Requirements

- Python 3.9+ standard library only.
- `apktool` 3.0.3 (`/opt/homebrew/bin/apktool`) with a JDK 17 runtime
  (`JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home` is
  set by the pipeline for every apktool call).
- Android SDK build-tools 36.0.0 (`zipalign`, `apksigner`, `aapt2`).
- `ffmpeg` with libx264 and the `ffprobe` beside it (`/opt/homebrew/bin`), for
  PFOLD's video re-encode only. They are resolved only when a selected pack has videos, and an
  `ffprobe` from a different directory than `ffmpeg` is refused.
- Keystore credentials in `/Users/marcos/dev/wallman-keystore/keystore.env`
  (`KEYSTORE_PATH`, `KEYSTORE_ALIAS`, `KEYSTORE_PASS`, `KEY_PASS`). The pipeline
  reads this file, passes passwords to `apksigner`/`keytool` as `env:`
  references, and never logs or copies them.

## Usage

```sh
# Everything: build, align, sign and verify all 10 packs.
python3 -I scripts/port-apks/port_all.py

# Decode + patch + count assertions only, no build. Temporary work dirs are
# removed after each pack unless --keep-work is passed.
python3 -I scripts/port-apks/port_all.py --check-only

# A subset.
python3 -I scripts/port-apks/port_all.py --packs P1,P6_EXT
python3 -I scripts/port-apks/port_group2.py --packs P6_EXT --check-only

python3 -m unittest discover -s scripts/port-apks/tests
```

Flags on `port_all.py` and on each group script:

```
--packs P,P1,...        select packs (default: every pack of the script)
--apks-root DIR         default /Users/marcos/dev/wallman-apks
--keystore-env FILE     default /Users/marcos/dev/wallman-keystore/keystore.env
--build-tools 36.0.0    version or absolute build-tools directory
--apktool PATH          default /opt/homebrew/bin/apktool
--ffmpeg PATH           default /opt/homebrew/bin/ffmpeg (ffprobe from the same dir)
--keep-work             keep <apks-root>/work/<PACK> after the pack finishes
--no-sign               write aligned unsigned APKs to <apks-root>/ported-unsigned/
--check-only            decode, patch and assert counts only (PFOLD: probe, no transcode)
```

Exit code 0 only when every selected pack passes every assertion and every
PORTING_SPEC.md §A2 verification step. One summary line per pack lists each patch
id with its count, the output size, the first 12 hex characters of the SHA-256,
`targetSdk`, `minSdk` and `versionCode`.

## Outputs

Every pack is built, signed and verified into `<apks-root>/work/.staged/`. The
staged APKs are moved into place only after **every** selected pack has passed,
and their size and SHA-256 are checked again after the move. A failure anywhere
leaves `ported/` and `ported/manifest.json` exactly as they were.

- `<apks-root>/ported/<PACK>.apk`: zipaligned (`-P 16 -f -v 4`) and signed with
  v1 + v2 + v3 before any signature is written (never aligned after signing).
- `<apks-root>/ported/manifest.json`: the §A8.5 catalogue input:
  `generated`, `build_tools`, `apktool`, `release_tag`, `signer_cert_sha256`, and
  one entry per pack with `file`, `package`, `versionCode`, `minSdk`, `targetSdk`,
  `size` and `sha256` of the final signed file. Only a run that rebuilds all 10
  packs rewrites it. Any smaller run, whether `--packs` or a group script without
  `--packs`, replaces just the entries it rebuilt and keeps every other pack.
- `<apks-root>/ported-unsigned/<PACK>.apk` (`--no-sign` only): aligned, unsigned,
  verified except for the signature steps. `--no-sign` never writes `ported/` and
  never creates or modifies `ported/manifest.json`.
- `<apks-root>/logs/port/<PACK>.log`: tool exit codes, counts, durations and
  sizes only (no argv, no file contents, no key material).

## Layout

```
common.py              patch primitives, manifest tokenizer, build/sign/verify,
                       factories (pi_patches, rr5_patch, sysprop_patch, …)
port_group1.py         P, P1, P2, P3
port_group2.py         P4, P4a, P5, P6, P6_EXT, PFOLD
port_all.py            CLI entry: group1 + group2
smali/WallmanCompat.smali
smali/com/breel/wallpapers19/location/WallmanPlace*.smali
                       P4 place search (§A5.18), generated from java/ by
                       java/build_smali.sh; never edit by hand
java/                  Java source of the P4 place-search helper + build_smali.sh
templates/surfaceRedrawNeeded.smali.tmpl
tests/test_common.py   patch primitives, invariants, re-encode checks,
                       staging/--no-sign isolation, per-pack wiring
```

## Notes

- `P1` uses `s25-backup/com.breel.geswallpapers.apk` (D1), never `orig/P1.apk`.
- `WallmanCompat` is injected into every pack except `PFOLD`. `PackConfig.extra_smali`
  copies further classes from `smali/<rel>` into the last smali dir; a class the pack
  already defines fails the pack (`extra_smali:collision`).
- `META-INF/` is stripped after `apktool b` (it normally emits none) and before
  `zipalign`, because v2/v3 signatures cover the alignment padding.
- **Live wind and storm feeds (PORTING_SPEC.md §A5.17).** The frozen
  `www.gstatic.com/pixel/livewallpaper/{windy/,myworld/storm_locations}` fetches now
  read `https://raw.githubusercontent.com/marcoslor/WallManAssets/live-weather/`
  (`<base>gfs_wind_500.jpg`, `<base>gfs_wind_1000.jpg`, `<base>storm_locations`), the
  NOAA-GFS branch in the same formats. The storm task casts its connection to
  `HttpsURLConnection`, so the base must stay `https://`.

  | Pack | wind_url | wind_hour | storms_url | feed_consts | check |
  |---|---|---|---|---|---|
  | P (R8: `ccx`, `ccv$b`) | 1 | 1 | 1 | 0 | `feeds_check(1, 1)` |
  | P2 | 1 | 1 | 1 | 2 | `feeds_check(1, 1)` |
  | P3, P5 | — | — | 1 | 1 | `feeds_check(0, 1)` |

  - `wind_url`: the `const-string` base that `requestGribUpdate` joins with
    `gfs_wind_500`/`gfs_wind_1000` and `.jpg`.
  - `wind_hour`: the 6-hour cache slot read `Calendar.get(0xa)` (`HOUR`, 12-hour
    clock), so 00–05 h and 12–17 h shared a key and the afternoon refresh was
    skipped. It now reads `0xb` (`HOUR_OF_DAY`).
  - `storms_url`: the URL `doInBackground` downloads.
  - `feed_consts`: the javac-inlined `PROXY_SERVER_URL`/`STORMS_URL` field
    initialisers. Nothing reads them; rewritten so no frozen feed URL is left.
  - `.../temp/storm_locations.compressed` is left alone: it is only compared with
    `equals()` to decide whether to inflate the body, never fetched.
  - `assert_live_feeds` fails the pack if any gstatic wind/storm URL remains, if a
    wind file still keys the cache on `HOUR`, if the fetch-site counts differ, or if
    the manifest lacks `INTERNET`. The other 6 packs fetch none of these feeds.
- **P4 Compass place search (PORTING_SPEC.md §A5.18).** Google Places cannot
  authorise the re-signed package, so the picker searches Open-Meteo Geocoding
  (`https://geocoding-api.open-meteo.com/v1/search?name=…&count=10&language=<device>&format=json`,
  no key) through `WallmanPlaceSearch`, injected with `PackConfig.extra_smali`
  (metric `extra_smali` 5) into P4's package, so it can reach the package-private
  adapter. Patches (`places_*`, each count 1 except `places_bind` 2):
  `places_init` drops `Places.getGeoDataClient`; `places_query` sends the text
  field to `WallmanPlaceSearch.query`; `places_item`/`places_row`/`places_bind`
  make each row a `WallmanPlace` (title `name`, subtitle `admin1, country`);
  `places_click`/`places_access`/`places_result` hand the tapped place to the
  original result path, which sends the same settings broadcast with the same
  extras as before (`extra_compass_location_picker_result`, `extra_latitude`,
  `extra_longitude`, `extra_name`). The two Places `OnSuccessListener` classes are
  deleted. The helper debounces 350 ms, needs 2+ characters, uses one background
  thread with 8 s connect/read timeouts and a 256 KB body cap, posts results on the
  main thread, drops stale responses, returns an empty list on any error, and never
  logs. `assert_places_offline` checks all of that on the patched tree.
  To change the helper, edit `java/…/WallmanPlaceSearch.java`, run
  `scripts/port-apks/java/build_smali.sh` (JDK 17, build-tools `d8`, android-36
  `android.jar`, apktool; output is deterministic) and commit both.
- **Optimizations (PORTING_SPEC.md §A5.12–§A5.16).** Each is an exact count in
  the pack's `expect`. A metric a pack produces but does not declare fails the pack.

  | Pack | gps | framerate | egl_preserve | clouds_https | videos |
  |---|---|---|---|---|---|
  | P, P4a, P5 | — | 2 | 1 | — | — |
  | P1, P3 | — | 2 | 1 | 1 | — |
  | P2 | — | 2 | 1 | 0 | — |
  | P4 | 2 | 2 | 1 | — | — |
  | P6 | — | 3 | — | — | — |
  | P6_EXT | — | 4 | — | — | — |
  | PFOLD | — | — | — | — | `video_porcelain` 1, `video_licorice` 1 |

  - `gps`: P4 `GPSTracker` asks for a fix every 60 000 ms / 100 m instead of 1 ms / 0 m.
  - `framerate`: `WallmanCompat.capFrameRate(holder)` is the first instruction of
    every direct `WallpaperService$Engine` subclass's `onSurfaceCreated`/`onSurfaceChanged`.
    It votes 60 Hz with `Surface.setFrameRate`.
  - `egl_preserve`: asserts libGDX's own reflective `setPreserveEGLContextOnPause(true)`.
  - `clouds_https`: asserts the satellite-clouds `baseUrl` rewrite from `http://` to `https://`.
- **PFOLD video re-encode (§A5.13).** `assets/unlocked.mp4` and `unlocked2.mp4`
  (1440x3216, 60 fps, 180 frames) become H.264 Main@L5.2 (the smallest level for
  18 090 MB/frame at 60 fps), yuv420p, CRF 20, VBV 12M/24M, `+faststart`, with no
  audio. Options `-preset medium -threads 8`, bitexact and no metadata make the
  output identical run to run: libx264's default thread count follows the CPU count
  and changes the bytes. ffprobe (decoding every frame) checks the source and the output.
  The output must be strictly smaller and stay `ZIP_STORED` in the APK, with the
  re-encode's size and CRC, because PFOLD opens it with `AssetManager.openFd`. PFOLD gets no
  `WallmanCompat`, and the build fails if its smali or dex references it.
- **`ShaderProgram.pedantic = false` (P, P1–P5; PORTING_SPEC.md §A5.11).** On the
  Adreno 830 (S25), the GLSL compiler folds `base * normalLightSt * 0.0` in
  `mars.frag` (P2) and `pluto.frag` (P3) and drops `u_normalMap`. With libGDX's
  default `pedantic = true`, `fetchUniformLocation` then throws
  `IllegalArgumentException: no uniform with name 'u_normalMap' in shader`. With
  `false` it returns `-1`, which `glUniform*` ignores. `pedantic_patch()` rewrites
  `<clinit>` (`const/4 v0, 0x0` before the store, then `const/4 v0, 0x1` again, because
  `v0` also sizes `intbuf`). P's R8 copy (`smali/vy.smali`) uses
  `pedantic_patch(clinit=0, field_init=1)` to change `.field public static a:Z = true`
  to `false`. `assert_pedantic_off` checks every libGDX pack after patching: one
  ShaderProgram, no `= true` initialiser, and every store of the flag preceded by
  `const/4 <reg>, 0x0`.
- `--no-sign` is for local inspection only. It skips the v1/v2/v3 and signer
  certificate checks and writes only to `ported-unsigned/`.
