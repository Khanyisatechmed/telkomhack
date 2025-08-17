import 'package:flutter/foundation.dart';
import '../services/api_client.dart';

class TicketProvider extends ChangeNotifier {
  final ApiClient _apiClient;

  TicketProvider(this._apiClient);

  List<Map<String, dynamic>> _tickets = [];
  Map<String, dynamic>? _selectedTicket;
  Map<String, dynamic>? _selectedProfile;
  bool _isLoading = false;
  String? _error;

  // Filter states
  String? _statusFilter;
  String? _queueFilter;
  String? _priorityFilter;

  // Getters
  List<Map<String, dynamic>> get tickets => _tickets;
  Map<String, dynamic>? get selectedTicket => _selectedTicket;
  Map<String, dynamic>? get selectedProfile => _selectedProfile;
  bool get isLoading => _isLoading;
  String? get error => _error;
  String? get statusFilter => _statusFilter;
  String? get queueFilter => _queueFilter;
  String? get priorityFilter => _priorityFilter;

  Future<void> loadTickets() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      _tickets = await _apiClient.getTickets(
        status: _statusFilter,
        queue: _queueFilter,
        priority: _priorityFilter,
      );
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadTicketDetail(String ticketId) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      _selectedTicket = await _apiClient.getTicket(ticketId);

      // Load customer profile
      if (_selectedTicket != null && _selectedTicket!['customer'] != null) {
        final bNumber = _selectedTicket!['customer']['b_number'];
        if (bNumber != null) {
          try {
            _selectedProfile = await _apiClient.getProfile(bNumber);
          } catch (e) {
            print('Could not load profile: $e');
            _selectedProfile = null;
          }
        }
      }
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> respondToTicket(String ticketId, String note) async {
    try {
      await _apiClient.respondToTicket(ticketId, note, 'agent');

      // Reload ticket detail to get updated history
      if (_selectedTicket != null && _selectedTicket!['id'] == ticketId) {
        await loadTicketDetail(ticketId);
      }

      // Reload tickets list
      await loadTickets();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<void> resolveTicket(String ticketId, String resolution) async {
    try {
      await _apiClient.resolveTicket(ticketId, resolution);

      // Reload ticket detail
      if (_selectedTicket != null && _selectedTicket!['id'] == ticketId) {
        await loadTicketDetail(ticketId);
      }

      // Reload tickets list
      await loadTickets();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  void setStatusFilter(String? status) {
    _statusFilter = status;
    notifyListeners();
    loadTickets();
  }

  void setQueueFilter(String? queue) {
    _queueFilter = queue;
    notifyListeners();
    loadTickets();
  }

  void setPriorityFilter(String? priority) {
    _priorityFilter = priority;
    notifyListeners();
    loadTickets();
  }

  void clearFilters() {
    _statusFilter = null;
    _queueFilter = null;
    _priorityFilter = null;
    notifyListeners();
    loadTickets();
  }

  void clearSelectedTicket() {
    _selectedTicket = null;
    _selectedProfile = null;
    notifyListeners();
  }
}
