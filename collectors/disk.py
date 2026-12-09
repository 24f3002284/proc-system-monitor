import os, re, time

SECTOR = 512                      # bytes per sector in /proc/diskstats
MB = 1024 * 1024
DISK_RE = re.compile(r"^(sd[a-z]+|vd[a-z]+|xvd[a-z]+|nvme\d+n\d+|mmcblk\d+)$")   # whole disks only

def read_diskstats():
    stats = {}
    with open("/proc/diskstats") as f:
        for line in f:
            p = line.split()
            if DISK_RE.match(p[2]):
                # reads done, sectors read, writes done, sectors written
                stats[p[2]] = (int(p[3]), int(p[5]), int(p[7]), int(p[9]))
    return stats

def read_proc_io():
    result = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            rb = wb = 0
            with open(f"/proc/{pid}/io") as f:
                for line in f:
                    if line.startswith("read_bytes:"):
                        rb = int(line.split()[1])
                    elif line.startswith("write_bytes:"):
                        wb = int(line.split()[1])
            with open(f"/proc/{pid}/comm") as f:
                name = f.read().strip()
            result[pid] = (name, rb, wb)
        except OSError:               # no permission, or the process ended
            continue
    return result

class DiskSampler:
    """Each call to sample() compares with the previous call and returns rates."""
    def __init__(self):
        self.t = time.time()
        self.disk = read_diskstats()
        self.io = read_proc_io()

    def sample(self):
        now = time.time()
        dt = max(now - self.t, 0.001)
        disk, io = read_diskstats(), read_proc_io()

        devices = {}
        for name, cur in disk.items():
            prev = self.disk.get(name)
            if prev:
                devices[name] = {
                    "read_mb_s": (cur[1] - prev[1]) * SECTOR / MB / dt,
                    "write_mb_s": (cur[3] - prev[3]) * SECTOR / MB / dt,
                    "ops": (cur[0] - prev[0]) + (cur[2] - prev[2]),
                }

        procs = []
        for pid, (name, rb, wb) in io.items():
            prev = self.io.get(pid)
            if prev and prev[0] == name:
                procs.append({
                    "pid": pid, "name": name,
                    "read_kb_s": (rb - prev[1]) / 1024 / dt,
                    "write_kb_s": (wb - prev[2]) / 1024 / dt,
                })
        procs.sort(key=lambda p: p["read_kb_s"] + p["write_kb_s"], reverse=True)

        self.t, self.disk, self.io = now, disk, io
        return devices, procs

if __name__ == "__main__":
    s = DiskSampler()
    while True:
        time.sleep(1)
        devices, procs = s.sample()
        print("-" * 50)
        for name, d in devices.items():
            print(f"{name:8} read {d['read_mb_s']:7.2f} MB/s   write {d['write_mb_s']:7.2f} MB/s   ops {d['ops']}")
        for p in procs[:3]:
            print(f"   pid {p['pid']:>6} {p['name']:16} read {p['read_kb_s']:8.1f} KB/s  write {p['write_kb_s']:8.1f} KB/s")
