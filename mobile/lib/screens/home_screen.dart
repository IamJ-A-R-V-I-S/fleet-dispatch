import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../core/models.dart';
import '../core/push_service.dart';
import '../core/theme.dart';
import '../widgets/theme_picker_sheet.dart';
import '../widgets/truck_hero_animation.dart';
import 'loads_screen.dart';
import 'offers_screen.dart';
import 'trips_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    super.key,
    required this.apiClient,
    required this.themeController,
    required this.initialProfile,
    required this.onSignedOut,
    this.autoFetch = true,
  });

  final ApiClient apiClient;
  final ThemeController themeController;
  final UserProfile initialProfile;
  final VoidCallback onSignedOut;
  final bool autoFetch;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late UserProfile _profile = widget.initialProfile;
  late final PushService _pushService = PushService(apiClient: widget.apiClient);
  List<LoadItem> _loads = const [];
  List<OfferItem> _offers = const [];
  List<TripItem> _trips = const [];
  bool _loading = false;
  String? _busyId;
  int _tabIndex = 0;
  String? _error;

  bool get _isDriver => _profile.role == 'driver';
  bool get _isShipper => _profile.role == 'shipper' || _profile.role == 'admin';

  @override
  void initState() {
    super.initState();
    if (widget.autoFetch) {
      _refreshAll();
      _pushService.initAndRegister(
        onForegroundMessage: (title, body) {
          if (!mounted) return;
          _snack(body.isEmpty ? title : '$title: $body');
        },
      );
    }
  }

  @override
  void dispose() {
    _pushService.dispose();
    super.dispose();
  }

  Future<void> _refreshAll() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        widget.apiClient.getMe(),
        widget.apiClient.listLoads(),
        widget.apiClient.listOffers(),
        widget.apiClient.listTrips(),
      ]);
      if (!mounted) return;
      setState(() {
        _profile = results[0] as UserProfile;
        _loads = results[1] as List<LoadItem>;
        _offers = results[2] as List<OfferItem>;
        _trips = results[3] as List<TripItem>;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 401) {
        await widget.apiClient.signOut();
        widget.onSignedOut();
        return;
      }
      setState(() => _error = e.message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Network error: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _postLoad() async {
    final created = await showPostLoadSheet(context, widget.apiClient);
    if (!mounted || !created) return;
    _snack('Load published.');
    await _refreshAll();
    if (mounted) setState(() => _tabIndex = 1);
  }

  Future<void> _acceptOffer(String offerId) async {
    setState(() => _busyId = offerId);
    try {
      await widget.apiClient.acceptOffer(offerId);
      if (!mounted) return;
      _snack('Offer accepted — trip confirmed.');
      await _refreshAll();
      if (mounted) setState(() => _tabIndex = 3);
    } on ApiException catch (e) {
      if (!mounted) return;
      _snack(e.message, isError: true);
    } finally {
      if (mounted) setState(() => _busyId = null);
    }
  }

  Future<void> _declineOffer(String offerId) async {
    setState(() => _busyId = offerId);
    try {
      await widget.apiClient.declineOffer(offerId);
      if (!mounted) return;
      _snack('Offer declined.');
      await _refreshAll();
    } on ApiException catch (e) {
      if (!mounted) return;
      _snack(e.message, isError: true);
    } finally {
      if (mounted) setState(() => _busyId = null);
    }
  }

  Future<void> _updateTripStatus(String tripId, String nextStatus) async {
    setState(() => _busyId = tripId);
    try {
      await widget.apiClient.updateTripStatus(tripId, nextStatus);
      if (!mounted) return;
      _snack('Trip updated to ${nextStatus.replaceAll('_', ' ')}.');
      await _refreshAll();
    } on ApiException catch (e) {
      if (!mounted) return;
      _snack(e.message, isError: true);
    } finally {
      if (mounted) setState(() => _busyId = null);
    }
  }

  void _snack(String msg, {bool isError = false}) {
    final scheme = Theme.of(context).colorScheme;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg),
        backgroundColor: isError ? scheme.errorContainer : scheme.surface,
      ),
    );
  }

  Future<void> _signOut() async {
    await widget.apiClient.signOut();
    if (!mounted) return;
    widget.onSignedOut();
  }

  @override
  Widget build(BuildContext context) {
    final body = switch (_tabIndex) {
      1 => LoadsTab(
          loads: _loads,
          isShipper: _isShipper,
          loading: _loading,
          onRefresh: _refreshAll,
          onPostLoad: _postLoad,
        ),
      2 => OffersTab(
          offers: _offers,
          isDriver: _isDriver,
          loading: _loading,
          busyId: _busyId,
          onRefresh: _refreshAll,
          onAccept: _acceptOffer,
          onDecline: _declineOffer,
        ),
      3 => TripsTab(
          trips: _trips,
          isDriver: _isDriver,
          isShipper: _isShipper,
          loading: _loading,
          busyId: _busyId,
          onRefresh: _refreshAll,
          onUpdateStatus: _updateTripStatus,
        ),
      _ => _buildDashboard(context),
    };

    return Scaffold(
      appBar: AppBar(
        title: const Text('Fleet Dispatch'),
        actions: [
          IconButton(
            onPressed: widget.themeController.toggleMode,
            tooltip: widget.themeController.isDark
                ? 'Switch to light mode'
                : 'Switch to dark mode',
            icon: Icon(
              widget.themeController.isDark
                  ? Icons.light_mode_outlined
                  : Icons.dark_mode_outlined,
            ),
          ),
          IconButton(
            onPressed: () =>
                showThemePickerSheet(context, widget.themeController),
            tooltip: 'Theme & Font',
            icon: const Icon(Icons.palette_outlined),
          ),
          IconButton(
            onPressed: _loading ? null : _refreshAll,
            tooltip: 'Refresh',
            icon: _loading
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.refresh),
          ),
          IconButton(
            onPressed: _signOut,
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: body,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.space_dashboard_outlined),
            selectedIcon: Icon(Icons.space_dashboard),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.inventory_2_outlined),
            selectedIcon: Icon(Icons.inventory_2),
            label: 'Loads',
          ),
          NavigationDestination(
            icon: Icon(Icons.local_offer_outlined),
            selectedIcon: Icon(Icons.local_offer),
            label: 'Offers',
          ),
          NavigationDestination(
            icon: Icon(Icons.route_outlined),
            selectedIcon: Icon(Icons.route),
            label: 'Trips',
          ),
        ],
      ),
    );
  }

  Widget _buildDashboard(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final displayName =
        _profile.fullName.isEmpty ? _profile.phone : _profile.fullName;
    final pendingOffers = _offers.where((o) => o.status == 'pending').length;
    final activeTrips = _trips
        .where((t) => t.tripStatus != 'completed' && t.tripStatus != 'cancelled')
        .length;

    return RefreshIndicator(
      onRefresh: _refreshAll,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          Stack(
            children: [
              const TruckHeroAnimation(height: 150, compact: true),
              Positioned(
                left: 16,
                top: 14,
                right: 16,
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            _profile.role.toUpperCase(),
                            style: theme.textTheme.labelSmall?.copyWith(
                              color: scheme.secondary,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 1.1,
                            ),
                          ),
                          Text(
                            displayName,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: theme.textTheme.titleLarge?.copyWith(
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Card(
              color: scheme.errorContainer,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(_error!, style: TextStyle(color: scheme.onErrorContainer)),
              ),
            ),
          ],
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: _StatCard(
                  label: _isDriver ? 'Pending Offers' : 'Loads',
                  value: _isDriver ? '$pendingOffers' : '${_loads.length}',
                  icon: _isDriver
                      ? Icons.local_offer_outlined
                      : Icons.inventory_2_outlined,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _StatCard(
                  label: 'Active Trips',
                  value: '$activeTrips',
                  icon: Icons.route_outlined,
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          Text(
            'Quick actions',
            style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          GridView.count(
            crossAxisCount: 2,
            crossAxisSpacing: 12,
            mainAxisSpacing: 12,
            childAspectRatio: 1.35,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            children: _isDriver
                ? [
                    _ActionTile(
                      icon: Icons.inbox_outlined,
                      title: 'Offer Inbox',
                      subtitle: '$pendingOffers pending',
                      onTap: () => setState(() => _tabIndex = 2),
                    ),
                    _ActionTile(
                      icon: Icons.local_shipping_outlined,
                      title: 'Active Trip',
                      subtitle: '$activeTrips in progress',
                      onTap: () => setState(() => _tabIndex = 3),
                    ),
                    _ActionTile(
                      icon: Icons.inventory_2_outlined,
                      title: 'Open Loads',
                      subtitle: '${_loads.length} available',
                      onTap: () => setState(() => _tabIndex = 1),
                    ),
                    _ActionTile(
                      icon: Icons.palette_outlined,
                      title: 'Theme & Font',
                      subtitle: widget.themeController.palette.label,
                      onTap: () =>
                          showThemePickerSheet(context, widget.themeController),
                    ),
                  ]
                : [
                    _ActionTile(
                      icon: Icons.add_box_outlined,
                      title: 'Post Load',
                      subtitle: 'New freight job',
                      onTap: _postLoad,
                    ),
                    _ActionTile(
                      icon: Icons.list_alt_outlined,
                      title: 'My Loads',
                      subtitle: '${_loads.length} total',
                      onTap: () => setState(() => _tabIndex = 1),
                    ),
                    _ActionTile(
                      icon: Icons.local_offer_outlined,
                      title: 'Offers',
                      subtitle: '$pendingOffers pending',
                      onTap: () => setState(() => _tabIndex = 2),
                    ),
                    _ActionTile(
                      icon: Icons.route_outlined,
                      title: 'Active Trips',
                      subtitle: '$activeTrips running',
                      onTap: () => setState(() => _tabIndex = 3),
                    ),
                  ],
          ),
        ],
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(9),
              decoration: BoxDecoration(
                color: scheme.primaryContainer,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: scheme.primary, size: 22),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    value,
                    style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                  ),
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: scheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ActionTile extends StatelessWidget {
  const _ActionTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, color: scheme.primary, size: 26),
              const SizedBox(height: 8),
              Text(
                title,
                style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
              ),
              Text(
                subtitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: scheme.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
