#!/usr/bin/env python3
"""Standalone runner for EPRA Tariff Simulation Tool"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.cli_demo import main

if __name__ == '__main__':
    main()
