import 'package:flutter/material.dart';

import '../core/models.dart';

class OffersTab extends StatelessWidget {
  const OffersTab({
    super.key,
    required this.offers,
    required this.isDriver,
    required this.loading,
    required this.busyId,
    required this.onRefresh,
    required this.onAccept,
    required this.onDecline,
  });

  final List<OfferItem> offers;
  final bool isDriver;
  final bool loading;
  final String? busyId;
  final Future<void> Function() onRefresh;
  final ValueChanged<String> onAccept;
  final ValueChanged<String> onDecline;

  String _expiryLabel(DateTime expiresAt) {
    final diff = expiresAt.difference(DateTime.now().toUtc());
    if (diff.isNegative) return 'Expired';
    if (diff.inMinutes >= 60) return '${diff.inHours}h ${diff.inMinutes % 60}m left';
    return '${diff.inMinutes}m ${diff.inSeconds % 60}s left';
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
            isDriver ? 'Offer Inbox (${offers.length})' : 'Sent Offers (${offers.length})',
            style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 12),
          if (loading && offers.isEmpty)
            const Padding(
              padding: EdgeInsets.all(40),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (offers.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Icon(Icons.local_offer_outlined, size: 40, color: scheme.onSurfaceVariant),
                    const SizedBox(height: 10),
                    Text(
                      isDriver ? 'No offers yet' : 'No offers created yet',
                      style: theme.textTheme.titleSmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Pull down to refresh offer updates.',
                      style: theme.textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            )
          else
            ...offers.map((offer) {
              final pending = offer.status == 'pending';
              final isBusy = busyId == offer.id;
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
                              '₹${offer.quotedAmountInr}',
                              style: theme.textTheme.headlineSmall?.copyWith(
                                fontWeight: FontWeight.w700,
                                color: scheme.primary,
                              ),
                            ),
                            const Spacer(),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                              decoration: BoxDecoration(
                                color: scheme.primaryContainer,
                                borderRadius: BorderRadius.circular(20),
                              ),
                              child: Text(
                                offer.status.toUpperCase(),
                                style: theme.textTheme.labelSmall?.copyWith(
                                  color: scheme.secondary,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Load ${offer.loadId.substring(0, 8)}  •  ${_expiryLabel(offer.expiresAt)}',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: scheme.onSurfaceVariant,
                          ),
                        ),
                        if (isDriver && pending) ...[
                          const SizedBox(height: 14),
                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: isBusy ? null : () => onDecline(offer.id),
                                  child: const Text('Decline'),
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: FilledButton(
                                  onPressed: isBusy ? null : () => onAccept(offer.id),
                                  child: isBusy
                                      ? const SizedBox(
                                          width: 18,
                                          height: 18,
                                          child: CircularProgressIndicator(strokeWidth: 2),
                                        )
                                      : const Text('Accept Job'),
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
