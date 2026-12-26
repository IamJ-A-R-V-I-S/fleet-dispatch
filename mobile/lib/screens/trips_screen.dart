import 'package:flutter/material.dart';

import '../core/models.dart';

class TripsTab extends StatelessWidget {
  const TripsTab({
    super.key,
    required this.trips,
    required this.isDriver,
    required this.isShipper,
    required this.loading,
    required this.busyId,
    required this.onRefresh,
    required this.onUpdateStatus,
  });

  final List<TripItem> trips;
  final bool isDriver;
  final bool isShipper;
  final bool loading;
  final String? busyId;
  final Future<void> Function() onRefresh;
  final void Function(String tripId, String nextStatus) onUpdateStatus;

  static const _steps = [
    'confirmed',
    'pickup_arrived',
    'in_transit',
    'delivered',
    'completed',
  ];

  (String, String)? _nextDriverAction(String status) {
    switch (status) {
      case 'confirmed':
        return ('pickup_arrived', 'Arrived at Pickup');
      case 'pickup_arrived':
        return ('in_transit', 'Start Transit');
      case 'in_transit':
        return ('delivered', 'Mark Delivered');
      case 'delivered':
        return ('completed', 'Complete Trip');
      default:
        return null;
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          Text(
            'Trips (${trips.length})',
            style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 12),
          if (loading && trips.isEmpty)
            const Padding(
              padding: EdgeInsets.all(40),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (trips.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Icon(Icons.route_outlined, size: 40, color: scheme.onSurfaceVariant),
                    const SizedBox(height: 10),
                    Text('No trips yet', style: theme.textTheme.titleSmall),
                    const SizedBox(height: 4),
                    Text(
                      'Accepted offers automatically become active trips.',
                      style: theme.textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            )
          else
            ...trips.map((trip) {
              final stepIndex = _steps.indexOf(trip.tripStatus);
              final progress = stepIndex < 0 ? 0.0 : (stepIndex + 1) / _steps.length;
              final nextAction = isDriver ? _nextDriverAction(trip.tripStatus) : null;
              final canCancel =
                  isShipper && (trip.tripStatus == 'confirmed' || trip.tripStatus == 'pickup_arrived');
              final isBusy = busyId == trip.id;

              return Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              '₹${trip.quotedAmountInr}',
                              style: theme.textTheme.titleLarge?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            const Spacer(),
                            _Badge(
                              label: trip.tripStatus.replaceAll('_', ' ').toUpperCase(),
                              color: scheme.primary,
                            ),
                            const SizedBox(width: 6),
                            _Badge(
                              label: trip.settlementStatus.toUpperCase(),
                              color: trip.settlementStatus == 'paid'
                                  ? Colors.greenAccent
                                  : scheme.tertiary,
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Trip ${trip.id.substring(0, 8)}  •  Load ${trip.loadId.substring(0, 8)}',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: scheme.onSurfaceVariant,
                          ),
                        ),
                        if (trip.tripStatus != 'cancelled') ...[
                          const SizedBox(height: 12),
                          ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: LinearProgressIndicator(
                              value: progress,
                              minHeight: 7,
                              backgroundColor: scheme.secondaryContainer,
                            ),
                          ),
                        ],
                        if (nextAction != null || canCancel) ...[
                          const SizedBox(height: 14),
                          Row(
                            children: [
                              if (canCancel)
                                OutlinedButton(
                                  onPressed: isBusy
                                      ? null
                                      : () => onUpdateStatus(trip.id, 'cancelled'),
                                  child: const Text('Cancel Trip'),
                                ),
                              if (nextAction != null)
                                Expanded(
                                  child: FilledButton(
                                    onPressed: isBusy
                                        ? null
                                        : () => onUpdateStatus(trip.id, nextAction.$1),
                                    child: isBusy
                                        ? const SizedBox(
                                            width: 18,
                                            height: 18,
                                            child: CircularProgressIndicator(strokeWidth: 2),
                                          )
                                        : Text(nextAction.$2),
                                  ),
                                ),
                            ],
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              );
            }),
        ],
      ),
    );
  }
}

class _Badge extends StatelessWidget {
  const _Badge({required this.label, required this.color});

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.16),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withValues(alpha: 0.45)),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: color,
              fontWeight: FontWeight.w700,
            ),
      ),
    );
  }
}
