# ClimaSnap IL 3.8.16 (154) emulator checks
Public test repo; source and release APK/AAB are not uploaded. Debug APK is split into 18 blobs, rebuilt and verified against SHA-256 on runner. APK package is com.denisairtech.climasnap.test. No personal data or account credentials.

GitHub Actions runs two independent clean Android 14 (API 34) x86_64 Google APIs Pixel 6 emulators. Core suite uses actual on-device WebView CDP touchscreen events and ADB, and stores screenshots, native launch/foreground evidence, UI XML and logs. Regression uses the supplied 3.8.16 browser regression script adapted to attach to the installed APK WebView; it seeds synthetic local data and simulates some native callbacks/bridges. Mock checks are not actual Drive authentication, purchases, cloud backup or physical HVAC data. Neither suite validates store payment flow, physical hardware, or all Android versions. Failed or unexecuted checkpoints are not passed. Each run retains public test artifacts for three days.

Run from Actions > ClimaSnap Android emulator, or on main when builds/climasnap-3.8.16/ or ci/climasnap/ files change.
