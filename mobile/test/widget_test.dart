import 'package:fleet_dispatch/core/api_client.dart';
import 'package:fleet_dispatch/core/token_storage.dart';
import 'package:fleet_dispatch/main.dart';
import 'package:fleet_dispatch/screens/home_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('renders password and OTP sign-in options when signed out',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      FleetDispatchApp(
        apiClient: ApiClient(
          tokenStorage: TokenStorage(),
          baseUrl: 'http://127.0.0.1:8080',
        ),
        checkSavedSession: false,
      ),
    );

    expect(find.text('Fleet Dispatch'), findsOneWidget);
    expect(find.text('Password'), findsNWidgets(2));
    expect(find.text('OTP'), findsOneWidget);
    expect(find.text('Sign In'), findsOneWidget);

    await tester.tap(find.text('New here? Create account with password'));
    await tester.pump();
    expect(find.text('Create Account'), findsOneWidget);
    expect(find.text('Full name'), findsOneWidget);
  });

  testWidgets('renders driver dashboard home screen',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: HomeScreen(
          apiClient: ApiClient(
            tokenStorage: TokenStorage(),
            baseUrl: 'http://127.0.0.1:8080',
          ),
          initialProfile: const UserProfile(
            id: 'user-1',
            phone: '+919876543210',
            fullName: 'Ravi Kumar',
            role: 'driver',
            isActive: true,
          ),
          onSignedOut: () {},
        ),
      ),
    );

    expect(find.text('Ravi Kumar'), findsOneWidget);
    expect(find.text('Offer Inbox'), findsOneWidget);
    expect(find.text('Active Trip'), findsOneWidget);
    expect(find.text('Pending Offers'), findsOneWidget);
  });
}
