import 'package:flutter/material.dart';
import '../theme.dart';

class SLATimer extends StatelessWidget {
  final Map<String, dynamic>? sla;

  const SLATimer({super.key, this.sla});

  @override
  Widget build(BuildContext context) {
    if (sla == null) {
      return const SizedBox.shrink();
    }

    final ttaDeadline = DateTime.tryParse(sla!['tta_deadline'] ?? '');
    final ttrDeadline = DateTime.tryParse(sla!['ttr_deadline'] ?? '');
    final breached = sla!['breached'] ?? false;

    final now = DateTime.now();

    return Card(
      color: breached ? AppTheme.errorColor.withOpacity(0.1) : null,
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          children: [
            if (breached)
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.errorColor,
                  borderRadius: BorderRadius.circular(4),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.warning, color: Colors.white, size: 16),
                    SizedBox(width: 8),
                    Text(
                      'SLA BREACHED',
                      style: TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),

            if (breached) const SizedBox(height: 12),

            Row(
              children: [
                Expanded(
                  child: _buildTimer(
                    'Time to Acknowledge',
                    'TTA',
                    ttaDeadline,
                    now,
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: _buildTimer(
                    'Time to Resolve',
                    'TTR',
                    ttrDeadline,
                    now,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTimer(String label, String shortLabel, DateTime? deadline, DateTime now) {
    if (deadline == null) {
      return Column(
        children: [
          Text(
            shortLabel,
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.bold,
              color: Colors.grey,
            ),
          ),
          const Text(
            'N/A',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      );
    }

    final remaining = deadline.difference(now);
    final isOverdue = remaining.isNegative;
    final totalMinutes = remaining.abs().inMinutes;

    String timeString;
    if (totalMinutes < 60) {
      timeString = '${totalMinutes}m';
    } else {
      final hours = totalMinutes ~/ 60;
      final minutes = totalMinutes % 60;
      timeString = '${hours}h ${minutes}m';
    }

    Color color;
    if (isOverdue) {
      color = AppTheme.errorColor;
      timeString = 'OVERDUE';
    } else if (totalMinutes < 60) {
      color = AppTheme.warningColor;
    } else if (totalMinutes < 240) { // Less than 4 hours
      color = AppTheme.warningColor;
    } else {
      color = AppTheme.successColor;
    }

    return Column(
      children: [
        Text(
          shortLabel,
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.bold,
            color: Colors.grey.shade600,
          ),
        ),
        const SizedBox(height: 4),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          decoration: BoxDecoration(
            color: color.withOpacity(0.1),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: color.withOpacity(0.3)),
          ),
          child: Text(
            timeString,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.bold,
              color: color,
            ),
          ),
        ),
        const SizedBox(height: 4),
        Text(
          _formatDeadline(deadline),
          style: TextStyle(
            fontSize: 10,
            color: Colors.grey.shade600,
          ),
        ),
      ],
    );
  }

  String _formatDeadline(DateTime deadline) {
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final deadlineDate = DateTime(deadline.year, deadline.month, deadline.day);

    if (deadlineDate == today) {
      return 'Today ${deadline.hour.toString().padLeft(2, '0')}:${deadline.minute.toString().padLeft(2, '0')}';
    } else if (deadlineDate == today.add(const Duration(days: 1))) {
      return 'Tomorrow ${deadline.hour.toString().padLeft(2, '0')}:${deadline.minute.toString().padLeft(2, '0')}';
    } else {
      return '${deadline.day}/${deadline.month} ${deadline.hour.toString().padLeft(2, '0')}:${deadline.minute.toString().padLeft(2, '0')}';
    }
  }
}
