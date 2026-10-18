import 'package:flutter_test/flutter_test.dart';
import 'package:fleet_dispatch/main.dart';
import 'package:flutter/material.dart';

void main() {
  testWidgets('starter shell renders', (WidgetTester tester) async {
    await tester.pumpWidget(const FleetDispatchApp());
    expect(find.text('Fleet Dispatch'), findsOneWidget);
    expect(find.textContaining('product flows not implemented'), findsOneWidget);
  });
}
