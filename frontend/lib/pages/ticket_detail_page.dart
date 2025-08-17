import 'package:flutter/material.dart';

class TicketDetailPage extends StatelessWidget {
  final String ticketId;

  const TicketDetailPage({super.key, required this.ticketId});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Ticket Details'),
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.receipt, size: 64),
            const SizedBox(height: 16),
            const Text(
              'Ticket Detail Page',
              style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            ),
            Text('Ticket ID: $ticketId'),
            const Text('Coming Soon...'),
          ],
        ),
      ),
    );
  }
}
