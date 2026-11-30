# Free My TV on Android 7 (the `android7` branch)

Upstream Free My TV needs Android 8 (minSdk 26), and upstream keeps it that way (#184, #445). This branch lowers
minSdk to 24, so it installs and runs on Android TV 7.0. It was made for a 2015 Sony BRAVIA (Android TV 7.0,
MediaTek). Tried there: the install, the home screen, the weather and the switch to Free My TV mode. Not tried yet:
*Original*, the screensaver, the sleep timer and the TMDB picks (no key yet).

## What changed

- `build.sh`: `--min-sdk-version 24` and `d8 --min-api 24` (d8 then back-ports `String.join`). The network security
  config also trusts Let's Encrypt's ISRG Root X1 and X2 (`app/res/raw/`): Android 7.0 has neither (7.1.1 has X1), so
  Open-Meteo and TMDB's images failed TLS.
- Android 8 calls run only behind `Build.VERSION.SDK_INT >= 26`, or sit in nested classes that Android 7 never loads,
  each with an Android 7 path:
  - `Ui`: `Typeface.Builder` (Inter's variable weights). Android 7 takes the font asset, bold from weight 600. Without
    it the app crashed at start (`NoClassDefFoundError` isn't a `RuntimeException`).
  - `HomeView`: `registerDefaultNetworkCallback` without a Handler (its callbacks then hop to the main thread), and
    `registerReceiver` without its flags argument.
  - `HomeApps`: no adaptive icons. `Backdrop`: no hardware bitmaps. `ScreenBlur`: no PixelCopy, so Recent Apps opens
    without the blurred copy of the screen.
  - `SleepOverlay`: `startService`, no notification channel, a `TYPE_SYSTEM_ALERT` window.
  - `KeyPage`: `android.util.Base64`. `Secrets` and `Recent`: files read without `java.nio.file`.
  - `WatchNext`: off (Android 7 has no Watch Next).
- `HomeMode.setHomeActivity`: Android 7.0's `cmd package set-home-activity` prints nothing when it works (Android 8
  prints "Success"), and its `cmd` exits 0 even on an unknown command, so there only an empty answer counts as
  success. Without it the switch stopped with "Android didn't accept the new home screen ()", and *Original* and the
  watchdog couldn't have given the home screen back.

## Build

As upstream's README says (JDK 17, build-tools 34.0.0, android-34; d8 from build-tools 34 crashes on JDK 27):

    ./build.sh --generic          # or ./build.sh, with config.properties
    tools/check-android7.sh

`freemytv.keystore` signs the APK: keep it, or the next build won't install over this one. This build never updates
itself from upstream's releases, which are signed with another key.

## Taking upstream's changes

    git fetch upstream && git merge upstream/main
    ./build.sh --generic && tools/check-android7.sh

`tools/check-android7.sh` lists every call in the APK that needs more than Android 7.0 and compares the list with
`tools/android7-api-baseline.txt`, where each one is guarded. A new line is a call that can crash on Android 7: guard
it as above, then `tools/check-android7.sh --update`. Also read the new shell commands in `HomeMode` whose output is
checked: Android 7's `cmd` and `pm` can answer differently from Android 8's.
