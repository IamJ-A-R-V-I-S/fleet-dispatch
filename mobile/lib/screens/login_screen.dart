import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../core/config.dart';
import '../core/theme.dart';
import '../widgets/theme_picker_sheet.dart';
import '../widgets/truck_hero_animation.dart';

enum _AuthMethod { password, otp }

class LoginScreen extends StatefulWidget {
  const LoginScreen({
    super.key,
    required this.apiClient,
    required this.themeController,
    required this.onAuthenticated,
  });

  final ApiClient apiClient;
  final ThemeController themeController;
  final ValueChanged<UserProfile> onAuthenticated;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phoneController = TextEditingController();
  final _passwordController = TextEditingController();
  final _otpController = TextEditingController();
  final _nameController = TextEditingController();

  late String _role = AppConfig.appRole == 'driver' ? 'driver' : 'shipper';
  _AuthMethod _method = _AuthMethod.password;
  bool _isSignup = false;
  bool _obscurePassword = true;
  bool _otpSent = false;
  bool _loading = false;
  String? _debugCode;
  String? _error;

  @override
  void dispose() {
    _phoneController.dispose();
    _passwordController.dispose();
    _otpController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  String _cleanPhone() => _phoneController.text.trim();

  Future<void> _submitPassword() async {
    final phone = _cleanPhone();
    final password = _passwordController.text;
    if (phone.length < 10) {
      setState(() => _error = 'Enter a valid 10-digit phone number.');
      return;
    }
    if (_isSignup && password.length < 8) {
      setState(() => _error = 'Password must be at least 8 characters.');
      return;
    }
    if (password.isEmpty) {
      setState(() => _error = 'Enter your password.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      if (_isSignup) {
        await widget.apiClient.signupWithPassword(
          phone: phone,
          password: password,
          role: _role,
          fullName: _nameController.text.trim(),
        );
      } else {
        await widget.apiClient.loginWithPassword(
          phone: phone,
          password: password,
        );
      }
      final profile = await widget.apiClient.getMe();
      if (!mounted) return;
      widget.onAuthenticated(profile);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Network error: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _requestOtp() async {
    final phone = _cleanPhone();
    if (phone.length < 10) {
      setState(() => _error = 'Enter a valid 10-digit phone number.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await widget.apiClient.requestOtp(phone);
      if (!mounted) return;
      setState(() {
        _otpSent = true;
        _debugCode = result.debugCode;
        if (result.debugCode != null) {
          _otpController.text = result.debugCode!;
        }
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Network error: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _verifyOtp() async {
    final code = _otpController.text.trim();
    if (code.length < 4) {
      setState(() => _error = 'Enter the OTP code.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await widget.apiClient.verifyOtp(
        phone: _cleanPhone(),
        code: code,
        role: _role,
        fullName: _nameController.text.trim(),
      );
      final profile = await widget.apiClient.getMe();
      if (!mounted) return;
      widget.onAuthenticated(profile);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Network error: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final showRolePicker = !(_method == _AuthMethod.otp && _otpSent);
    final primaryLabel = _method == _AuthMethod.password
        ? (_isSignup ? 'Create Account' : 'Sign In')
        : (_otpSent ? 'Verify & Sign In' : 'Request OTP');

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    decoration: BoxDecoration(
                      color: scheme.primaryContainer,
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.bolt_rounded, size: 16, color: scheme.primary),
                        const SizedBox(width: 4),
                        Text(
                          'FLEET DISPATCH',
                          style: theme.textTheme.labelSmall?.copyWith(
                            color: scheme.secondary,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 1.0,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const Spacer(),
                  IconButton.outlined(
                    tooltip: widget.themeController.isDark
                        ? 'Switch to light mode'
                        : 'Switch to dark mode',
                    onPressed: widget.themeController.toggleMode,
                    icon: Icon(
                      widget.themeController.isDark
                          ? Icons.light_mode_outlined
                          : Icons.dark_mode_outlined,
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.outlined(
                    tooltip: 'Theme & Font',
                    onPressed: () =>
                        showThemePickerSheet(context, widget.themeController),
                    icon: const Icon(Icons.palette_outlined),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              const TruckHeroAnimation(height: 176),
              const SizedBox(height: 18),
              Text(
                'Move freight.\nStay in control.',
                style: theme.textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.w800,
                  height: 1.08,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Private dispatch for shippers & drivers — live offers, transparent quotes, real-time trips.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: scheme.onSurfaceVariant,
                ),
              ),
              const SizedBox(height: 20),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      SegmentedButton<_AuthMethod>(
                        segments: const [
                          ButtonSegment(
                            value: _AuthMethod.password,
                            icon: Icon(Icons.lock_outline, size: 18),
                            label: Text('Password'),
                          ),
                          ButtonSegment(
                            value: _AuthMethod.otp,
                            icon: Icon(Icons.sms_outlined, size: 18),
                            label: Text('OTP'),
                          ),
                        ],
                        selected: {_method},
                        onSelectionChanged: _loading
                            ? null
                            : (selection) => setState(() {
                                  _method = selection.first;
                                  _error = null;
                                }),
                      ),
                      const SizedBox(height: 14),
                      if (showRolePicker) ...[
                        _RoleSelectorCards(
                          selectedRole: _role,
                          enabled: !_loading,
                          onSelect: (role) => setState(() => _role = role),
                        ),
                        if (_method == _AuthMethod.password && !_isSignup)
                          Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Text(
                              'Existing accounts keep their saved role on sign in.',
                              style: theme.textTheme.labelSmall?.copyWith(
                                color: scheme.onSurfaceVariant,
                              ),
                            ),
                          ),
                        const SizedBox(height: 14),
                      ],
                      TextField(
                        controller: _phoneController,
                        keyboardType: TextInputType.phone,
                        enabled: !_loading && !(_method == _AuthMethod.otp && _otpSent),
                        decoration: const InputDecoration(
                          labelText: 'Phone number',
                          hintText: '+919876543210',
                          prefixIcon: Icon(Icons.phone_outlined),
                        ),
                      ),
                      const SizedBox(height: 12),
                      if (_method == _AuthMethod.password) ...[
                        if (_isSignup) ...[
                          TextField(
                            controller: _nameController,
                            enabled: !_loading,
                            decoration: const InputDecoration(
                              labelText: 'Full name',
                              prefixIcon: Icon(Icons.person_outline),
                            ),
                          ),
                          const SizedBox(height: 12),
                        ],
                        TextField(
                          controller: _passwordController,
                          obscureText: _obscurePassword,
                          enabled: !_loading,
                          decoration: InputDecoration(
                            labelText: 'Password',
                            helperText: _isSignup ? 'Minimum 8 characters' : null,
                            prefixIcon: const Icon(Icons.key_outlined),
                            suffixIcon: IconButton(
                              onPressed: () =>
                                  setState(() => _obscurePassword = !_obscurePassword),
                              icon: Icon(
                                _obscurePassword
                                    ? Icons.visibility_outlined
                                    : Icons.visibility_off_outlined,
                              ),
                            ),
                          ),
                        ),
                      ] else if (_otpSent) ...[
                        if (_debugCode != null)
                          Container(
                            padding: const EdgeInsets.all(10),
                            decoration: BoxDecoration(
                              color: scheme.primaryContainer,
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: Text(
                              'Dev OTP: $_debugCode',
                              style: TextStyle(
                                color: scheme.secondary,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ),
                        const SizedBox(height: 10),
                        TextField(
                          controller: _otpController,
                          keyboardType: TextInputType.number,
                          enabled: !_loading,
                          decoration: const InputDecoration(
                            labelText: 'OTP code',
                            prefixIcon: Icon(Icons.pin_outlined),
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextField(
                          controller: _nameController,
                          enabled: !_loading,
                          decoration: const InputDecoration(
                            labelText: 'Full name (for new accounts)',
                            prefixIcon: Icon(Icons.person_outline),
                          ),
                        ),
                      ],
                      if (_error != null) ...[
                        const SizedBox(height: 10),
                        Text(_error!, style: TextStyle(color: scheme.error)),
                      ],
                      const SizedBox(height: 16),
                      FilledButton(
                        onPressed: _loading
                            ? null
                            : () {
                                if (_method == _AuthMethod.password) {
                                  _submitPassword();
                                } else if (_otpSent) {
                                  _verifyOtp();
                                } else {
                                  _requestOtp();
                                }
                              },
                        child: _loading
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : Text(primaryLabel),
                      ),
                      const SizedBox(height: 4),
                      if (_method == _AuthMethod.password)
                        TextButton(
                          onPressed: _loading
                              ? null
                              : () => setState(() {
                                    _isSignup = !_isSignup;
                                    _error = null;
                                  }),
                          child: Text(
                            _isSignup
                                ? 'Already have an account? Sign In'
                                : 'New here? Create account with password',
                          ),
                        )
                      else if (_otpSent)
                        TextButton(
                          onPressed: _loading
                              ? null
                              : () => setState(() {
                                    _otpSent = false;
                                    _debugCode = null;
                                    _otpController.clear();
                                    _error = null;
                                  }),
                          child: const Text('Change phone number'),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'API: ${widget.apiClient.baseUrl}',
                textAlign: TextAlign.center,
                style: theme.textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RoleSelectorCards extends StatelessWidget {
  const _RoleSelectorCards({
    required this.selectedRole,
    required this.enabled,
    required this.onSelect,
  });

  final String selectedRole;
  final bool enabled;
  final ValueChanged<String> onSelect;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: _RoleCard(
            role: 'shipper',
            title: 'Shipper',
            subtitle: 'Post loads',
            icon: Icons.warehouse_rounded,
            selected: selectedRole == 'shipper',
            enabled: enabled,
            onTap: () => onSelect('shipper'),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _RoleCard(
            role: 'driver',
            title: 'Driver',
            subtitle: 'Take trips',
            icon: Icons.local_shipping_rounded,
            selected: selectedRole == 'driver',
            enabled: enabled,
            onTap: () => onSelect('driver'),
          ),
        ),
      ],
    );
  }
}

class _RoleCard extends StatelessWidget {
  const _RoleCard({
    required this.role,
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.selected,
    required this.enabled,
    required this.onTap,
  });

  final String role;
  final String title;
  final String subtitle;
  final IconData icon;
  final bool selected;
  final bool enabled;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    return Material(
      color: selected
          ? scheme.primary.withValues(alpha: 0.16)
          : scheme.secondaryContainer.withValues(alpha: 0.45),
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: enabled ? onTap : null,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: selected ? scheme.primary : scheme.outline,
              width: selected ? 2 : 1,
            ),
          ),
          child: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: selected ? scheme.primary : scheme.surface,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  icon,
                  size: 20,
                  color: selected ? scheme.onPrimary : scheme.onSurfaceVariant,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: theme.textTheme.labelLarge?.copyWith(
                        fontWeight: FontWeight.w700,
                        color: selected ? scheme.secondary : scheme.onSurface,
                      ),
                    ),
                    Text(
                      subtitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: scheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
