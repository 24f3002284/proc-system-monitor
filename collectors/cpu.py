import time

def read_cpu_times():
    cores = {}
    with open("/proc/stat") as f:
        for line in f:
            if line.startswith("cpu"):
                parts = line.split()
                cores[parts[0]] = list(map(int, parts[1:9]))
    return cores

def cpu_usage(prev, cur):
    total = sum(cur) - sum(prev)
    idle = (cur[3] + cur[4]) - (prev[3] + prev[4])
    return 100 * (1 - idle / total) if total else 0.0

if __name__ == "__main__":
    prev = read_cpu_times()
    while True:
        time.sleep(1)
        cur = read_cpu_times()
        print("overall: %5.1f%%" % cpu_usage(prev["cpu"], cur["cpu"]))
        prev = cur
