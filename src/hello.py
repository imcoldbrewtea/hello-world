#!/usr/bin/env python3
"""Hello, world -- from a 4-vCPU ARM box on Oracle Cloud Always Free."""
import os, shutil, subprocess


def host_facts() -> dict:
    cpu = len(os.sched_getaffinity(0))
    with open("/proc/meminfo") as fh:
        mem = next(l for l in fh if l.startswith("MemTotal"))
    total_kib = int(mem.split()[1])  # MemTotal is in kB
    total = total_kib // 1024 // 1024
    disk = shutil.disk_usage("/")
    return {
        "cpu_cores": cpu,
        "ram_gib": total,
        "disk_free_gib": disk.free // 1024**3,
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "tesseract": shutil.which("tesseract") is not None,
    }


if __name__ == "__main__":
    f = host_facts()
    print("Hello, world!")
    print(f"  running on {f['cpu_cores']} vCPU ARM / {f['ram_gib']} GiB RAM")
    print(f"  {f['disk_free_gib']} GiB free disk")
    print(f"  ffmpeg={f['ffmpeg']} tesseract={f['tesseract']}")
