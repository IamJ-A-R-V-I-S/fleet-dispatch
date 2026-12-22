import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../core/config.dart';

enum _AuthMethod { password, otp }

class LoginScreen extends StatefulWidget {
  const LoginScreen({
    super.key,
    required this.apiClient,
    required this.onAuthenticated,
  });

  final ApiClient apiClient;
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
    final showRolePicker =
        _method == _AuthMethod.otp ? !_otpSent : _isSignup;
    final primaryLabel = _method == _AuthMethod.password
        ? (_isSignup ? 'Create Account' : 'Sign In')
        : (_otpSent ? 'Verify & Sign In' : 'Request OTP');

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 16),
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: theme.colorScheme.primaryContainer,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Icon(
                      Icons.local_shipping_rounded,
                      size: 30,
                      color: theme.colorScheme.onPrimaryContainer,
                    ),
                  ),
                  const SizedBox(width: 14),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Fleet Dispatch',
                        style: theme.textTheme.headlineSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        'Sign in to manage loads & trips',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 28),
              SegmentedButton<_AuthMethod>(
                segments: const [
                  ButtonSegment(
                    value: _AuthMethod.password,
                    icon: Icon(Icons.lock_outline),
                    label: Text('Password'),
                  ),
                  ButtonSegment(
                    value: _AuthMethod.otp,
                    icon: Icon(Icons.sms_outlined),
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
              const SizedBox(height: 16),
              if (showRolePicker) ...[
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: 'shipper', label: Text('Shipper')),
                    ButtonSegment(value: 'driver', label: Text('Driver')),
                  ],
                  selected: {_role},
                  onSelectionChanged: _loading
                      ? null
                      : (selection) => setState(() => _role = selection.first),
                ),
                const SizedBox(height: 16),
              ],
              TextField(
                controller: _phoneController,
                keyboardType: TextInputType.phone,
                enabled: !_loading && !(_method == _AuthMethod.otp && _otpSent),
                decoration: const InputDecoration(
                  labelText: 'Phone number',
                  hintText: '+919876543210',
                  prefixIcon: Icon(Icons.phone_outlined),
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 14),
              if (_method == _AuthMethod.password) ...[
                if (_isSignup) ...[
                  TextField(
                    controller: _nameController,
                    enabled: !_loading,
                    decoration: const InputDecoration(
                      labelText: 'Full name',
                      prefixIcon: Icon(Icons.person_outline),
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 14),
                ],
                TextField(
                  controller: _passwordController,
                  obscureText: _obscurePassword,
                  enabled: !_loading,
                  decoration: InputDecoration(
                    labelText: 'Password',
                    helperText: _isSignup ? 'Minimum 8 characters' : null,
                    prefixIcon: const Icon(Icons.key_outlined),
                    border: const OutlineInputBorder(),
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
                  Card(
                    color: theme.colorScheme.secondaryContainer,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text('Dev OTP: $_debugCode'),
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
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: _nameController,
                  enabled: !_loading,
                  decoration: const InputDecoration(
                    labelText: 'Full name (for new accounts)',
                    prefixIcon: Icon(Icons.person_outline),
                    border: OutlineInputBorder(),
                  ),
                ),
              ],
              if (_error != null) ...[
                const SizedBox(height: 12),
                Text(
                  _error!,
                  style: TextStyle(color: theme.colorScheme.error),
                ),
              ],
              const SizedBox(height: 20),
              FilledButton(
                style: FilledButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 14),
                ),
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
              const SizedBox(height: 8),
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
              const SizedBox(height: 16),
              Text(
                'Server: ${widget.apiClient.baseUrl}',
                textAlign: TextAlign.center,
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
