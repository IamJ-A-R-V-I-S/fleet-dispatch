class AppConfig {
  const AppConfig._();

  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8080',
  );

  static const String appRole = String.fromEnvironment(
    'APP_ROLE',
    defaultValue: 'shipper',
  );
}
