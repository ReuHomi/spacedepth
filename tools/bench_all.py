#!/usr/bin/env python3
"""Time depthmapX VGA and spacedepth bench on oracle plans, and check that they agree.

Usage: bench_all.py DEPTHMAPXCLI WORKDIR PLAN_DIR...

Each PLAN_DIR is an output folder of tools/make_oracle.sh (prep.graph, data.csv, edges.txt).
It prints one Markdown table row for each plan.
"""
import os
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, out=os.devnull):
    """Wall time and peak RSS (MiB) of one child process."""
    pid_before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    start = time.perf_counter()
    with open(out, "w") as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.DEVNULL, check=True)
    wall = time.perf_counter() - start
    # ru_maxrss of children is the max over all children so far: run the larger tool last per plan.
    return wall, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, pid_before


def peak(cmd):
    code = ("import resource,subprocess,sys;subprocess.run(sys.argv[1:],stdout=subprocess.DEVNULL,"
            "stderr=subprocess.DEVNULL,check=True);print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024)")
    return float(subprocess.run([sys.executable, "-c", code] + cmd, capture_output=True, text=True, check=True).stdout)


def main(cli, work, *plans):
    bench = os.path.join(HERE, "..", "bazel-bin", "bench", "bench")
    print("| Plan | Cells | Directed edges | depthmapX VGA (s) | spacedepth bench (s) | depthmapX peak (MiB) | bench peak (MiB) | Agreement |")
    print("|---|---|---|---|---|---|---|---|")
    for plan in plans:
        name = os.path.basename(os.path.normpath(plan))
        csr = os.path.join(work, name + ".csr")
        subprocess.run([sys.executable, os.path.join(HERE, "to_csr.py"), os.path.join(plan, "edges.txt"), csr], check=True)
        with open(csr) as f:
            n, m = f.readline().split()
        ours = os.path.join(work, name + ".bench")
        b = [run([bench, csr], ours)[0] for _ in range(3)]
        d = [run([cli, "-f", os.path.join(plan, "prep.graph"), "-o", os.path.join(work, name + ".vga.graph"),
                  "-m", "VGA", "-vm", "visibility", "-vg", "-vr", "n"])[0] for _ in range(3)]
        out = os.path.join(work, name + ".csv")
        subprocess.run([sys.executable, os.path.join(HERE, "finish.py"), ours, out], check=True)
        ok = subprocess.run([sys.executable, os.path.join(HERE, "compare.py"), out, os.path.join(plan, "data.csv")],
                            capture_output=True, text=True)
        worst = max(float(line.split("max rel err")[1].split()[0]) for line in ok.stdout.splitlines() if "max rel err" in line)
        agree = ("all cells, max rel err %.1e" % worst) if ok.returncode == 0 else "FAILED"
        dp = peak([cli, "-f", os.path.join(plan, "prep.graph"), "-o", os.path.join(work, name + ".vga.graph"),
                   "-m", "VGA", "-vm", "visibility", "-vg", "-vr", "n"])
        bp = peak([bench, csr])
        fmt = lambda xs: " / ".join("%.2f" % x for x in xs)
        print(f"| {name} | {n} | {m} | {fmt(d)} | {fmt(b)} | {dp:.1f} | {bp:.1f} | {agree} |")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
