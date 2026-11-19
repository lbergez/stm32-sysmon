#!/usr/bin/env python3
"""
sysmon host script, runs on the PC.

Once a second, sends one line of PC stats to the STM32 over the Nucleo's USB serial port:

    cpu,ram,used_mb,total_mb,gpu,uptime_s,bat,bat_min,down,up,clock_s\n
    e.g.  234,581,9520,16264,-1,272345,87,134,23,4,52327

    cpu, ram, gpu   tenths of a percent (234 = 23.4%). gpu is -1 with no NVIDIA GPU / nvidia-smi
    used_mb         RAM in use, in MB
    total_mb        total RAM, in MB
    uptime_s        how long the PC has been on, in seconds
    bat             battery charge, 0-100 %. -1 if there's no battery (desktop)
    bat_min         minutes of battery left. -1 = plugged in, -2 = unknown / no battery
    down, up        network download / upload speed, in tenths of MB/s (23 = 2.3 MB/s)
    clock_s         time of day, in seconds since midnight (52327 = 14:32:07)

Everything is a whole number so the STM32 only has to read integers.

Usage:
    python -m pip install psutil pyserial
    python sysmon_host.py               # finds the Nucleo's ST-Link port by itself
    python sysmon_host.py --port COM5   # or tell it which port
    python sysmon_host.py --list        # show all serial ports

Close PuTTY first: only one program can have the COM port open at a time.
"""

import argparse
import shutil
import subprocess
import sys
import time
from datetime import datetime

try:
    import psutil
    import serial
    from serial.tools import list_ports
except ImportError:
    print("missing packages, run:  python -m pip install psutil pyserial")
    sys.exit(1)

BAUD = 115200          # has to match uart_setup(115200) on the STM32
STLINK_VID = 0x0483    # STMicroelectronics USB vendor id (the Nucleo's ST-Link)


def find_stlink_port():
    """Look for the Nucleo's ST-Link virtual COM port. Returns e.g. 'COM5' or None."""
    for port in list_ports.comports():
        text = f"{port.description} {port.manufacturer or ''}".lower()
        if port.vid == STLINK_VID or "stlink" in text or "st-link" in text or "stmicro" in text:
            return port.device
    return None


def gpu_percent(nvidia_smi):
    """GPU load % from nvidia-smi, or None if there's no NVIDIA GPU."""
    if not nvidia_smi:
        return None
    try:
        result = subprocess.run(
            [nvidia_smi, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=2,
        )
        return float(result.stdout.strip().splitlines()[0])   # first GPU only
    except (subprocess.SubprocessError, ValueError, IndexError, OSError):
        return None


def battery_stats():
    """(charge %, minutes left). (-1, -2) with no battery. Minutes left: -1 plugged in, -2 unknown."""
    try:
        bat = psutil.sensors_battery()
    except Exception:
        bat = None
    if bat is None:
        return -1, -2
    percent = round(bat.percent)
    if bat.power_plugged:
        minutes = -1
    elif (bat.secsleft in (psutil.POWER_TIME_UNKNOWN, psutil.POWER_TIME_UNLIMITED)
          or bat.secsleft < 0 or bat.secsleft > 48 * 3600):
        # unknown. Some laptops report 0xFFFFFFFF (about 136 years) instead of psutil's "unknown"
        minutes = -2
    else:
        minutes = bat.secsleft // 60
    return percent, minutes


def stats_line(nvidia_smi):
    """Measure the PC and build the line the STM32 expects. Takes ~1 s (the CPU measurement)."""
    net_before = psutil.net_io_counters()
    t_before = time.time()
    cpu = psutil.cpu_percent(interval=1)          # average CPU load over the next 1 second
    net_after = psutil.net_io_counters()
    seconds = time.time() - t_before

    # network speed = bytes moved during that second / time, in tenths of MB/s
    mb = 1024 * 1024
    down_x10 = round((net_after.bytes_recv - net_before.bytes_recv) / seconds / mb * 10)
    up_x10 = round((net_after.bytes_sent - net_before.bytes_sent) / seconds / mb * 10)

    mem = psutil.virtual_memory()
    gpu = gpu_percent(nvidia_smi)
    used_mb = (mem.total - mem.available) // mb
    total_mb = mem.total // mb
    gpu_x10 = round(gpu * 10) if gpu is not None else -1
    uptime_s = int(time.time() - psutil.boot_time())
    bat, bat_min = battery_stats()
    now = datetime.now()
    clock_s = now.hour * 3600 + now.minute * 60 + now.second

    return (f"{round(cpu * 10)},{round(mem.percent * 10)},{used_mb},{total_mb},{gpu_x10},{uptime_s},"
            f"{bat},{bat_min},{down_x10},{up_x10},{clock_s}\n")


def main():
    parser = argparse.ArgumentParser(description="Send PC stats to the STM32 sysmon display.")
    parser.add_argument("--port", help="serial port, e.g. COM5 or /dev/ttyACM0 (default: auto-detect)")
    parser.add_argument("--list", action="store_true", help="list serial ports and exit")
    args = parser.parse_args()

    if args.list:
        for p in list_ports.comports():
            vid = f"{p.vid:04X}" if p.vid is not None else "----"
            print(f"{p.device:15} vid={vid}  {p.description}")
        return

    nvidia_smi = shutil.which("nvidia-smi")
    print(f"GPU source: {'nvidia-smi' if nvidia_smi else 'none (will show N/A)'}")
    bat, _ = battery_stats()
    print(f"battery: {'found' if bat >= 0 else 'none (will show N/A)'}")

    # keep going if the board gets unplugged/reset, just reconnect
    while True:
        port = args.port or find_stlink_port()
        if port is None:
            print("no ST-Link port found (is the Nucleo plugged in?), retrying... "
                  "use --list to see ports, --port to pick one")
            time.sleep(2)
            continue
        try:
            with serial.Serial(port, BAUD, timeout=1) as ser:
                print(f"connected to {port} at {BAUD} baud, sending stats once a second (Ctrl+C to stop)")
                while True:
                    line = stats_line(nvidia_smi)
                    ser.write(line.encode("ascii"))
                    print(f"sent {line.strip()}")
        except serial.SerialException as e:
            print(f"lost {port}: {e}\nretrying in 2s (close PuTTY if it has the port open)")
            time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nbye")
