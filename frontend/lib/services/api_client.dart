import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiClient {
  final String baseUrl;

  ApiClient({required this.baseUrl});

  Map<String, String> get _headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };

  // Chat endpoints
  Future<Map<String, dynamic>> sendChatMessage({
    required String sessionId,
    required String text,
    String? bNumber,
    String? locale,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/chat/message'),
      headers: _headers,
      body: jsonEncode({
        'session_id': sessionId,
        'text': text,
        if (bNumber != null) 'b_number': bNumber,
        if (locale != null) 'locale': locale,
      }),
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to send message: ${response.statusCode}');
    }
  }

  // Ticket endpoints
  Future<List<Map<String, dynamic>>> getTickets({
    String? status,
    String? queue,
    String? priority,
  }) async {
    final queryParams = <String, String>{};
    if (status != null) queryParams['status'] = status;
    if (queue != null) queryParams['queue'] = queue;
    if (priority != null) queryParams['priority'] = priority;

    final uri = Uri.parse('$baseUrl/intake/tickets').replace(
      queryParameters: queryParams.isEmpty ? null : queryParams,
    );

    final response = await http.get(uri, headers: _headers);

    if (response.statusCode == 200) {
      return List<Map<String, dynamic>>.from(jsonDecode(response.body));
    } else {
      throw Exception('Failed to get tickets: ${response.statusCode}');
    }
  }

  Future<Map<String, dynamic>> getTicket(String ticketId) async {
    final response = await http.get(
      Uri.parse('$baseUrl/intake/tickets/$ticketId'),
      headers: _headers,
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to get ticket: ${response.statusCode}');
    }
  }

  Future<void> respondToTicket(String ticketId, String note, String by) async {
    final response = await http.post(
      Uri.parse('$baseUrl/intake/tickets/$ticketId/respond'),
      headers: _headers,
      body: jsonEncode({
        'note': note,
        'by': by,
      }),
    );

    if (response.statusCode != 200) {
      throw Exception('Failed to respond to ticket: ${response.statusCode}');
    }
  }

  Future<void> resolveTicket(String ticketId, String resolution) async {
    final response = await http.post(
      Uri.parse('$baseUrl/intake/tickets/$ticketId/resolve'),
      headers: _headers,
      body: jsonEncode({
        'resolution': resolution,
      }),
    );

    if (response.statusCode != 200) {
      throw Exception('Failed to resolve ticket: ${response.statusCode}');
    }
  }

  // Profile endpoints
  Future<Map<String, dynamic>> getProfile(String bNumber) async {
    final response = await http.get(
      Uri.parse('$baseUrl/profiles/$bNumber'),
      headers: _headers,
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to get profile: ${response.statusCode}');
    }
  }

  // Analytics endpoints
  Future<Map<String, dynamic>> getAnalyticsSummary() async {
    final response = await http.get(
      Uri.parse('$baseUrl/analytics/summary'),
      headers: _headers,
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to get analytics: ${response.statusCode}');
    }
  }

  Future<List<Map<String, dynamic>>> getHeatmapData({String window = '24h'}) async {
    final response = await http.get(
      Uri.parse('$baseUrl/analytics/heatmap?window=$window'),
      headers: _headers,
    );

    if (response.statusCode == 200) {
      return List<Map<String, dynamic>>.from(jsonDecode(response.body));
    } else {
      throw Exception('Failed to get heatmap data: ${response.statusCode}');
    }
  }

  Future<List<Map<String, dynamic>>> getSLAStatus() async {
    final response = await http.get(
      Uri.parse('$baseUrl/analytics/sla_status'),
      headers: _headers,
    );

    if (response.statusCode == 200) {
      return List<Map<String, dynamic>>.from(jsonDecode(response.body));
    } else {
      throw Exception('Failed to get SLA status: ${response.statusCode}');
    }
  }
}
