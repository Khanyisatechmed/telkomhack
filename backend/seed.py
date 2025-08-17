#!/usr/bin/env python3
"""
Seed script to initialize the in-memory data stores.
Run this before starting the FastAPI server.
"""

import sys
import os

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'apps', 'backend'))

from app.services import store

def main():
    """Load seed data into memory stores"""
    print("=" * 50)
    print("SLA Customer Support System - Seed Data Loader")
    print("=" * 50)

    try:
        store.seed()

        print("\nSeed data loaded successfully!")
        print(f"- Profiles: {len(store.PROFILES)}")
        print(f"- Legacy Patterns: {len(store.LEGACY_PATTERNS)}")
        print(f"- Tickets: {len(store.TICKETS)}")

        # Display some sample data
        print("\nSample B-numbers for testing:")
        for b_number in list(store.PROFILES.keys())[:3]:
            profile = store.PROFILES[b_number]
            print(f"- {b_number}: {profile.name} ({profile.region})")

        print("\nLegacy patterns available:")
        for pattern_id, pattern in list(store.LEGACY_PATTERNS.items())[:3]:
            print(f"- {pattern_id}: {pattern.intent.value} - {pattern.customer_copy[:50]}...")

        print("\n" + "=" * 50)
        print("Ready to start the FastAPI server!")
        print("Run: uvicorn app.main:app --reload --port 8000")
        print("=" * 50)

    except Exception as e:
        print(f"Error loading seed data: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
