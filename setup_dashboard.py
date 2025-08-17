#!/usr/bin/env python3
"""
SLA Customer Support Dashboard Setup Script
Automatically sets up and runs the enhanced visual dashboard
"""

import subprocess
import sys
import os
import time
import requests
from pathlib import Path

def check_requirements():
    """Check if all required packages are installed"""
    required_packages = [
        'streamlit',
        'pandas',
        'plotly',
        'requests',
        'numpy'
    ]

    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} is missing")

    if missing_packages:
        print(f"\n📦 Installing missing packages: {', '.join(missing_packages)}")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
        print("✅ All packages installed successfully!")

    return True

def check_backend_status():
    """Check if the FastAPI backend is running"""
    try:
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            print("✅ Backend API is running")
            return True
        else:
            print(f"⚠️ Backend API returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException:
        print("❌ Backend API is not running")
        return False

def start_backend():
    """Start the FastAPI backend if not running"""
    backend_dir = Path("apps/backend")

    if not backend_dir.exists():
        backend_dir = Path("backend")

    if not backend_dir.exists():
        print("❌ Backend directory not found. Please ensure you're in the project root.")
        return False

    print("🚀 Starting FastAPI backend...")

    # Change to backend directory and start uvicorn
    os.chdir(backend_dir)

    try:
        # Start backend in background
        process = subprocess.Popen([
            sys.executable, '-m', 'uvicorn',
            'app.main:app',
            '--reload',
            '--port', '8000'
        ])

        # Wait for backend to start
        print("⏳ Waiting for backend to start...")
        time.sleep(10)

        # Check if backend is running
        if check_backend_status():
            print("✅ Backend started successfully!")
            return True
        else:
            print("❌ Failed to start backend")
            return False

    except Exception as e:
        print(f"❌ Error starting backend: {e}")
        return False

def run_dashboard():
    """Run the Streamlit dashboard"""
    print("🎨 Starting Enhanced Visual Dashboard...")

    # Go back to root directory
    os.chdir("../..")

    try:
        # Run Streamlit dashboard
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run',
            'admin_dashboard_visual.py',
            '--server.port', '8501',
            '--server.address', '0.0.0.0'
        ])
    except KeyboardInterrupt:
        print("\n👋 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error running dashboard: {e}")

def main():
    """Main setup and run function"""
    print("🏢 SLA Customer Support - Enhanced Visual Dashboard Setup")
    print("=" * 60)

    # Step 1: Check requirements
    print("\n1️⃣ Checking Python packages...")
    check_requirements()

    # Step 2: Check backend status
    print("\n2️⃣ Checking backend status...")
    backend_running = check_backend_status()

    # Step 3: Start backend if needed
    if not backend_running:
        print("\n3️⃣ Starting backend...")
        backend_started = start_backend()
        if not backend_started:
            print("❌ Cannot proceed without backend. Please start it manually:")
            print("   cd apps/backend")
            print("   uvicorn app.main:app --reload --port 8000")
            return

    # Step 4: Run dashboard
    print("\n4️⃣ Starting dashboard...")
    print("🌐 Dashboard will be available at: http://localhost:8501")
    print("🔗 Backend API docs at: http://localhost:8000/docs")
    print("💬 Customer chat at: http://localhost:5000 (if Flutter is running)")
    print("\n" + "=" * 60)

    run_dashboard()

if __name__ == "__main__":
    main()
