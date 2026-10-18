# Mobile app shell

This is a placeholder for one Flutter application with `shipper` and `driver` build flavours. The native Android/iOS runner directories and release signing are not generated/configured yet.

1. Install the Flutter stable SDK and platform toolchains.
2. Review `docs/MOBILE_SETUP.md`.
3. From this directory, run `flutter create --platforms=android,ios --org in.yourcompany .` with the real reverse-domain organization, then configure the two native flavours in a separate reviewed change.
4. Run `flutter pub get` and `flutter test`.

`APP_ROLE` in the starter screen is display-only. Authorization must come from the API's role claim; it is not safe to grant access based on a client-side switch.
