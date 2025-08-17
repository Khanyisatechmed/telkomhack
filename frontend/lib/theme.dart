import 'package:flutter/material.dart';

class AppTheme {
  // Color palette
  static const Color primaryColor = Color(0xFF1976D2);
  static const Color secondaryColor = Color(0xFF03DAC6);
  static const Color errorColor = Color(0xFFB00020);
  static const Color warningColor = Color(0xFFFF9800);
  static const Color successColor = Color(0xFF4CAF50);

  // Priority colors
  static const Color p0Color = Color(0xFFD32F2F); // Critical - Red
  static const Color p1Color = Color(0xFFFF9800); // High - Orange
  static const Color p2Color = Color(0xFFFFC107); // Medium - Amber
  static const Color p3Color = Color(0xFF4CAF50); // Low - Green

  // Sentiment colors
  static const Color negativeColor = Color(0xFFE57373);
  static const Color neutralColor = Color(0xFF90A4AE);
  static const Color positiveColor = Color(0xFF81C784);

  static ThemeData lightTheme = ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(
      seedColor: primaryColor,
      brightness: Brightness.light,
    ),

    // AppBar theme
    appBarTheme: const AppBarTheme(
      centerTitle: true,
      elevation: 0,
      scrolledUnderElevation: 1,
    ),

    // Card theme
    cardTheme: CardTheme(
      elevation: 2,
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
    ),

    // Chip theme
    chipTheme: ChipThemeData(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
      ),
    ),

    // Input decoration theme
    inputDecorationTheme: InputDecorationTheme(
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
      ),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
    ),

    // Elevated button theme
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(8),
        ),
      ),
    ),
  );

  // Utility methods for colors
  static Color getPriorityColor(String priority) {
    switch (priority.toUpperCase()) {
      case 'P0':
        return p0Color;
      case 'P1':
        return p1Color;
      case 'P2':
        return p2Color;
      case 'P3':
        return p3Color;
      default:
        return neutralColor;
    }
  }

  static Color getSentimentColor(String sentiment) {
    switch (sentiment.toLowerCase()) {
      case 'negative':
        return negativeColor;
      case 'positive':
        return positiveColor;
      case 'neutral':
      default:
        return neutralColor;
    }
  }

  static Color getStatusColor(String status) {
    switch (status.toLowerCase()) {
      case 'resolved':
        return successColor;
      case 'escalated':
      case 'breached':
        return errorColor;
      case 'in_progress':
        return warningColor;
      case 'new':
      default:
        return neutralColor;
    }
  }
}
