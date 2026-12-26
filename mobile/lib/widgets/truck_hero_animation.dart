import 'dart:math' as math;

import 'package:flutter/material.dart';

class TruckHeroAnimation extends StatefulWidget {
  const TruckHeroAnimation({
    super.key,
    this.height = 172,
    this.compact = false,
  });

  final double height;
  final bool compact;

  @override
  State<TruckHeroAnimation> createState() => _TruckHeroAnimationState();
}

class _TruckHeroAnimationState extends State<TruckHeroAnimation>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2400),
  )..repeat();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return ClipRRect(
      borderRadius: BorderRadius.circular(widget.compact ? 18 : 24),
      child: SizedBox(
        height: widget.height,
        width: double.infinity,
        child: AnimatedBuilder(
          animation: _controller,
          builder: (context, _) {
            return CustomPaint(
              painter: _HighwayTruckPainter(
                progress: _controller.value,
                primary: scheme.primary,
                secondary: scheme.secondary,
                accent: scheme.tertiary,
                surface: scheme.surface,
                border: scheme.outline,
                compact: widget.compact,
              ),
            );
          },
        ),
      ),
    );
  }
}

class _HighwayTruckPainter extends CustomPainter {
  const _HighwayTruckPainter({
    required this.progress,
    required this.primary,
    required this.secondary,
    required this.accent,
    required this.surface,
    required this.border,
    required this.compact,
  });

  final double progress;
  final Color primary;
  final Color secondary;
  final Color accent;
  final Color surface;
  final Color border;
  final bool compact;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final roadTop = h * 0.72;

    // Sky / backdrop gradient.
    final bgPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [
          Color.lerp(surface, primary, 0.14)!,
          surface,
          Color.lerp(surface, Colors.black, 0.35)!,
        ],
      ).createShader(Rect.fromLTWH(0, 0, w, h));
    canvas.drawRect(Rect.fromLTWH(0, 0, w, h), bgPaint);

    // Subtle glowing horizon orb.
    final orbPaint = Paint()
      ..shader = RadialGradient(
        colors: [
          primary.withValues(alpha: 0.28),
          primary.withValues(alpha: 0.0),
        ],
      ).createShader(
        Rect.fromCircle(center: Offset(w * 0.76, roadTop - 22), radius: h * 0.58),
      );
    canvas.drawCircle(Offset(w * 0.76, roadTop - 22), h * 0.58, orbPaint);

    // Parallax speed streaks.
    final streakPaint = Paint()
      ..color = secondary.withValues(alpha: 0.18)
      ..strokeWidth = 1.6
      ..strokeCap = StrokeCap.round;
    for (var i = 0; i < 6; i++) {
      final y = h * (0.16 + i * 0.09);
      final speed = 1.0 + (i % 3) * 0.35;
      final len = 28.0 + (i % 3) * 18.0;
      final x = w - (((progress * speed + i * 0.21) % 1.2) * (w + len));
      canvas.drawLine(Offset(x, y), Offset(x + len, y), streakPaint);
    }

    // Highway surface.
    final roadPaint = Paint()
      ..color = Color.lerp(Colors.black, surface, 0.35)!;
    canvas.drawRect(Rect.fromLTWH(0, roadTop, w, h - roadTop), roadPaint);

    // Top road edge glow line.
    canvas.drawLine(
      Offset(0, roadTop),
      Offset(w, roadTop),
      Paint()
        ..color = primary.withValues(alpha: 0.55)
        ..strokeWidth = 1.5,
    );

    // Scrolling dashed highway lane markers.
    final dashY = roadTop + (h - roadTop) * 0.52;
    const dashW = 34.0;
    const gap = 26.0;
    final stride = dashW + gap;
    final offset = (progress * stride * 3) % stride;
    final dashPaint = Paint()
      ..color = secondary.withValues(alpha: 0.65)
      ..strokeWidth = 3.2
      ..strokeCap = StrokeCap.round;
    for (double x = -stride; x < w + stride; x += stride) {
      final sx = x - offset;
      canvas.drawLine(Offset(sx, dashY), Offset(sx + dashW, dashY), dashPaint);
    }

    // Truck anchor & subtle suspension bounce.
    final scale = (w / 360).clamp(0.72, 1.18);
    final bob = math.sin(progress * math.pi * 4) * 1.6 * scale;
    final truckCenterX = w * 0.46;
    final wheelY = roadTop - 13 * scale;
    final wheelRadius = 13.0 * scale;

    canvas.save();
    canvas.translate(truckCenterX, wheelY);

    // Soft ground shadow.
    canvas.drawOval(
      Rect.fromCenter(
        center: Offset(0, wheelRadius + 2),
        width: 196 * scale,
        height: 8 * scale,
      ),
      Paint()..color = Colors.black.withValues(alpha: 0.45),
    );

    // Headlight beam cone.
    final beamPath = Path()
      ..moveTo(86 * scale, -18 * scale + bob)
      ..lineTo(175 * scale, -34 * scale + bob)
      ..lineTo(175 * scale, 10 * scale)
      ..lineTo(86 * scale, -6 * scale + bob)
      ..close();
    final beamPaint = Paint()
      ..shader = LinearGradient(
        colors: [
          accent.withValues(alpha: 0.34),
          accent.withValues(alpha: 0.0),
        ],
      ).createShader(Rect.fromLTWH(86 * scale, -34 * scale, 90 * scale, 48 * scale));
    canvas.drawPath(beamPath, beamPaint);

    // Container trailer.
    final trailerRect = RRect.fromRectAndRadius(
      Rect.fromLTWH(-94 * scale, -56 * scale + bob, 126 * scale, 44 * scale),
      Radius.circular(5 * scale),
    );
    canvas.drawRRect(
      trailerRect,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [primary, Color.lerp(primary, Colors.black, 0.28)!],
        ).createShader(trailerRect.outerRect),
    );
    // Container ribs.
    final ribPaint = Paint()
      ..color = Colors.black.withValues(alpha: 0.16)
      ..strokeWidth = 1.6 * scale;
    for (var i = 1; i <= 5; i++) {
      final rx = (-94 + i * 21) * scale;
      canvas.drawLine(
        Offset(rx, -52 * scale + bob),
        Offset(rx, -16 * scale + bob),
        ribPaint,
      );
    }

    // Chassis bar.
    canvas.drawRect(
      Rect.fromLTWH(-90 * scale, -12 * scale + bob, 174 * scale, 6 * scale),
      Paint()..color = const Color(0xFF1E293B),
    );

    // Tractor cab.
    final cabPath = Path()
      ..moveTo(38 * scale, -10 * scale + bob)
      ..lineTo(38 * scale, -46 * scale + bob)
      ..lineTo(66 * scale, -46 * scale + bob)
      ..quadraticBezierTo(78 * scale, -46 * scale + bob, 83 * scale, -30 * scale + bob)
      ..lineTo(88 * scale, -24 * scale + bob)
      ..lineTo(88 * scale, -8 * scale + bob)
      ..close();
    canvas.drawPath(cabPath, Paint()..color = const Color(0xFFE2E8F0));

    // Cab windshield.
    final glassPath = Path()
      ..moveTo(57 * scale, -40 * scale + bob)
      ..lineTo(68 * scale, -40 * scale + bob)
      ..lineTo(78 * scale, -28 * scale + bob)
      ..lineTo(57 * scale, -28 * scale + bob)
      ..close();
    canvas.drawPath(glassPath, Paint()..color = const Color(0xFF0F172A));

    // Cab accent stripe.
    canvas.drawRect(
      Rect.fromLTWH(38 * scale, -22 * scale + bob, 49 * scale, 5 * scale),
      Paint()..color = primary,
    );

    // Headlight bulb.
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTWH(84 * scale, -16 * scale + bob, 5 * scale, 6 * scale),
        Radius.circular(2 * scale),
      ),
      Paint()..color = Colors.white,
    );

    // Spinning spoked wheels (trailer, drive, steer).
    final angle = progress * math.pi * 6;
    for (final wx in [-66 * scale, 18 * scale, 66 * scale]) {
      _drawWheel(canvas, Offset(wx, 0), wheelRadius, angle);
    }

    canvas.restore();

    // Outer subtle border.
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTWH(0.5, 0.5, w - 1, h - 1),
        Radius.circular(compact ? 18 : 24),
      ),
      Paint()
        ..color = border
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1,
    );
  }

  void _drawWheel(Canvas canvas, Offset center, double radius, double angle) {
    // Tire.
    canvas.drawCircle(center, radius, Paint()..color = const Color(0xFF090D16));
    canvas.drawCircle(
      center,
      radius * 0.88,
      Paint()
        ..color = const Color(0xFF1E293B)
        ..style = PaintingStyle.stroke
        ..strokeWidth = radius * 0.22,
    );
    // Rim ring.
    canvas.drawCircle(
      center,
      radius * 0.56,
      Paint()
        ..color = secondary
        ..style = PaintingStyle.stroke
        ..strokeWidth = radius * 0.14,
    );
    // Rotating spokes.
    final spokePaint = Paint()
      ..color = const Color(0xFFE2E8F0)
      ..strokeWidth = radius * 0.12
      ..strokeCap = StrokeCap.round;
    for (var i = 0; i < 4; i++) {
      final a = angle + i * (math.pi / 4);
      final dx = math.cos(a) * radius * 0.5;
      final dy = math.sin(a) * radius * 0.5;
      canvas.drawLine(center - Offset(dx, dy), center + Offset(dx, dy), spokePaint);
    }
    // Center hub.
    canvas.drawCircle(center, radius * 0.18, Paint()..color = primary);
  }

  @override
  bool shouldRepaint(covariant _HighwayTruckPainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.primary != primary ||
        oldDelegate.surface != surface;
  }
}
