import 'package:fleet_dispatch/core/api_client.dart';
import 'package:fleet_dispatch/core/theme.dart';
import 'package:fleet_dispatch/core/token_storage.dart';
import 'package:fleet_dispatch/main.dart';
import 'package:fleet_dispatch/screens/home_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('renders animated truck landing, role cards, and toggles dark/light mode',
      (WidgetTester tester) async {
    final themeController = ThemeController(persist: false);
    await tester.pumpWidget(
      FleetDispatchApp(
        apiClient: ApiClient(
          tokenStorage: TokenStorage(),
          baseUrl: 'http://127.0.0.1:8080',
        ),
        themeController: themeController,
        checkSavedSession: false,
        useGoogleFonts: false,
      ),
    );

    expect(find.text('FLEET DISPATCH'), findsOneWidget);
    expect(find.text('Move freight.\nStay in control.'), findsOneWidget);
    expect(find.text('Shipper'), findsOneWidget);
    expect(find.text('Driver'), findsOneWidget);
    expect(find.text('Sign In'), findsOneWidget);
    expect(themeController.mode, ThemeMode.dark);

    await themeController.toggleMode();
    await tester.pump();
    expect(themeController.mode, ThemeMode.light);

    await themeController.setPalette(AppPalette.highwayAmber);
    await tester.pump();
    expect(themeController.palette, AppPalette.highwayAmber);
    expect(find.byTooltip('Theme & Font'), findsOneWidget);
  });

  testWidgets('renders driver dashboard with live tabs',
      (WidgetTester tester) async {
    final themeController = ThemeController(persist: false);
    await tester.pumpWidget(
      MaterialApp(
        theme: buildFleetTheme(
          themeController.palette,
          themeController.font,
          useGoogleFonts: false,
        ),
        home: HomeScreen(
          apiClient: ApiClient(
            tokenStorage: TokenStorage(),
            baseUrl: 'http://127.0.0.1:8080',
          ),
          themeController: themeController,
          initialProfile: const UserProfile(
            id: 'user-1',
            phone: '+919876543210',
            fullName: 'Ravi Kumar',
            role: 'driver',
            isActive: true,
          ),
          onSignedOut: () {},
          autoFetch: false,
        ),
      ),
    );

    expect(find.text('Ravi Kumar'), findsOneWidget);
    expect(find.text('Offer Inbox'), findsOneWidget);
    expect(find.text('Loads'), findsOneWidget);
    expect(find.text('Offers'), findsOneWidget);
    expect(find.text('Trips'), findsOneWidget);
  });
}
