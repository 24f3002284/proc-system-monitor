def read_meminfo():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, value = line.split(":")
            info[key] = int(value.split()[0])   # values are in kB
    return info

if __name__ == "__main__":
    m = read_meminfo()
    total = m["MemTotal"]
    used = total - m["MemAvailable"]
    swap_used = m["SwapTotal"] - m["SwapFree"]
    print("Total : %7.0f MB" % (total / 1024))
    print("Used  : %7.0f MB (%.1f%%)" % (used / 1024, 100 * used / total))
    print("Cache : %7.0f MB" % (m["Cached"] / 1024))
    print("Swap  : %7.0f MB used" % (swap_used / 1024))
