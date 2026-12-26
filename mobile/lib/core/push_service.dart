import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import 'api_client.dart';

class PushService {
  PushService({required this.apiClient});

  final ApiClient apiClient;
  StreamSubscription<String>? _tokenSub;
  StreamSubscription<RemoteMessage>? _msgSub;
  bool _initialized = false;

  Future<String?> initAndRegister({
    void Function(String title, String body)? onForegroundMessage,
  }) async {
    if (_initialized || kIsWeb) return null;
    try {
      if (Firebase.apps.isEmpty) {
        await Firebase.initializeApp();
      }
      final messaging = FirebaseMessaging.instance;
      await messaging.requestPermission();

      final token = await messaging.getToken();
      if (token != null && token.isNotEmpty) {
        await apiClient.registerFcmToken(token);
      }

      _tokenSub ??= messaging.onTokenRefresh.listen((newToken) {
        if (newToken.isNotEmpty) {
          apiClient.registerFcmToken(newToken).catchError((_) {});
        }
      });

      _msgSub ??= FirebaseMessaging.onMessage.listen((message) {
        final title = message.notification?.title ?? 'Fleet Dispatch';
        final body = message.notification?.body ?? '';
        if (onForegroundMessage != null) {
          onForegroundMessage(title, body);
        }
      });

      _initialized = true;
      return token;
    } catch (_) {
      // Safe no-op until google-services.json is added.
      return null;
    }
  }

  void dispose() {
    _tokenSub?.cancel();
    _msgSub?.cancel();
  }
}
