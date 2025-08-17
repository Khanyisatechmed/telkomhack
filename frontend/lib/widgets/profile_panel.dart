import 'package:flutter/material.dart';
import '../widgets/status_chip.dart';
import '../theme.dart';

class ProfilePanel extends StatelessWidget {
  final Map<String, dynamic>? profile;

  const ProfilePanel({super.key, this.profile});

  @override
  Widget build(BuildContext context) {
    if (profile == null) {
      return Container(
        padding: const EdgeInsets.all(16),
        child: const Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.person_off, size: 64, color: Colors.grey),
            SizedBox(height: 16),
            Text(
              'Profile Unavailable',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
            ),
            Text(
              'Customer profile could not be loaded',
              style: TextStyle(color: Colors.grey),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      );
    }

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Identity section
          _buildSection(
            'Customer Identity',
            Icons.person,
            [
              _buildInfoRow('Name', profile!['name'] ?? 'Unknown'),
              _buildInfoRow('B-Number', profile!['b_number'] ?? 'N/A'),
              _buildInfoRow('Region', profile!['region'] ?? 'Unknown'),
              _buildInfoRow('Locale', profile!['locale'] ?? 'en'),
              Row(
                children: [
                  const Text('Status: ', style: TextStyle(fontWeight: FontWeight.w500)),
                  StatusChip(
                    label: profile!['verified'] == true ? 'VERIFIED' : 'UNVERIFIED',
                    color: profile!['verified'] == true ? AppTheme.successColor : AppTheme.warningColor,
                  ),
                ],
              ),
            ],
          ),

          const SizedBox(height: 16),

          // Products section
          _buildSection(
            'Products & Services',
            Icons.devices,
            _buildProductsList(),
          ),

          const SizedBox(height: 16),

          // Billing section
          _buildSection(
            'Billing Information',
            Icons.account_balance_wallet,
            _buildBillingInfo(),
          ),

          const SizedBox(height: 16),

          // Network status
          _buildSection(
            'Network Status',
            Icons.signal_cellular_alt,
            _buildNetworkInfo(),
          ),

          const SizedBox(height: 16),

          // Recent history
          _buildSection(
            'Recent History',
            Icons.history,
            _buildRecentHistory(),
          ),

          const SizedBox(height: 16),

          // Sentiment trend
          _buildSection(
            'Sentiment Trend',
            Icons.mood,
            _buildSentimentTrend(),
          ),
        ],
      ),
    );
  }

  Widget _buildSection(String title, IconData icon, List<Widget> children) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, size: 18, color: AppTheme.primaryColor),
                const SizedBox(width: 8),
                Text(
                  title,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            ...children,
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 80,
            child: Text(
              '$label:',
              style: const TextStyle(fontWeight: FontWeight.w500),
            ),
          ),
          Expanded(
            child: Text(value),
          ),
        ],
      ),
    );
  }

  List<Widget> _buildProductsList() {
    final products = profile!['products'] as List<dynamic>? ?? [];

    if (products.isEmpty) {
      return [
        Text(
          'No products found',
          style: TextStyle(color: Colors.grey.shade600),
        ),
      ];
    }

    return products.map<Widget>((product) {
      return Container(
        margin: const EdgeInsets.only(bottom: 8),
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
          color: Colors.grey.shade50,
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Text(
                  product['type'] ?? 'Unknown',
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                const Spacer(),
                StatusChip(
                  label: (product['status'] ?? 'Unknown').toUpperCase(),
                  color: _getProductStatusColor(product['status']),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              product['plan'] ?? 'No plan info',
              style: TextStyle(color: Colors.grey.shade600, fontSize: 12),
            ),
          ],
        ),
      );
    }).toList();
  }

  List<Widget> _buildBillingInfo() {
    final billing = profile!['billing'] as Map<String, dynamic>? ?? {};

    return [
      _buildInfoRow('Balance', 'R${billing['balance']?.toStringAsFixed(2) ?? '0.00'}'),
      _buildInfoRow('Last Invoice', billing['last_invoice'] ?? 'N/A'),
      Row(
        children: [
          const Text('Status: ', style: TextStyle(fontWeight: FontWeight.w500)),
          StatusChip(
            label: (billing['status'] ?? 'unknown').toUpperCase(),
            color: _getBillingStatusColor(billing['status']),
          ),
        ],
      ),
    ];
  }

  List<Widget> _buildNetworkInfo() {
    final network = profile!['network'] as Map<String, dynamic>? ?? {};
    final outages = network['recent_outages'] as List<dynamic>? ?? [];

    if (outages.isEmpty) {
      return [
        Row(
          children: [
            Icon(Icons.check_circle, color: AppTheme.successColor, size: 16),
            const SizedBox(width: 4),
            const Text('No active outages'),
          ],
        ),
      ];
    }

    return outages.map<Widget>((outage) {
      return Container(
        margin: const EdgeInsets.only(bottom: 4),
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
          color: AppTheme.warningColor.withOpacity(0.1),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.warning, color: AppTheme.warningColor, size: 16),
                const SizedBox(width: 4),
                Text(
                  'Outage in ${outage['region']}',
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
              ],
            ),
            Text(
              'ETA: ${outage['eta'] ?? 'Unknown'}',
              style: TextStyle(color: Colors.grey.shade600, fontSize: 12),
            ),
          ],
        ),
      );
    }).toList();
  }

  List<Widget> _buildRecentHistory() {
    final history = profile!['history'] as List<dynamic>? ?? [];

    if (history.isEmpty) {
      return [
        Text(
          'No recent tickets',
          style: TextStyle(color: Colors.grey.shade600),
        ),
      ];
    }

    return history.take(3).map<Widget>((ticket) {
      return Container(
        margin: const EdgeInsets.only(bottom: 4),
        padding: const EdgeInsets.all(8),
        decoration: BoxDecoration(
          color: Colors.grey.shade50,
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Text(
                  ticket['complaint_id'] ?? 'Unknown',
                  style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
                ),
                const Spacer(),
                StatusChip(
                  label: ticket['category'] ?? 'General',
                  color: AppTheme.primaryColor,
                ),
              ],
            ),
            Text(
              'TTR: ${ticket['ttr_hours']?.toStringAsFixed(1) ?? '0'}h',
              style: TextStyle(color: Colors.grey.shade600, fontSize: 10),
            ),
          ],
        ),
      );
    }).toList();
  }

  List<Widget> _buildSentimentTrend() {
    final sentiments = profile!['sentiment_trend'] as List<dynamic>? ?? [];

    if (sentiments.isEmpty) {
      return [
        Text(
          'No sentiment data',
          style: TextStyle(color: Colors.grey.shade600),
        ),
      ];
    }

    // Simple sparkline representation
    return [
      Row(
        children: sentiments.map<Widget>((sentiment) {
          final label = sentiment['label'] as String? ?? 'neu';
          final color = AppTheme.getSentimentColor(
            label == 'neg' ? 'negative' : label == 'pos' ? 'positive' : 'neutral'
          );

          return Container(
            width: 8,
            height: 20,
            margin: const EdgeInsets.only(right: 2),
            decoration: BoxDecoration(
              color: color,
              borderRadius: BorderRadius.circular(2),
            ),
          );
        }).toList(),
      ),
      const SizedBox(height: 4),
      Text(
        'Recent sentiment pattern',
        style: TextStyle(color: Colors.grey.shade600, fontSize: 10),
      ),
    ];
  }

  Color _getProductStatusColor(String? status) {
    switch (status?.toLowerCase()) {
      case 'active':
        return AppTheme.successColor;
      case 'paused':
        return AppTheme.warningColor;
      case 'cancelled':
        return AppTheme.errorColor;
      default:
        return Colors.grey;
    }
  }

  Color _getBillingStatusColor(String? status) {
    switch (status?.toLowerCase()) {
      case 'paid':
        return AppTheme.successColor;
      case 'overdue':
        return AppTheme.errorColor;
      case 'on_hold':
        return AppTheme.warningColor;
      default:
        return Colors.grey;
    }
  }
}
