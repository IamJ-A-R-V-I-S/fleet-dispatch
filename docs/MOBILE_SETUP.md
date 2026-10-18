# Mobile setup — one Flutter app, two flavours

The mobile repository starts intentionally small. Install Flutter (stable), Android Studio/SDK, and Xcode on macOS if building iOS. Use a single app package with shipper/driver build flavours; build configuration and signing are not yet complete.

## Create platform runners

From `mobile/`, after installing Flutter:

```bash
flutter create --platforms=android,ios --org in.yourcompany .
flutter pub get
flutter test
```

Replace `in.yourcompany` with the organisation's reverse-domain ID before the first release. Review the generated files before committing them.

## Flavour rules

- Configure Android `shipper` and `driver` product flavours (and matching iOS schemes) in a deliberate, reviewed change.
- The app's visible role is not an authorization control; the API authorizes the role claim in its access token.
- Shipper accounts must never request location permission.
- Driver tracking starts only when the driver starts an active trip and uses a foreground service. Do not add `ACCESS_BACKGROUND_LOCATION`.
- Android 13+ notification permission must be handled before starting the location foreground service. Validate on Android 14 and a low-end OEM phone, not only an emulator.
- Keep local actions replay-safe; use client-generated UUIDs and reconcile conflicts from server state.
- Generate the Dart API client from the API's OpenAPI contract once the contract stabilizes; do not hand-maintain duplicate API models.

The visible screen in `lib/main.dart` is only a placeholder, not a trip/dispatch UI.
