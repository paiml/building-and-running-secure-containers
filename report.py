"""Prints what a container's main process is allowed to do, as the kernel reports it.

Run it inside a container (it reads process 1, the container's main program):
    docker run --rm notes-service report.py
    docker exec notes python3 report.py
"""
import os
import textwrap

# Capability numbers and names, from the Linux capabilities(7) manual page.
CAPABILITIES = (
    "chown dac_override dac_read_search fowner fsetid kill setgid setuid setpcap "
    "linux_immutable net_bind_service net_broadcast net_admin net_raw ipc_lock ipc_owner "
    "sys_module sys_rawio sys_chroot sys_ptrace sys_pacct sys_admin sys_boot sys_nice "
    "sys_resource sys_time sys_tty_config mknod lease audit_write audit_control setfcap "
    "mac_override mac_admin syslog wake_alarm block_suspend audit_read perfmon bpf "
    "checkpoint_restore"
).split()


def status(pid=1):
    """The fields of /proc/<pid>/status, as a dictionary."""
    fields = {}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            key, _, value = line.partition(":")
            fields[key] = value.strip()
    return fields


def capability_names(mask):
    bits = int(mask, 16)
    return [name for number, name in enumerate(CAPABILITIES) if bits & (1 << number)]


def cgroup_limit(name):
    """A limit from the container's control group: None when there is no limit."""
    try:
        with open(f"/sys/fs/cgroup/{name}") as f:
            value = f.read().strip()
    except OSError:
        return None
    return None if value == "max" else int(value)


def report(fields, read_only, memory, pids):
    allowed = capability_names(fields["CapBnd"])
    in_use = capability_names(fields["CapEff"])
    lines = [f"user id:            {fields['Uid'].split()[0]}"]
    lines.append(f"capabilities used:  {len(in_use)}" + (f" ({' '.join(in_use)})" if in_use else ""))
    lines.append(f"capabilities kept:  {len(allowed)}")
    if allowed:
        lines += textwrap.wrap(" ".join(allowed), 76, initial_indent=" " * 20, subsequent_indent=" " * 20)
    lines.append(f"no new privileges:  {'yes' if fields.get('NoNewPrivs') == '1' else 'no'}")
    lines.append(f"seccomp filter:     {'on' if fields.get('Seccomp') == '2' else 'off'}")
    lines.append(f"root file system:   {'read-only' if read_only else 'writable'}")
    lines.append(f"memory limit:       {f'{memory // 2**20} MiB' if memory else 'none'}")
    lines.append(f"process limit:      {pids if pids else 'none'}")
    return "\n".join(lines)


if __name__ == "__main__":
    read_only = bool(os.statvfs("/").f_flag & os.ST_RDONLY)
    print(report(status(), read_only, cgroup_limit("memory.max"), cgroup_limit("pids.max")))
