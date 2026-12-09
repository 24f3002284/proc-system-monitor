import time
from collections import deque
from rich.live import Live
from rich.table import Table
from rich.console import Group
from rich.panel import Panel

from collectors.cpu import read_cpu_times, cpu_usage
from collectors.memory import read_meminfo
from collectors.process import list_processes, snapshot_ticks, CLK_TCK
from collectors.summary import read_summary, format_uptime
from collectors.network import read_tcp
from collectors.disk import DiskSampler

INTERVAL = 1.0
SPARK = "▁▂▃▄▅▆▇█"
history = deque(maxlen=60)          # last 60 overall-CPU readings
disk_sampler = DiskSampler()

def bar(pct, width=20):
    filled = int(width * pct / 100)
    color = "green" if pct < 50 else "yellow" if pct < 80 else "red"
    return f"[{color}]{'█' * filled}{'░' * (width - filled)}[/] {pct:5.1f}%"

def sparkline(values):
    top = max(10, max(values))            # scale to the biggest recent value (at least 10%)
    return "".join(SPARK[min(7, int(v / top * 7))] for v in values)

def build(prev_cpu, cur_cpu, prev_ticks, cur_ticks):
    # Summary line
    s = read_summary()
    summary = (f"Uptime: {format_uptime(s['uptime'])}    "
               f"Load avg (1/5/15 min): {' '.join(s['load'])}    "
               f"Threads runnable/total: {s['running']}/{s['total']}")

    # CPU panel: overall + history + per core
    overall = cpu_usage(prev_cpu["cpu"], cur_cpu["cpu"])
    history.append(overall)
    cpu_table = Table(show_header=False, box=None)
    cpu_table.add_row("overall", bar(overall))
    cpu_table.add_row("last 60s", sparkline(history))
    
    cores = [(n, cpu_usage(prev_cpu[n], cur_cpu[n])) for n in cur_cpu if n != "cpu"]
    cores.sort(key=lambda c: c[1], reverse=True)
    for name, pct in cores[:6]:
        cpu_table.add_row(name, bar(pct))

    # Memory panel
    m = read_meminfo()
    used = m["MemTotal"] - m["MemAvailable"]
    mem_text = f"Memory {bar(100 * used / m['MemTotal'])}  {used/1024:.0f} / {m['MemTotal']/1024:.0f} MB"

    # Process table
    procs = list_processes()
    for p in procs:
        pid = p["pid"]
        if pid in prev_ticks and pid in cur_ticks:
            p["cpu"] = 100 * (cur_ticks[pid] - prev_ticks[pid]) / CLK_TCK / INTERVAL
        else:
            p["cpu"] = 0.0
    procs.sort(key=lambda p: p["cpu"], reverse=True)

    pt = Table(title="Top processes")
    for col in ("PID", "NAME", "STATE", "CPU%", "RSS(MB)"):
        pt.add_column(col)
    for p in procs[:4]:
        style = "bold red" if p["cpu"] > 80 else ""
        pt.add_row(p["pid"], p["name"], p["state"], f"{p['cpu']:.1f}",
                   f"{p.get('rss_kb', 0)/1024:.1f}", style=style)

    nt = Table(title="TCP connections")
    for col in ("LOCAL", "REMOTE", "STATE", "PID", "PROCESS"):
        nt.add_column(col)
    for c in read_tcp()[:4]:
        nt.add_row(c["local"], c["remote"], c["state"], str(c["pid"]), c["name"])

    devices, io_procs = disk_sampler.sample()
    dtab = Table(title="Disk I/O")
    for col in ("DEVICE", "READ MB/s", "WRITE MB/s"):
        dtab.add_column(col)
    for name, d in devices.items():
        dtab.add_row(name, f"{d['read_mb_s']:.2f}", f"{d['write_mb_s']:.2f}")
    itab = Table(title="Top disk I/O processes")
    for col in ("PID", "NAME", "READ KB/s", "WRITE KB/s"):
        itab.add_column(col)
    for p in io_procs[:3]:
        style = "bold red" if p["write_kb_s"] + p["read_kb_s"] > 10240 else ""
        itab.add_row(p["pid"], p["name"], f"{p['read_kb_s']:.0f}", f"{p['write_kb_s']:.0f}", style=style)

    return Group(Panel(summary, title="System"), Panel(cpu_table, title="CPU"),
                 Panel(mem_text, title="Memory"), pt, nt, dtab, itab)

if __name__ == "__main__":
    prev_cpu, prev_ticks = read_cpu_times(), snapshot_ticks()
    with Live(refresh_per_second=4, screen=True) as live:
        while True:
            time.sleep(INTERVAL)
            cur_cpu, cur_ticks = read_cpu_times(), snapshot_ticks()
            live.update(build(prev_cpu, cur_cpu, prev_ticks, cur_ticks))
            prev_cpu, prev_ticks = cur_cpu, cur_ticks
