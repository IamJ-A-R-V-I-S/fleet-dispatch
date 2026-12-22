import 'package:flutter/material.dart';

import 'core/api_client.dart';
import 'core/token_storage.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';

void main() {
  runApp(const FleetDispatchApp());
}

class FleetDispatchApp extends StatefulWidget {
  const FleetDispatchApp({
    super.key,
    this.apiClient,
    this.checkSavedSession = true,
  });

  final ApiClient? apiClient;
  final bool checkSavedSession;

  @override
  State<FleetDispatchApp> createState() => _FleetDispatchAppState();
}

class _FleetDispatchAppState extends State<FleetDispatchApp> {
  late final ApiClient _apiClient =
      widget.apiClient ?? ApiClient(tokenStorage: TokenStorage());
  UserProfile? _profile;
  bool _bootstrapping = true;

  @override
  void initState() {
    super.initState();
    if (widget.checkSavedSession) {
      _restoreSession();
    } else {
      _bootstrapping = false;
    }
  }

  Future<void> _restoreSession() async {
    try {
      final profile = await _apiClient.getMe();
      if (!mounted) return;
      setState(() {
        _profile = profile;
        _bootstrapping = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _bootstrapping = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Fleet Dispatch',
      theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
      home: _bootstrapping
          ? const Scaffold(body: Center(child: CircularProgressIndicator()))
          : _profile == null
              ? LoginScreen(
                  apiClient: _apiClient,
                  onAuthenticated: (profile) =>
                      setState(() => _profile = profile),
                )
              : HomeScreen(
                  apiClient: _apiClient,
                  initialProfile: _profile!,
                  onSignedOut: () => setState(() => _profile = null),
                ),
    );
  }
}
