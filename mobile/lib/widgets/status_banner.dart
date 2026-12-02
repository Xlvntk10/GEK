import 'package:material_ui/material_ui.dart';
import '../theme/app_theme.dart';

/// Жёлтая плашка: офлайн-режим или ошибка загрузки.
class StatusBanner extends StatelessWidget {
  final String message;
  final IconData icon;
  const StatusBanner(this.message, {super.key, this.icon = Icons.cloud_off});

  @override
  Widget build(BuildContext context) => Container(
    key: const Key('status-banner'),
    width: double.infinity,
    color: academyWarning,
    padding: const EdgeInsets.all(12),
    child: Row(
      children: [
        Icon(icon, size: 20),
        const SizedBox(width: 10),
        Expanded(child: Text(message)),
      ],
    ),
  );
}
