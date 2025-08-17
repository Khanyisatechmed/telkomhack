import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'routes.dart';
import 'theme.dart';
import 'services/api_client.dart';
import 'providers/chat_provider.dart';
import 'providers/ticket_provider.dart';
import 'providers/analytics_provider.dart';

void main() {
  runApp(const SLASupportApp());
}

class SLASupportApp extends StatelessWidget {
  const SLASupportApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<ApiClient>(
          create: (_) => ApiClient(baseUrl: 'http://localhost:8000'),
        ),
        ChangeNotifierProvider<ChatProvider>(
          create: (context) => ChatProvider(context.read<ApiClient>()),
        ),
        ChangeNotifierProvider<TicketProvider>(
          create: (context) => TicketProvider(context.read<ApiClient>()),
        ),
        ChangeNotifierProvider<AnalyticsProvider>(
          create: (context) => AnalyticsProvider(context.read<ApiClient>()),
        ),
      ],
      child: MaterialApp.router(
        title: 'SLA Customer Support',
        theme: AppTheme.lightTheme,
        routerConfig: AppRouter.router,
        debugShowCheckedModeBanner: false,
      ),
    );
  }
}
