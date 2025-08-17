import 'package:flutter/foundation.dart';
import '../services/api_client.dart';

class AnalyticsProvider extends ChangeNotifier {
  final ApiClient _apiClient;

  AnalyticsProvider(this._apiClient);

  Map<String, dynamic>? _summary;
  List<Map<String, dynamic>> _heatmapData = [];
  List<Map<String, dynamic>> _slaStatus = [];
  bool _isLoading = false;
  String? _error;

  // Getters
  Map<String, dynamic>? get summary => _summary;
  List<Map<String, dynamic>> get heatmapData => _heatmapData;
  List<Map<String, dynamic>> get slaStatus => _slaStatus;
  bool get isLoading => _isLoading;
  String? get error => _error;

  Future<void> loadAnalytics() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      // Load all analytics data
      final futures = await Future.wait([
        _apiClient.getAnalyticsSummary(),
        _apiClient.getHeatmapData(),
        _apiClient.getSLAStatus(),
      ]);

      _summary = futures[0] as Map<String, dynamic>;
      _heatmapData = futures[1] as List<Map<String, dynamic>>;
      _slaStatus = futures[2] as List<Map<String, dynamic>>;

    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> refreshSummary() async {
    try {
      _summary = await _apiClient.getAnalyticsSummary();
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<void> refreshHeatmap({String window = '24h'}) async {
    try {
      _heatmapData = await _apiClient.getHeatmapData(window: window);
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<void> refreshSLAStatus() async {
    try {
      _slaStatus = await _apiClient.getSLAStatus();
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  // Helper methods for data processing
  int get totalOpenTickets {
    if (_summary == null) return 0;
    final openByQueue = _summary!['open_by_queue'] as Map<String, dynamic>? ?? {};
    return openByQueue.values.fold<int>(0, (sum, count) => sum + (count as int));
  }

  List<Map<String, dynamic>> get priorityBreakdown {
    final breakdown = <String, int>{
      'P0': 0,
      'P1': 0,
      'P2': 0,
      'P3': 0,
    };

    for (final ticket in _slaStatus) {
      final priority = ticket['priority'] as String? ?? 'P3';
      breakdown[priority] = (breakdown[priority] ?? 0) + 1;
    }

    return breakdown.entries
        .map((e) => {'priority': e.key, 'count': e.value})
        .toList();
  }

  List<Map<String, dynamic>> get atRiskTickets {
    return _slaStatus
        .where((ticket) => ticket['at_risk'] == true || ticket['breached'] == true)
        .toList();
  }
}
