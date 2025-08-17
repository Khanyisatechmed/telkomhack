import 'package:flutter/material.dart';

class TicketsPage extends StatelessWidget {
  const TicketsPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Support Tickets'),
      ),
      body: const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.support, size: 64),
            SizedBox(height: 16),
            Text(
              'Tickets Page',
              style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            ),
            Text('Coming Soon...'),
          ],
        ),
      ),
    );
  }
}
