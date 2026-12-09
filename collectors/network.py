import os, socket, struct

STATES = {"01": "ESTABLISHED", "02": "SYN_SENT", "03": "SYN_RECV", "04": "FIN_WAIT1",
          "05": "FIN_WAIT2", "06": "TIME_WAIT", "07": "CLOSE", "08": "CLOSE_WAIT",
          "09": "LAST_ACK", "0A": "LISTEN", "0B": "CLOSING"}

def decode_addr(hexaddr):
    ip, port = hexaddr.split(":")
    ip = socket.inet_ntoa(struct.pack("<I", int(ip, 16)))   # little-endian hex -> dotted IP
    return f"{ip}:{int(port, 16)}"

def inode_to_pid():
    """Every open socket is a symlink like 'socket:[12345]' in /proc/<pid>/fd/."""
    mapping = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        fd_dir = f"/proc/{pid}/fd"
        try:
            for fd in os.listdir(fd_dir):
                try:
                    link = os.readlink(f"{fd_dir}/{fd}")
                except OSError:
                    continue
                if link.startswith("socket:["):
                    mapping[link[8:-1]] = pid
        except (PermissionError, FileNotFoundError):
            continue                      # not our process, or it just ended
    return mapping

def process_name(pid):
    try:
        with open(f"/proc/{pid}/comm") as f:
            return f.read().strip()
    except OSError:
        return "?"

def read_tcp():
    owners = inode_to_pid()
    conns = []
    with open("/proc/net/tcp") as f:
        next(f)                           # skip the header line
        for line in f:
            p = line.split()
            pid = owners.get(p[9])        # field 9 is the inode
            conns.append({
                "local": decode_addr(p[1]),
                "remote": decode_addr(p[2]),
                "state": STATES.get(p[3], p[3]),
                "pid": pid or "-",
                "name": process_name(pid) if pid else "-",
            })
    return conns

if __name__ == "__main__":
    print("%-22s %-22s %-12s %6s %s" % ("LOCAL", "REMOTE", "STATE", "PID", "PROCESS"))
    for c in read_tcp():
        print("%-22s %-22s %-12s %6s %s" % (c["local"], c["remote"], c["state"], c["pid"], c["name"]))
