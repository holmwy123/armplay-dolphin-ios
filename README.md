# armplay-dolphin-ios

ArmPlay's build of libretro's Dolphin (GameCube / Wii) for its iPhone app, which can't use JIT.
Upstream is cloned when it builds and `patches/apply.py` changes it (each change must find its place or the build stops).
Run the "Build Dolphin core for iOS" workflow; the result is the `ios-latest` release (`dolphin_libretro_ios.dylib`), which ArmPlay's iOS cores workflow downloads.
Dolphin is GPL-2.0-or-later.
