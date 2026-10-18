import 'package:flutter/material.dart';

void main() {
  runApp(const FleetDispatchApp());
}

class FleetDispatchApp extends StatelessWidget {
  const FleetDispatchApp({super.key});

  @override
  Widget build(BuildContext context) {
    const roleLabel = String.fromEnvironment('APP_ROLE', defaultValue: 'shipper');
    return MaterialApp(
      title: 'Fleet Dispatch',
      theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
      home: Scaffold(
        appBar: AppBar(title: const Text('Fleet Dispatch')),
        body: Center(
          child: Text('Starter shell — $roleLabel flavour; product flows not implemented.'),
        ),
      ),
    );
  }
}
