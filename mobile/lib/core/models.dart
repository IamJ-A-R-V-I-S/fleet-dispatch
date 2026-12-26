class LoadItem {
  const LoadItem({
    required this.id,
    required this.shipperId,
    required this.pickupAddress,
    required this.dropAddress,
    required this.distanceKm,
    required this.vehicleType,
    required this.cargoDescription,
    required this.weightTons,
    required this.scheduledPickupAt,
    required this.status,
  });

  final String id;
  final String shipperId;
  final String pickupAddress;
  final String dropAddress;
  final String distanceKm;
  final String vehicleType;
  final String cargoDescription;
  final String weightTons;
  final DateTime scheduledPickupAt;
  final String status;

  factory LoadItem.fromJson(Map<String, dynamic> json) {
    return LoadItem(
      id: json['id'] as String,
      shipperId: json['shipper_id'] as String,
      pickupAddress: json['pickup_address'] as String,
      dropAddress: json['drop_address'] as String,
      distanceKm: json['distance_km'].toString(),
      vehicleType: json['vehicle_type'] as String,
      cargoDescription: json['cargo_description'] as String,
      weightTons: json['weight_tons'].toString(),
      scheduledPickupAt: DateTime.parse(json['scheduled_pickup_at'] as String),
      status: json['status'] as String,
    );
  }
}

class OfferItem {
  const OfferItem({
    required this.id,
    required this.loadId,
    required this.truckId,
    required this.driverId,
    required this.quotedAmountInr,
    required this.quoteBreakdown,
    required this.expiresAt,
    required this.status,
  });

  final String id;
  final String loadId;
  final String truckId;
  final String driverId;
  final String quotedAmountInr;
  final Map<String, dynamic> quoteBreakdown;
  final DateTime expiresAt;
  final String status;

  factory OfferItem.fromJson(Map<String, dynamic> json) {
    return OfferItem(
      id: json['id'] as String,
      loadId: json['load_id'] as String,
      truckId: json['truck_id'] as String,
      driverId: json['driver_id'] as String,
      quotedAmountInr: json['quoted_amount_inr'].toString(),
      quoteBreakdown:
          (json['quote_breakdown'] as Map<String, dynamic>?) ?? const {},
      expiresAt: DateTime.parse(json['expires_at'] as String),
      status: json['status'] as String,
    );
  }
}

class TripItem {
  const TripItem({
    required this.id,
    required this.loadId,
    required this.quotedAmountInr,
    required this.tripStatus,
    required this.settlementStatus,
    this.startedAt,
    this.deliveredAt,
    this.cancelledAt,
  });

  final String id;
  final String loadId;
  final String quotedAmountInr;
  final String tripStatus;
  final String settlementStatus;
  final DateTime? startedAt;
  final DateTime? deliveredAt;
  final DateTime? cancelledAt;

  factory TripItem.fromJson(Map<String, dynamic> json) {
    DateTime? parseOpt(dynamic v) =>
        v == null ? null : DateTime.parse(v as String);
    return TripItem(
      id: json['id'] as String,
      loadId: json['load_id'] as String,
      quotedAmountInr: json['quoted_amount_inr'].toString(),
      tripStatus: json['trip_status'] as String,
      settlementStatus: json['settlement_status'] as String,
      startedAt: parseOpt(json['started_at']),
      deliveredAt: parseOpt(json['delivered_at']),
      cancelledAt: parseOpt(json['cancelled_at']),
    );
  }
}
