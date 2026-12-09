def read_summary():
    with open("/proc/uptime") as f:
        uptime, idle = map(float, f.read().split()[:2])
    with open("/proc/loadavg") as f:
        parts = f.read().split()
    running, total = parts[3].split("/")
    return {
        "uptime": uptime,
        "idle": idle,
        "load": parts[:3],            # 1, 5, 15 minute averages
        "running": int(running),
        "total": int(total),
    }

def format_uptime(seconds):
    s = int(seconds)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return (f"{d}d " if d else "") + f"{h}h {m}m {s}s"

if __name__ == "__main__":
    s = read_summary()
    print("Uptime :", format_uptime(s["uptime"]))
    print("Load   :", " ".join(s["load"]))
    print("Threads:", s["running"], "runnable of", s["total"])
