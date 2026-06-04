#!/usr/bin/env python3
"""Entrypoint: python3 -m denia"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from denia.main import main

if __name__ == "__main__":
    main()
