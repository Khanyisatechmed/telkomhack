import 'package:flutter/material.dart';
import '../theme.dart';

class HeatmapStub extends StatelessWidget {
  final List<Map<String, dynamic>> data;

  const HeatmapStub({super.key, required this.data});

  @override
  Widget build(BuildContext context) {
    if (data.isEmpty) {
      return Container(
        height: 200,
        decoration: BoxDecoration(
          border: Border.all(color: Colors.grey.shade300),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.map, size: 48, color: Colors.grey.shade400),
              const SizedBox(height: 8),
              Text(
                'No incident data',
                style: TextStyle(color: Colors.grey.shade600),
              ),
            ],
          ),
        ),
      );
    }

    // Group data by region and category
    final Map<String, Map<String, int>> regionData = {};
    for (final item in data) {
      final region = item['region'] as String? ?? 'Unknown';
      final category = item['category'] as String? ?? 'General';
      final count = item['count'] as int? ?? 0;

      regionData.putIfAbsent(region, () => {});
      regionData[region]![category] = count;
    }

    // Get all unique categories
    final categories = <String>{};
    for (final regionMap in regionData.values) {
      categories.addAll(regionMap.keys);
    }
    final categoryList = categories.toList()..sort();

    return Container(
      height: 300,
      child: Column(
        children: [
          // Legend
          Wrap(
            spacing: 16,
            children: categoryList.map((category) => Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: _getCategoryColor(category),
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
                const SizedBox(width: 4),
                Text(
                  category,
                  style: const TextStyle(fontSize: 12),
                ),
              ],
            )).toList(),
          ),

          const SizedBox(height: 16),

          // Heatmap grid
          Expanded(
            child: SingleChildScrollView(
              child: Column(
                children: regionData.entries.map((regionEntry) {
                  final region = regionEntry.key;
                  final categoryData = regionEntry.value;

                  return Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: Row(
                      children: [
                        SizedBox(
                          width: 100,
                          child: Text(
                            region,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                        Expanded(
                          child: Row(
                            children: categoryList.map((category) {
                              final count = categoryData[category] ?? 0;
                              final intensity = _calculateIntensity(count, _getMaxCount());

                              return Expanded(
                                child: Container(
                                  height: 30,
                                  margin: const EdgeInsets.only(right: 2),
                                  decoration: BoxDecoration(
                                    color: count > 0
                                        ? _getCategoryColor(category).withOpacity(intensity)
                                        : Colors.grey.shade100,
                                    borderRadius: BorderRadius.circular(4),
                                    border: Border.all(
                                      color: Colors.grey.shade300,
                                      width: 0.5,
                                    ),
                                  ),
                                  child: Center(
                                    child: Text(
                                      count > 0 ? count.toString() : '',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.bold,
                                        color: intensity > 0.5 ? Colors.white : Colors.black87,
                                      ),
                                    ),
                                  ),
                                ),
                              );
                            }).toList(),
                          ),
                        ),
                      ],
                    ),
                  );
                }).toList(),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Color _getCategoryColor(String category) {
    switch (category.toLowerCase()) {
      case 'billing':
        return Colors.green;
      case 'network':
        return Colors.red;
      case 'provisioning':
        return Colors.blue;
      case 'general':
      default:
        return Colors.orange;
    }
  }

  double _calculateIntensity(int count, int maxCount) {
    if (maxCount == 0) return 0.0;
    return (count / maxCount).clamp(0.2, 1.0);
  }

  int _getMaxCount() {
    int max = 0;
    for (final item in data) {
      final count = item['count'] as int? ?? 0;
      if (count > max) max = count;
    }
    return max;
  }
}
