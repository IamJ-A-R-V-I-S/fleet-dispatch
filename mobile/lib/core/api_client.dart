import 'dart:convert';

import 'package:http/http.dart' as http;

import 'config.dart';
import 'models.dart';
import 'token_storage.dart';

class ApiException implements Exception {
  const ApiException(this.statusCode, this.message);

  final int statusCode;
  final String message;

  @override
  String toString() => message;
}

class OtpRequestResult {
  const OtpRequestResult({
    required this.expiresInSeconds,
    this.debugCode,
  });

  final int expiresInSeconds;
  final String? debugCode;
}

class UserProfile {
  const UserProfile({
    required this.id,
    required this.phone,
    required this.fullName,
    required this.role,
    required this.isActive,
  });

  final String id;
  final String phone;
  final String fullName;
  final String role;
  final bool isActive;

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id'] as String,
      phone: json['phone'] as String,
      fullName: (json['full_name'] as String?) ?? '',
      role: json['role'] as String,
      isActive: (json['is_active'] as bool?) ?? true,
    );
  }
}

class ApiClient {
  ApiClient({
    required TokenStorage tokenStorage,
    http.Client? httpClient,
    String? baseUrl,
  })  : _tokenStorage = tokenStorage,
        _http = httpClient ?? http.Client(),
        baseUrl = baseUrl ?? AppConfig.apiBaseUrl;

  final TokenStorage _tokenStorage;
  final http.Client _http;
  final String baseUrl;

  Uri _uri(String path) => Uri.parse('$baseUrl$path');

  Map<String, String> _headers({String? accessToken}) => {
        'Content-Type': 'application/json',
        if (accessToken != null) 'Authorization': 'Bearer $accessToken',
      };

  String _extractError(http.Response res) {
    try {
      final decoded = jsonDecode(res.body);
      if (decoded is Map<String, dynamic> && decoded['detail'] != null) {
        return decoded['detail'].toString();
      }
    } catch (_) {}
    return 'Request failed (HTTP ${res.statusCode})';
  }

  Future<OtpRequestResult> requestOtp(String phone) async {
    final res = await _http.post(
      _uri('/v1/auth/request-otp'),
      headers: _headers(),
      body: jsonEncode({'phone': phone.trim()}),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    return OtpRequestResult(
      expiresInSeconds: (data['expires_in_seconds'] as num).toInt(),
      debugCode: data['debug_code'] as String?,
    );
  }

  Future<TokenPair> verifyOtp({
    required String phone,
    required String code,
    required String role,
    String fullName = '',
  }) async {
    final res = await _http.post(
      _uri('/v1/auth/verify-otp'),
      headers: _headers(),
      body: jsonEncode({
        'phone': phone.trim(),
        'code': code.trim(),
        'role': role,
        'full_name': fullName.trim(),
      }),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final pair = TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    await _tokenStorage.save(pair);
    return pair;
  }

  Future<TokenPair> signupWithPassword({
    required String phone,
    required String password,
    required String role,
    String fullName = '',
  }) async {
    final res = await _http.post(
      _uri('/v1/auth/signup'),
      headers: _headers(),
      body: jsonEncode({
        'phone': phone.trim(),
        'password': password,
        'role': role,
        'full_name': fullName.trim(),
      }),
    );
    if (res.statusCode != 201) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final pair = TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    await _tokenStorage.save(pair);
    return pair;
  }

  Future<TokenPair> loginWithPassword({
    required String phone,
    required String password,
  }) async {
    final res = await _http.post(
      _uri('/v1/auth/login'),
      headers: _headers(),
      body: jsonEncode({
        'phone': phone.trim(),
        'password': password,
      }),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final pair = TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    await _tokenStorage.save(pair);
    return pair;
  }

  Future<bool> refreshSession() async {
    final refresh = await _tokenStorage.readRefreshToken();
    if (refresh == null || refresh.isEmpty) {
      return false;
    }
    final res = await _http.post(
      _uri('/v1/auth/refresh'),
      headers: _headers(),
      body: jsonEncode({'refresh_token': refresh}),
    );
    if (res.statusCode != 200) {
      await _tokenStorage.clear();
      return false;
    }
    final pair = TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    await _tokenStorage.save(pair);
    return true;
  }

  Future<http.Response> _authedRequest(
    Future<http.Response> Function(Map<String, String> headers) send,
  ) async {
    var access = await _tokenStorage.readAccessToken();
    if (access == null || access.isEmpty) {
      throw const ApiException(401, 'Not signed in');
    }
    var res = await send(_headers(accessToken: access));
    if (res.statusCode == 401 && await refreshSession()) {
      access = await _tokenStorage.readAccessToken();
      res = await send(_headers(accessToken: access));
    }
    return res;
  }

  Future<UserProfile> getMe() async {
    final res = await _authedRequest(
      (headers) => _http.get(_uri('/v1/auth/me'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    return UserProfile.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<List<LoadItem>> listLoads() async {
    final res = await _authedRequest(
      (headers) => _http.get(_uri('/v1/loads'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final list = jsonDecode(res.body) as List<dynamic>;
    return list
        .map((e) => LoadItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<LoadItem> createLoad({
    required String pickupAddress,
    required String dropAddress,
    required double distanceKm,
    required String vehicleType,
    required String cargoDescription,
    required double weightTons,
    required DateTime scheduledPickupAt,
    double pickupLat = 22.5726,
    double pickupLng = 88.3639,
    double dropLat = 23.5204,
    double dropLng = 87.3119,
  }) async {
    final payload = jsonEncode({
      'pickup_address': pickupAddress.trim(),
      'pickup_lat': pickupLat,
      'pickup_lng': pickupLng,
      'drop_address': dropAddress.trim(),
      'drop_lat': dropLat,
      'drop_lng': dropLng,
      'distance_km': distanceKm,
      'vehicle_type': vehicleType.trim(),
      'cargo_description': cargoDescription.trim(),
      'weight_tons': weightTons,
      'scheduled_pickup_at': scheduledPickupAt.toUtc().toIso8601String(),
    });
    final res = await _authedRequest(
      (headers) => _http.post(_uri('/v1/loads'), headers: headers, body: payload),
    );
    if (res.statusCode != 201) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    return LoadItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<List<OfferItem>> listOffers() async {
    final res = await _authedRequest(
      (headers) => _http.get(_uri('/v1/offers'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final list = jsonDecode(res.body) as List<dynamic>;
    return list
        .map((e) => OfferItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<TripItem> acceptOffer(String offerId) async {
    final res = await _authedRequest(
      (headers) => _http.post(_uri('/v1/offers/$offerId/accept'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    return TripItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<OfferItem> declineOffer(String offerId) async {
    final res = await _authedRequest(
      (headers) =>
          _http.post(_uri('/v1/offers/$offerId/decline'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    return OfferItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<List<TripItem>> listTrips() async {
    final res = await _authedRequest(
      (headers) => _http.get(_uri('/v1/trips'), headers: headers),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final list = jsonDecode(res.body) as List<dynamic>;
    return list
        .map((e) => TripItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<TripItem> updateTripStatus(String tripId, String tripStatus) async {
    final res = await _authedRequest(
      (headers) => _http.patch(
        _uri('/v1/trips/$tripId/status'),
        headers: headers,
        body: jsonEncode({'trip_status': tripStatus}),
      ),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    return TripItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<void> registerFcmToken(String fcmToken) async {
    final res = await _authedRequest(
      (headers) => _http.post(
        _uri('/v1/auth/fcm-token'),
        headers: headers,
        body: jsonEncode({'fcm_token': fcmToken}),
      ),
    );
    if (res.statusCode != 200) {
      throw ApiException(res.statusCode, _extractError(res));
    }
  }

  Future<void> signOut() => _tokenStorage.clear();
}
