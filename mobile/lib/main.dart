import 'package:flutter/material.dart';

import 'core/api_client.dart';
import 'core/theme.dart';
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
    this.themeController,
    this.checkSavedSession = true,
    this.useGoogleFonts = true,
  });

  final ApiClient? apiClient;
  final ThemeController? themeController;
  final bool checkSavedSession;
  final bool useGoogleFonts;

  @override
  State<FleetDispatchApp> createState() => _FleetDispatchAppState();
}

class _FleetDispatchAppState extends State<FleetDispatchApp> {
  late final ApiClient _apiClient =
      widget.apiClient ?? ApiClient(tokenStorage: TokenStorage());
  late final ThemeController _themeController =
      widget.themeController ?? ThemeController();
  UserProfile? _profile;
  bool _bootstrapping = true;

  @override
  void initState() {
    super.initState();
    _themeController.loadSaved();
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
    return ListenableBuilder(
      listenable: _themeController,
      builder: (context, _) {
        return MaterialApp(
          title: 'Fleet Dispatch',
          debugShowCheckedModeBanner: false,
          theme: buildFleetTheme(
            _themeController.palette,
            _themeController.font,
            brightness: Brightness.light,
            useGoogleFonts: widget.useGoogleFonts,
          ),
          darkTheme: buildFleetTheme(
            _themeController.palette,
            _themeController.font,
            brightness: Brightness.dark,
            useGoogleFonts: widget.useGoogleFonts,
          ),
          themeMode: _themeController.mode,
          home: _bootstrapping
              ? const Scaffold(body: Center(child: CircularProgressIndicator()))
              : _profile == null
                  ? LoginScreen(
                      apiClient: _apiClient,
                      themeController: _themeController,
                      onAuthenticated: (profile) =>
                          setState(() => _profile = profile),
                    )
                  : HomeScreen(
                      apiClient: _apiClient,
                      themeController: _themeController,
                      initialProfile: _profile!,
                      onSignedOut: () => setState(() => _profile = null),
                    ),
        );
      },
    );
  }
}
