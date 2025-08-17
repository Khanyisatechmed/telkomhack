import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'pages/chat_page.dart';
import 'pages/tickets_page.dart';
import 'pages/ticket_detail_page.dart';
import 'pages/dashboard_page.dart';

class AppRouter {
  static final GoRouter router = GoRouter(
    initialLocation: '/chat',
    routes: [
      GoRoute(
        path: '/chat',
        name: 'chat',
        builder: (context, state) => const ChatPage(),
      ),
      GoRoute(
        path: '/tickets',
        name: 'tickets',
        builder: (context, state) => const TicketsPage(),
      ),
      GoRoute(
        path: '/tickets/:id',
        name: 'ticket-detail',
        builder: (context, state) {
          final ticketId = state.pathParameters['id']!;
          return TicketDetailPage(ticketId: ticketId);
        },
      ),
      GoRoute(
        path: '/dashboard',
        name: 'dashboard',
        builder: (context, state) => const DashboardPage(),
      ),
    ],
  );
}
