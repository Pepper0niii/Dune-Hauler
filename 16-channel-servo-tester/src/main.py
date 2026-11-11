# 16 Channel Servo Tester - runs automatically at boot. All the start-up code is in start.py (compiled, in flash).
import sys
if '/rom' in sys.path:
    sys.path.remove('/rom')
sys.path.insert(0, '/rom')
import start
start.go()
