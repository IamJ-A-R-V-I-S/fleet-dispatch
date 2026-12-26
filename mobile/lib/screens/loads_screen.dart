import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../core/models.dart';

Future<bool> showPostLoadSheet(BuildContext context, ApiClient apiClient) async {
  final saved = await showModalBottomSheet<bool>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (ctx) => _PostLoadSheet(apiClient: apiClient),
  );
  return saved ?? false;
}

class _PostLoadSheet extends StatefulWidget {
  const _PostLoadSheet({required this.apiClient});

  final ApiClient apiClient;

  @override
  State<_PostLoadSheet> createState() => _PostLoadSheetState();
}

class _PostLoadSheetState extends State<_PostLoadSheet> {
  final _pickup = TextEditingController();
  final _drop = TextEditingController();
  final _distance = TextEditingController(text: '170');
  final _cargo = TextEditingController();
  final _weight = TextEditingController(text: '12');
  String _vehicleType = '32ft_container';
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _pickup.dispose();
    _drop.dispose();
    _distance.dispose();
    _cargo.dispose();
    _weight.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final distance = double.tryParse(_distance.text.trim());
    final weight = double.tryParse(_weight.text.trim());
    if (_pickup.text.trim().length < 3 ||
        _drop.text.trim().length < 3 ||
        _cargo.text.trim().length < 2 ||
        distance == null ||
        distance <= 0 ||
        weight == null ||
        weight <= 0) {
      setState(() => _error = 'Fill all fields with valid numbers.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.apiClient.createLoad(
        pickupAddress: _pickup.text,
        dropAddress: _drop.text,
        distanceKm: distance,
        vehicleType: _vehicleType,
        cargoDescription: _cargo.text,
        weightTons: weight,
        scheduledPickupAt: DateTime.now().add(const Duration(hours: 4)),
      );
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Network error: $e');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final bottomInset = MediaQuery.of(context).viewInsets.bottom;
    return Padding(
      padding: EdgeInsets.fromLTRB(20, 4, 20, bottomInset + 24),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Post a Load',
              style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _pickup,
              decoration: const InputDecoration(
                labelText: 'Pickup hub / address',
                prefixIcon: Icon(Icons.trip_origin),
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _drop,
              decoration: const InputDecoration(
                labelText: 'Drop destination',
                prefixIcon: Icon(Icons.location_on_outlined),
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _cargo,
              decoration: const InputDecoration(
                labelText: 'Cargo description',
                hintText: 'Steel coils, FMCG pallets...',
                prefixIcon: Icon(Icons.inventory_2_outlined),
              ),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _distance,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Distance (km)'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: _weight,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Weight (tons)'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: _vehicleType,
              decoration: const InputDecoration(labelText: 'Vehicle type'),
              items: const [
                DropdownMenuItem(value: '32ft_container', child: Text('32ft Container')),
                DropdownMenuItem(value: '20ft_container', child: Text('20ft Container')),
                DropdownMenuItem(value: 'open_14_tyre', child: Text('Open 14-Tyre')),
                DropdownMenuItem(value: 'lcv_14ft', child: Text('LCV 14ft')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _vehicleType = v);
              },
            ),
            if (_error != null) ...[
              const SizedBox(height: 10),
              Text(_error!, style: TextStyle(color: theme.colorScheme.error)),
            ],
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: _saving ? null : _submit,
              icon: _saving
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.publish_rounded),
              label: const Text('Publish Load'),
            ),
          ],
        ),
      ),
    );
  }
}

class LoadsTab extends StatelessWidget {
  const LoadsTab({
    super.key,
    required this.loads,
    required this.isShipper,
    required this.loading,
    required this.onRefresh,
    required this.onPostLoad,
  });

  final List<LoadItem> loads;
  final bool isShipper;
  final bool loading;
  final Future<void> Function() onRefresh;
  final VoidCallback onPostLoad;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  isShipper ? 'My Loads (${loads.length})' : 'Open Loads (${loads.length})',
                  style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                ),
              ),
              if (isShipper)
                FilledButton.icon(
                  onPressed: onPostLoad,
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Post'),
                ),
            ],
          ),
          const SizedBox(height: 12),
          if (loading && loads.isEmpty)
            const Padding(
              padding: EdgeInsets.all(40),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (loads.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Icon(Icons.inventory_2_outlined, size: 40, color: scheme.onSurfaceVariant),
                    const SizedBox(height: 10),
                    Text(
                      isShipper ? 'No loads posted yet' : 'No open loads right now',
                      style: theme.textTheme.titleSmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      isShipper
                          ? 'Tap Post to publish your first freight load.'
                          : 'Pull down to check for new loads.',
                      style: theme.textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            )
          else
            ...loads.map((load) => Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                decoration: BoxDecoration(
                                  color: scheme.primaryContainer,
                                  borderRadius: BorderRadius.circular(20),
                                ),
                                child: Text(
                                  load.status.toUpperCase(),
                                  style: theme.textTheme.labelSmall?.copyWith(
                                    color: scheme.primary,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ),
                              const Spacer(),
                              Text(
                                '${load.distanceKm} km',
                                style: theme.textTheme.labelLarge?.copyWith(
                                  fontWeight: FontWeight.w700,
                                  color: scheme.secondary,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Column(
                                children: [
                                  Icon(Icons.circle, size: 10, color: scheme.primary),
                                  Container(width: 2, height: 22, color: scheme.outline),
                                  Icon(Icons.location_on, size: 14, color: scheme.tertiary),
                                ],
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      load.pickupAddress,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: theme.textTheme.bodyMedium?.copyWith(
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                    const SizedBox(height: 12),
                                    Text(
                                      load.dropAddress,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: theme.textTheme.bodyMedium?.copyWith(
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Wrap(
                            spacing: 8,
                            runSpacing: 6,
                            children: [
                              _MetaPill(icon: Icons.local_shipping_outlined, label: load.vehicleType),
                              _MetaPill(icon: Icons.scale_outlined, label: '${load.weightTons} T'),
                              _MetaPill(icon: Icons.inventory_2_outlined, label: load.cargoDescription),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                )),
        ],
      ),
    );
  }
}

class _MetaPill extends StatelessWidget {
  const _MetaPill({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: scheme.secondaryContainer,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: scheme.onSurfaceVariant),
          const SizedBox(width: 4),
          Text(label, style: Theme.of(context).textTheme.labelSmall),
        ],
      ),
    );
  }
}
