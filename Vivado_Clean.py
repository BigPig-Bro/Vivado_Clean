import os
import sys
import shutil
import subprocess

print("BigPigBro Vivado_Clean v1.0.0\n")

# ===== 工作目录 =====
if getattr(sys, 'frozen', False):
    work_dir = os.path.dirname(sys.executable)
else:
    work_dir = os.path.dirname(os.path.abspath(__file__))

print(f"Work dir: {work_dir}")

# ===== Vivado工程判断 =====
def is_vivado_project(path):
    return any(f.endswith(".xpr") for f in os.listdir(path))

if not is_vivado_project(work_dir):
    print("Error: Not a Vivado project folder (.xpr not found)")
    input("Press Enter to exit...")
    sys.exit(1)

print("\nStart cleaning...\n")

# ===== 删除 .Xil / ip_patch =====
for d in [".Xil", "ip_patch"]:
    p = os.path.join(work_dir, d)
    if os.path.exists(p):
        print(f"[DIR ] Removing: {p}")
        shutil.rmtree(p, ignore_errors=True)

# ===== 判断递归空目录 =====
def is_dir_really_empty(path):
    for _, _, files in os.walk(path):
        if files:
            return False
    return True

# ===== 清理 runs（保留 bit / ltx）=====
def clean_runs_dir(path):
    file_cnt = 0
    dir_cnt = 0

    for root, dirs, files in os.walk(path, topdown=False):

        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in [".bit", ".ltx"]:
                fp = os.path.join(root, f)
                try:
                    os.remove(fp)
                    file_cnt += 1
                except:
                    pass

        for d in dirs:
            dp = os.path.join(root, d)
            try:
                if not os.listdir(dp):
                    os.rmdir(dp)
                    dir_cnt += 1
            except:
                pass

    print(f"[DIR ] Cleaned runs: {path} (files removed: {file_cnt}, dirs removed: {dir_cnt})")

# ===== 删除 runs / cache 等 =====
dir_suffix_to_remove = [
    ".cache",
    ".hw",
    ".ip_user_files",
    ".sim"
]

for item in os.listdir(work_dir):
    full_path = os.path.join(work_dir, item)

    if os.path.isdir(full_path):

        if item.endswith(".runs"):
            print(f"[DIR ] Cleaning runs (keep bit/ltx): {full_path}")
            clean_runs_dir(full_path)
            continue

        for suffix in dir_suffix_to_remove:
            if item.endswith(suffix):
                print(f"[DIR ] Removing: {full_path}")
                shutil.rmtree(full_path, ignore_errors=True)
                break

# ===== 判断 srcs 是否应删除 =====
def should_remove_srcs(path):
    has_sources_or_constrs = False
    has_nonempty_utils = False

    for item in os.listdir(path):
        sub_path = os.path.join(path, item)

        if not os.path.isdir(sub_path):
            continue

        if item.startswith("sources") or item.startswith("constrs"):
            has_sources_or_constrs = True

        if item.startswith("utils"):
            for _, _, files in os.walk(sub_path):
                if files:
                    has_nonempty_utils = True
                    break

    # 情况2：sources/constrs不存在 且 utils空 → 删除
    if not has_sources_or_constrs and not has_nonempty_utils:
        return True

    # 情况3：只有 utils 且非空 → 不删
    if not has_sources_or_constrs and has_nonempty_utils:
        return False

    # 情况1：sources/constrs存在（但可能已被删空）→ 不删
    return False

# ===== 清理 *.srcs =====
for item in os.listdir(work_dir):
    full_path = os.path.join(work_dir, item)

    if os.path.isdir(full_path) and item.endswith(".srcs"):

        print(f"[DIR ] Checking srcs: {full_path}")

        # 1️⃣ 删除空的 sources / constrs
        for sub in os.listdir(full_path):
            sub_path = os.path.join(full_path, sub)

            if not os.path.isdir(sub_path):
                continue

            if sub.startswith("sources") or sub.startswith("constrs"):
                if is_dir_really_empty(sub_path):
                    print(f"[DIR ] Removing empty: {sub_path}")
                    shutil.rmtree(sub_path, ignore_errors=True)

        # 2️⃣ 判断是否删除整个 srcs
        try:
            if should_remove_srcs(full_path):
                print(f"[DIR ] Removing srcs: {full_path}")
                shutil.rmtree(full_path, ignore_errors=True)
        except:
            pass

# ===== 删除日志文件 =====
exts_to_remove = [
    ".log", ".jou", ".str", ".debug",
    ".wdb", ".wcfg"
]

for root, _, files in os.walk(work_dir):
    for f in files:
        ext = os.path.splitext(f)[1]
        if ext in exts_to_remove:
            fp = os.path.join(root, f)
            try:
                print(f"[FILE] Removing: {fp}")
                os.remove(fp)
            except:
                pass

print("\nCleanup done.")

input("\nPress Enter to exit and delete this tool...")

# ===== 自删除 =====
if getattr(sys, 'frozen', False):
    exe_path = sys.executable
    cmd = f'cmd /c ping 127.0.0.1 -n 2 >nul & del /f /q "{exe_path}"'
    subprocess.Popen(cmd, shell=True)

sys.exit(0)

# 编译命令
# py -m PyInstaller --onefile --distpath . --workpath build_temp --specpath . --clean .\Vivado_Clean.py; Remove-Item build_temp -Recurse -Force -ErrorAction SilentlyContinue; Remove-Item Vivado_Clean.spec -Force -ErrorAction SilentlyContinue