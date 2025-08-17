import 'package:flutter/foundation.dart';
import '../services/api_client.dart';

class TroubleshootingStep {
  final String id;
  final String title;
  final String instructions;
  final String? estimatedTime;

  TroubleshootingStep({
    required this.id,
    required this.title,
    required this.instructions,
    this.estimatedTime,
  });

  factory TroubleshootingStep.fromJson(Map<String, dynamic> json) {
    return TroubleshootingStep(
      id: json['id'] ?? '',
      title: json['title'] ?? '',
      instructions: json['instructions'] ?? '',
      estimatedTime: json['estimated_time'],
    );
  }
}

class ChatMessage {
  final String from;
  final String text;
  final DateTime timestamp;
  final List<String>? playbookSteps;
  final String? complaintId;
  final List<TroubleshootingStep>? troubleshootingSteps;
  final bool? troubleshootingActive;

  ChatMessage({
    required this.from,
    required this.text,
    required this.timestamp,
    this.playbookSteps,
    this.complaintId,
    this.troubleshootingSteps,
    this.troubleshootingActive,
  });
}

class ChatProvider extends ChangeNotifier {
  final ApiClient _apiClient;

  ChatProvider(this._apiClient);

  String _sessionId = '';
  bool _isVerified = false;
  String? _bNumber;
  List<ChatMessage> _messages = [];
  bool _isLoading = false;
  String? _error;
  String? _currentComplaintId;
  List<String>? _currentPlaybook;

  // Troubleshooting state management
  bool _troubleshootingActive = false;
  List<TroubleshootingStep>? _troubleshootingSteps;
  int? _currentTroubleshootingStep;
  List<String> _attemptedSteps = [];
  String? _originalIssue;

  // Getters
  String get sessionId => _sessionId;
  bool get isVerified => _isVerified;
  String? get bNumber => _bNumber;
  List<ChatMessage> get messages => _messages;
  bool get isLoading => _isLoading;
  String? get error => _error;
  String? get currentComplaintId => _currentComplaintId;
  List<String>? get currentPlaybook => _currentPlaybook;

  // Troubleshooting getters
  bool get troubleshootingActive => _troubleshootingActive;
  List<TroubleshootingStep>? get troubleshootingSteps => _troubleshootingSteps;
  int? get currentTroubleshootingStep => _currentTroubleshootingStep;
  List<String> get attemptedSteps => _attemptedSteps;
  String? get originalIssue => _originalIssue;

  // Computed getters for troubleshooting
  TroubleshootingStep? get currentStep {
    if (_troubleshootingSteps == null || _currentTroubleshootingStep == null) {
      return null;
    }
    if (_currentTroubleshootingStep! < _troubleshootingSteps!.length) {
      return _troubleshootingSteps![_currentTroubleshootingStep!];
    }
    return null;
  }

  bool get hasMoreSteps {
    if (_troubleshootingSteps == null || _currentTroubleshootingStep == null) {
      return false;
    }
    return _currentTroubleshootingStep! < _troubleshootingSteps!.length - 1;
  }

  int get troubleshootingProgress {
    if (_troubleshootingSteps == null || _currentTroubleshootingStep == null) {
      return 0;
    }
    return ((_currentTroubleshootingStep! + 1) / _troubleshootingSteps!.length * 100).round();
  }

  void initialize() {
    _sessionId = 'sess_${DateTime.now().millisecondsSinceEpoch}';
    _messages = [];
    _isVerified = false;
    _bNumber = null;
    _currentComplaintId = null;
    _currentPlaybook = null;
    _clearTroubleshootingState();
    notifyListeners();
  }

  Future<void> sendMessage(String text) async {
    if (text.trim().isEmpty) return;

    _error = null;
    _isLoading = true;

    // Add user message
    _messages.add(ChatMessage(
      from: 'user',
      text: text,
      timestamp: DateTime.now(),
    ));
    notifyListeners();

    try {
      final response = await _apiClient.sendChatMessage(
        sessionId: _sessionId,
        text: text,
        bNumber: _extractBNumber(text),
      );

      _isVerified = response['verified'] ?? false;

      // Handle troubleshooting state from response
      _handleTroubleshootingResponse(response);

      // Add bot response
      _messages.add(ChatMessage(
        from: 'bot',
        text: response['message'] ?? 'No response',
        timestamp: DateTime.now(),
        playbookSteps: response['playbook_steps'] != null
            ? List<String>.from(response['playbook_steps'])
            : null,
        complaintId: response['complaint_id'],
        troubleshootingSteps: _troubleshootingSteps,
        troubleshootingActive: _troubleshootingActive,
      ));

      if (response['complaint_id'] != null) {
        _currentComplaintId = response['complaint_id'];
      }

      if (response['playbook_steps'] != null) {
        _currentPlaybook = List<String>.from(response['playbook_steps']);
      }

    } catch (e) {
      _error = e.toString();
      _messages.add(ChatMessage(
        from: 'system',
        text: 'Error: Unable to send message. Please try again.',
        timestamp: DateTime.now(),
      ));
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void _handleTroubleshootingResponse(Map<String, dynamic> response) {
    // Check if troubleshooting is starting
    if (response['troubleshooting_active'] == true) {
      _troubleshootingActive = true;

      // Parse troubleshooting steps
      if (response['troubleshooting_steps'] != null) {
        _troubleshootingSteps = (response['troubleshooting_steps'] as List)
            .map((step) => TroubleshootingStep.fromJson(step as Map<String, dynamic>))
            .toList();
        _currentTroubleshootingStep = 0;
      }

      // Store original issue if this is the start
      if (_originalIssue == null && _messages.isNotEmpty) {
        _originalIssue = _messages.last.text;
      }
    }

    // Check if troubleshooting ended (resolution or escalation)
    if (response['troubleshooting_active'] == false ||
        response['complaint_id'] != null ||
        response['resolution_type'] != null ||
        response['escalated_after_troubleshooting'] == true) {
      _clearTroubleshootingState();
    }
  }

  void _clearTroubleshootingState() {
    _troubleshootingActive = false;
    _troubleshootingSteps = null;
    _currentTroubleshootingStep = null;
    _attemptedSteps.clear();
    _originalIssue = null;
  }

  // Troubleshooting action methods
  Future<void> markStepCompleted({required bool successful}) async {
    if (!_troubleshootingActive || currentStep == null) return;

    // Add current step to attempted steps
    _attemptedSteps.add(currentStep!.id);

    // Send response to backend
    if (successful) {
      await sendMessage('Yes, that fixed the issue!');
    } else {
      await sendMessage('No, the issue persists.');
    }
  }

  Future<void> skipToEscalation() async {
    if (!_troubleshootingActive) return;

    await sendMessage('escalate');
  }

  Future<void> provideTroubleshootingFeedback(String feedback) async {
    if (!_troubleshootingActive) return;

    await sendMessage(feedback);
  }

  // Quick response methods for troubleshooting
  Future<void> confirmStepWorked() async {
    await markStepCompleted(successful: true);
  }

  Future<void> confirmStepDidNotWork() async {
    await markStepCompleted(successful: false);
  }

  Future<void> requestAgentEscalation() async {
    await skipToEscalation();
  }

  void escalateToAgent() {
    if (_troubleshootingActive) {
      // If in troubleshooting mode, use the escalation flow
      skipToEscalation();
    } else {
      // Standard escalation flow
      _messages.add(ChatMessage(
        from: 'bot',
        text: 'I\'m connecting you with one of our support agents. Please wait a moment...',
        timestamp: DateTime.now(),
      ));

      // In a real implementation, this would trigger agent assignment
      Future.delayed(const Duration(seconds: 2), () {
        _messages.add(ChatMessage(
          from: 'system',
          text: 'You have been added to the support queue. An agent will be with you shortly. Your complaint ID is: $_currentComplaintId',
          timestamp: DateTime.now(),
        ));
        notifyListeners();
      });

      notifyListeners();
    }
  }

  void clearChat() {
    _messages.clear();
    _isVerified = false;
    _bNumber = null;
    _currentComplaintId = null;
    _currentPlaybook = null;
    _error = null;
    _clearTroubleshootingState();
    notifyListeners();
  }

  String? _extractBNumber(String text) {
    // Simple B-number extraction
    final regex = RegExp(r'B\d{7}', caseSensitive: false);
    final match = regex.firstMatch(text.toUpperCase());
    return match?.group(0);
  }

  // Helper methods for UI
  String getTroubleshootingStatusText() {
    if (!_troubleshootingActive) return '';

    if (_troubleshootingSteps == null || _currentTroubleshootingStep == null) {
      return 'Starting troubleshooting...';
    }

    return 'Step ${_currentTroubleshootingStep! + 1} of ${_troubleshootingSteps!.length}';
  }

  String? getCurrentStepInstructions() {
    return currentStep?.instructions;
  }

  String? getCurrentStepTitle() {
    return currentStep?.title;
  }

  String? getCurrentStepEstimatedTime() {
    return currentStep?.estimatedTime;
  }

  // Check if user can escalate during troubleshooting
  bool canEscalateDuringTroubleshooting() {
    // Allow escalation after attempting at least one step
    return _troubleshootingActive && _attemptedSteps.isNotEmpty;
  }

  // Get troubleshooting summary for display
  Map<String, dynamic> getTroubleshootingSummary() {
    return {
      'active': _troubleshootingActive,
      'originalIssue': _originalIssue,
      'totalSteps': _troubleshootingSteps?.length ?? 0,
      'currentStep': (_currentTroubleshootingStep ?? 0) + 1,
      'attemptedSteps': _attemptedSteps.length,
      'progress': troubleshootingProgress,
      'canEscalate': canEscalateDuringTroubleshooting(),
    };
  }
}
