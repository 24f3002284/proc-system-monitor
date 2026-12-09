# Linux System Monitor built on /proc

A mini top/htop written in Python. Reads kernel data from /proc every second
and shows CPU, memory, processes, TCP connections and disk I/O.

## Requirements
- Linux (tested on Ubuntu 22.04 under WSL2), Python 3.10
- pip install rich

## How to run
cd sysmon
sudo python3 main.py        (sudo is needed to see other users' processes)
Press Ctrl+C to stop.

## Files
- main.py: the live dashboard
- collectors/cpu.py, memory.py, process.py, summary.py, network.py, disk.py:
  each reads /proc files and returns data
