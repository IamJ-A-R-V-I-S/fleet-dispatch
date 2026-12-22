import 'package:flutter/material.dart';

import '../core/api_client.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    super.key,
    required this.apiClient,
    required this.initialProfile,
    required this.onSignedOut,
  });

  final ApiClient apiClient;
  final UserProfile initialProfile;
  final VoidCallback onSignedOut;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late UserProfile _profile = widget.initialProfile;
  bool _refreshing = false;
  int _tabIndex = 0;
  String? _error;

  bool get _isDriver => _profile.role == 'driver';

  Future<void> _refresh() async {
    setState(() {
      _refreshing = true;
      _error = null;
    });
    try {
      final updated = await widget.apiClient.getMe();
      if (!mounted) return;
      setState(() => _profile = updated);
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 401) {
        await widget.apiClient.signOut();
        widget.onSignedOut();
        return;
      }
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _refreshing = false);
    }
  }

  Future<void> _signOut() async {
    await widget.apiClient.signOut();
    if (!mounted) return;
    widget.onSignedOut();
  }

  void _showComingSoon(String feature) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('$feature is coming in the next step.'),
        duration: const Duration(seconds: 2),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final displayName =
        _profile.fullName.isEmpty ? _profile.phone : _profile.fullName;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Fleet Dispatch'),
        actions: [
          IconButton(
            onPressed: _refreshing ? null : _refresh,
            tooltip: 'Refresh',
            icon: _refreshing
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
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _HeroCard(
              name: displayName,
              phone: _profile.phone,
              role: _profile.role.toUpperCase(),
              isDriver: _isDriver,
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Card(
                color: theme.colorScheme.errorContainer,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text(
                    _error!,
                    style: TextStyle(color: theme.colorScheme.onErrorContainer),
                  ),
                ),
              ),
            ],
            const SizedBox(height: 20),
            Row(
              children: [
                Expanded(
                  child: _StatCard(
                    label: _isDriver ? 'Pending Offers' : 'Open Loads',
                    value: '0',
                    icon: _isDriver
                        ? Icons.local_offer_outlined
                        : Icons.inventory_2_outlined,
                  ),
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: _StatCard(
                    label: 'Active Trips',
                    value: '0',
                    icon: Icons.route_outlined,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
            Text(
              'Quick actions',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 12),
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
                        subtitle: 'View & accept jobs',
                        onTap: () => _showComingSoon('Offer Inbox'),
                      ),
                      _ActionTile(
                        icon: Icons.local_shipping_outlined,
                        title: 'Active Trip',
                        subtitle: 'Update trip status',
                        onTap: () => _showComingSoon('Active Trip'),
                      ),
                      _ActionTile(
                        icon: Icons.account_balance_wallet_outlined,
                        title: 'Earnings',
                        subtitle: 'Trip settlements',
                        onTap: () => _showComingSoon('Earnings'),
                      ),
                      _ActionTile(
                        icon: Icons.badge_outlined,
                        title: 'My Truck',
                        subtitle: 'Assigned vehicle',
                        onTap: () => _showComingSoon('My Truck'),
                      ),
                    ]
                  : [
                      _ActionTile(
                        icon: Icons.add_box_outlined,
                        title: 'Post Load',
                        subtitle: 'Create shipment',
                        onTap: () => _showComingSoon('Post Load'),
                      ),
                      _ActionTile(
                        icon: Icons.list_alt_outlined,
                        title: 'My Loads',
                        subtitle: 'Track requests',
                        onTap: () => _showComingSoon('My Loads'),
                      ),
                      _ActionTile(
                        icon: Icons.local_offer_outlined,
                        title: 'Offers',
                        subtitle: 'Quotes & drivers',
                        onTap: () => _showComingSoon('Offers'),
                      ),
                      _ActionTile(
                        icon: Icons.route_outlined,
                        title: 'Active Trips',
                        subtitle: 'Live progress',
                        onTap: () => _showComingSoon('Active Trips'),
                      ),
                    ],
            ),
            const SizedBox(height: 24),
            Text(
              'Recent activity',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 10),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    Icon(
                      Icons.inbox_rounded,
                      size: 36,
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      _isDriver
                          ? 'No trip offers yet'
                          : 'No loads posted yet',
                      style: theme.textTheme.titleSmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Connected to ${widget.apiClient.baseUrl}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) {
          setState(() => _tabIndex = idx);
          if (idx != 0) {
            _showComingSoon(
              idx == 1
                  ? (_isDriver ? 'Offers' : 'Loads')
                  : 'Trips',
            );
          }
        },
        destinations: [
          const NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(
              _isDriver ? Icons.local_offer_outlined : Icons.inventory_2_outlined,
            ),
            label: _isDriver ? 'Offers' : 'Loads',
          ),
          const NavigationDestination(
            icon: Icon(Icons.route_outlined),
            label: 'Trips',
          ),
        ],
      ),
    );
  }
}

class _HeroCard extends StatelessWidget {
  const _HeroCard({
    required this.name,
    required this.phone,
    required this.role,
    required this.isDriver,
  });

  final String name;
  final String phone;
  final String role;
  final bool isDriver;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [scheme.primary, scheme.tertiary],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 26,
            backgroundColor: Colors.white.withValues(alpha: 0.2),
            child: Icon(
              isDriver ? Icons.local_shipping : Icons.business_center,
              color: Colors.white,
              size: 26,
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Welcome back,',
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.85),
                    fontSize: 13,
                  ),
                ),
                Text(
                  name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  '$phone  •  $role',
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.9),
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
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
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Icon(icon, color: theme.colorScheme.primary),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    value,
                    style: theme.textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodySmall,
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
              Icon(icon, color: theme.colorScheme.primary, size: 26),
              const SizedBox(height: 8),
              Text(
                title,
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
              Text(
                subtitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
