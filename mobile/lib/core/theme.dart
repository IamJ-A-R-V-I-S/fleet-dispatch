import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:google_fonts/google_fonts.dart';

// Change these two constants to switch the entire app's palette & font.
const AppPalette kDefaultPalette = AppPalette.dieselTeal;
const AppFont kDefaultFont = AppFont.spaceGrotesk;

enum AppPalette {
  dieselTeal(
    label: 'Diesel Teal',
    primary: Color(0xFF14B8A6),
    secondary: Color(0xFF2DD4BF),
    accent: Color(0xFF38BDF8),
    darkBg: Color(0xFF0B1220),
    darkSurface: Color(0xFF131D31),
    darkElevated: Color(0xFF1B2842),
    darkBorder: Color(0xFF263554),
    lightBg: Color(0xFFF3F7F9),
    lightSurface: Color(0xFFFFFFFF),
    lightElevated: Color(0xFFE6F0F2),
    lightBorder: Color(0xFFCBD5E1),
  ),
  highwayAmber(
    label: 'Highway Amber',
    primary: Color(0xFFF59E0B),
    secondary: Color(0xFFD97706),
    accent: Color(0xFFFB923C),
    darkBg: Color(0xFF0E1015),
    darkSurface: Color(0xFF171B24),
    darkElevated: Color(0xFF222836),
    darkBorder: Color(0xFF2E3647),
    lightBg: Color(0xFFFAF8F5),
    lightSurface: Color(0xFFFFFFFF),
    lightElevated: Color(0xFFF3EFE6),
    lightBorder: Color(0xFFD6D3D1),
  ),
  cargoOrange(
    label: 'Cargo Orange',
    primary: Color(0xFFF97316),
    secondary: Color(0xFFEA580C),
    accent: Color(0xFFFACC15),
    darkBg: Color(0xFF111113),
    darkSurface: Color(0xFF1B1B1F),
    darkElevated: Color(0xFF26262C),
    darkBorder: Color(0xFF36363F),
    lightBg: Color(0xFFFAF7F5),
    lightSurface: Color(0xFFFFFFFF),
    lightElevated: Color(0xFFF3ECE7),
    lightBorder: Color(0xFFD4D4D8),
  ),
  signalGreen(
    label: 'Signal Green',
    primary: Color(0xFF10B981),
    secondary: Color(0xFF059669),
    accent: Color(0xFF22D3EE),
    darkBg: Color(0xFF0C1214),
    darkSurface: Color(0xFF131D20),
    darkElevated: Color(0xFF1B2A2E),
    darkBorder: Color(0xFF263B41),
    lightBg: Color(0xFFF2F8F6),
    lightSurface: Color(0xFFFFFFFF),
    lightElevated: Color(0xFFE3F1EC),
    lightBorder: Color(0xFFCBD5E1),
  );

  const AppPalette({
    required this.label,
    required this.primary,
    required this.secondary,
    required this.accent,
    required this.darkBg,
    required this.darkSurface,
    required this.darkElevated,
    required this.darkBorder,
    required this.lightBg,
    required this.lightSurface,
    required this.lightElevated,
    required this.lightBorder,
  });

  final String label;
  final Color primary;
  final Color secondary;
  final Color accent;
  final Color darkBg;
  final Color darkSurface;
  final Color darkElevated;
  final Color darkBorder;
  final Color lightBg;
  final Color lightSurface;
  final Color lightElevated;
  final Color lightBorder;
}

enum AppFont {
  spaceGrotesk(label: 'Space Grotesk', tag: 'Tech'),
  barlowCondensed(label: 'Barlow Condensed', tag: 'Highway'),
  plusJakartaSans(label: 'Plus Jakarta Sans', tag: 'Clean'),
  jetBrainsMono(label: 'JetBrains Mono', tag: 'Telemetry');

  const AppFont({required this.label, required this.tag});

  final String label;
  final String tag;

  TextTheme applyTo(TextTheme base) {
    switch (this) {
      case AppFont.spaceGrotesk:
        return GoogleFonts.spaceGroteskTextTheme(base);
      case AppFont.barlowCondensed:
        return GoogleFonts.barlowCondensedTextTheme(base);
      case AppFont.plusJakartaSans:
        return GoogleFonts.plusJakartaSansTextTheme(base);
      case AppFont.jetBrainsMono:
        return GoogleFonts.jetBrainsMonoTextTheme(base);
    }
  }
}

class ThemeController extends ChangeNotifier {
  ThemeController({
    AppPalette palette = kDefaultPalette,
    AppFont font = kDefaultFont,
    ThemeMode initialMode = ThemeMode.dark,
    FlutterSecureStorage? storage,
    this.persist = true,
  })  : _palette = palette,
        _font = font,
        _mode = initialMode,
        _storage = storage ?? const FlutterSecureStorage();

  static const _modeKey = 'fleet_theme_mode';
  static const _paletteKey = 'fleet_theme_palette';
  static const _fontKey = 'fleet_theme_font';

  final FlutterSecureStorage _storage;
  final bool persist;
  AppPalette _palette;
  AppFont _font;
  ThemeMode _mode;

  AppPalette get palette => _palette;
  AppFont get font => _font;
  ThemeMode get mode => _mode;
  bool get isDark => _mode == ThemeMode.dark;

  Future<void> loadSaved() async {
    if (!persist) return;
    try {
      final savedMode = await _storage.read(key: _modeKey);
      final savedPalette = await _storage.read(key: _paletteKey);
      final savedFont = await _storage.read(key: _fontKey);
      if (savedMode == 'light') {
        _mode = ThemeMode.light;
      } else if (savedMode == 'dark') {
        _mode = ThemeMode.dark;
      }
      if (savedPalette != null) {
        _palette = AppPalette.values.firstWhere(
          (p) => p.name == savedPalette,
          orElse: () => _palette,
        );
      }
      if (savedFont != null) {
        _font = AppFont.values.firstWhere(
          (f) => f.name == savedFont,
          orElse: () => _font,
        );
      }
      notifyListeners();
    } catch (_) {
      // Ignore storage read errors on first run.
    }
  }

  Future<void> toggleMode() async {
    _mode = isDark ? ThemeMode.light : ThemeMode.dark;
    notifyListeners();
    if (!persist) return;
    try {
      await _storage.write(key: _modeKey, value: isDark ? 'dark' : 'light');
    } catch (_) {}
  }

  Future<void> setPalette(AppPalette palette) async {
    if (_palette == palette) return;
    _palette = palette;
    notifyListeners();
    if (!persist) return;
    try {
      await _storage.write(key: _paletteKey, value: palette.name);
    } catch (_) {}
  }

  Future<void> setFont(AppFont font) async {
    if (_font == font) return;
    _font = font;
    notifyListeners();
    if (!persist) return;
    try {
      await _storage.write(key: _fontKey, value: font.name);
    } catch (_) {}
  }
}

ThemeData buildFleetTheme(
  AppPalette palette,
  AppFont font, {
  Brightness brightness = Brightness.dark,
  bool useGoogleFonts = true,
}) {
  final isDark = brightness == Brightness.dark;
  final bg = isDark ? palette.darkBg : palette.lightBg;
  final surface = isDark ? palette.darkSurface : palette.lightSurface;
  final elevated = isDark ? palette.darkElevated : palette.lightElevated;
  final border = isDark ? palette.darkBorder : palette.lightBorder;
  final onSurface = isDark ? const Color(0xFFF1F5F9) : const Color(0xFF0F172A);
  final muted = isDark ? const Color(0xFF94A3B8) : const Color(0xFF475569);
  final onPrimary = isDark ? const Color(0xFF041016) : Colors.white;

  final scheme = ColorScheme(
    brightness: brightness,
    primary: palette.primary,
    onPrimary: onPrimary,
    primaryContainer: palette.primary.withValues(alpha: isDark ? 0.18 : 0.14),
    onPrimaryContainer: isDark ? palette.secondary : palette.primary,
    secondary: palette.secondary,
    onSecondary: onPrimary,
    secondaryContainer: elevated,
    onSecondaryContainer: onSurface,
    tertiary: palette.accent,
    onTertiary: onPrimary,
    surface: surface,
    onSurface: onSurface,
    onSurfaceVariant: muted,
    outline: border,
    error: isDark ? const Color(0xFFFB7185) : const Color(0xFFBE123C),
    onError: isDark ? const Color(0xFF1F070C) : Colors.white,
    errorContainer: isDark ? const Color(0xFF3F131D) : const Color(0xFFFFE4E6),
    onErrorContainer: isDark ? const Color(0xFFFECDD3) : const Color(0xFF881337),
  );

  final base = ThemeData(
    brightness: brightness,
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: bg,
  );

  final textTheme = (useGoogleFonts ? font.applyTo(base.textTheme) : base.textTheme)
      .apply(bodyColor: onSurface, displayColor: onSurface);

  return base.copyWith(
    textTheme: textTheme,
    appBarTheme: AppBarTheme(
      backgroundColor: bg,
      foregroundColor: onSurface,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
    ),
    cardTheme: CardThemeData(
      color: surface,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(color: border),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: elevated.withValues(alpha: isDark ? 0.65 : 0.55),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: palette.primary, width: 1.5),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: palette.primary,
        foregroundColor: onPrimary,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        textStyle: textTheme.labelLarge?.copyWith(fontWeight: FontWeight.w700),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: onSurface,
        side: BorderSide(color: border),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: surface,
      indicatorColor: palette.primary.withValues(alpha: 0.18),
      surfaceTintColor: Colors.transparent,
      labelTextStyle: WidgetStateProperty.resolveWith((states) {
        final selected = states.contains(WidgetState.selected);
        return textTheme.labelSmall?.copyWith(
          color: selected ? palette.primary : muted,
          fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
        );
      }),
    ),
    bottomSheetTheme: BottomSheetThemeData(
      backgroundColor: surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
    ),
  );
}
