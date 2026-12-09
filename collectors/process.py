import os
CLK_TCK = os.sysconf("SC_CLK_TCK")   # clock ticks per second, usually 100

def read_cpu_ticks(pid):
    with open(f"/proc/{pid}/stat") as f:
        data = f.read()
    end = data.rfind(")")                # process name sits inside (...) and may have spaces
    fields = data[end + 2:].split()
    return int(fields[11]) + int(fields[12])    # utime + stime

def snapshot_ticks():
    ticks = {}
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            try:
                ticks[entry] = read_cpu_ticks(entry)
            except (FileNotFoundError, ProcessLookupError):
                pass
    return ticks

def read_process(pid):
    info = {"pid": pid}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            if line.startswith("Name:"):
                info["name"] = line.split()[1]
            elif line.startswith("State:"):
                info["state"] = line.split()[1]
            elif line.startswith("VmRSS:"):
                info["rss_kb"] = int(line.split()[1])
            elif line.startswith("VmSize:"):
                info["vsz_kb"] = int(line.split()[1])
            elif line.startswith("Threads:"):
                info["threads"] = int(line.split()[1])
    return info

def list_processes():
    procs = []
    for entry in os.listdir("/proc"):
        if entry.isdigit():                     # folders named by number = PIDs
            try:
                procs.append(read_process(entry))
            except (FileNotFoundError, ProcessLookupError):
                pass                            # process ended while we were reading
    return procs

if __name__ == "__main__":
    import time
    prev = snapshot_ticks()
    time.sleep(1)
    cur = snapshot_ticks()
    procs = list_processes()
    for p in procs:
        pid = p["pid"]
        if pid in prev and pid in cur:
            p["cpu"] = 100 * (cur[pid] - prev[pid]) / CLK_TCK / 1.0
        else:
            p["cpu"] = 0.0
    procs.sort(key=lambda p: p["cpu"], reverse=True)
    print("%6s %-20s %5s %7s %10s" % ("PID", "NAME", "STATE", "CPU%", "RSS(MB)"))
    for p in procs[:15]:
        print("%6s %-20s %5s %7.1f %10.1f" % (
            p["pid"], p["name"], p["state"], p["cpu"], p.get("rss_kb", 0) / 1024))
