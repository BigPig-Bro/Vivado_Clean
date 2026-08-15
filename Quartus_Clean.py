import os
import sys
import shutil
import stat
import subprocess

print("BigPigBro Quartus_Clean v1.0.0\n")

# ===== 工作目录 =====
if getattr(sys, 'frozen', False):
    work_dir = os.path.dirname(sys.executable)
else:
    work_dir = os.path.dirname(os.path.abspath(__file__))

print(f"Work dir: {work_dir}")

# ===== Quartus工程判断 =====
def is_quartus_project(path):
    return any(f.lower().endswith(".qpf") for f in os.listdir(path))

if not is_quartus_project(work_dir):
    print("Error: Not a Quartus project folder (.qpf not found)")
    input("Press Enter to exit...")
    sys.exit(1)

print("\nStart cleaning...\n")

# ===== 通用：删除文件（先清除只读属性，避免 WinError 5）=====
def force_remove(path):
    try:
        os.chmod(path, stat.S_IWRITE)
    except:
        pass
    try:
        os.remove(path)
        return True
    except:
        return False

# ===== 通用：删除目录（先清除内部文件只读属性，避免 WinError 5）=====
def force_rmtree(path):
    for root, _, files in os.walk(path, topdown=False):
        for f in files:
            try:
                os.chmod(os.path.join(root, f), stat.S_IWRITE)
            except:
                pass
    shutil.rmtree(path, ignore_errors=True)

# ===== 1. 删除根目录独立文件（保留 .qpf / .qsf / .sof / .jic）=====
keep_exts = {".qpf", ".qsf", ".sof", ".jic"}

for f in os.listdir(work_dir):
    fp = os.path.join(work_dir, f)
    if not os.path.isfile(fp):
        continue
    if os.path.splitext(f)[1].lower() in keep_exts:
        continue
    if force_remove(fp):
        print(f"[FILE] Removing: {fp}")

# ===== 2. 删除 db / incremental_db / .qsys_edit =====
for d in ["db", "incremental_db", ".qsys_edit"]:
    p = os.path.join(work_dir, d)
    if os.path.exists(p):
        print(f"[DIR ] Removing: {p}")
        force_rmtree(p)

# ===== 3. output_files 保留 .sof / .jic =====
out_dir = os.path.join(work_dir, "output_files")
if os.path.isdir(out_dir):
    file_cnt = 0
    dir_cnt = 0

    for root, dirs, files in os.walk(out_dir, topdown=False):
        for f in files:
            if os.path.splitext(f)[1].lower() in [".sof", ".jic"]:
                continue
            fp = os.path.join(root, f)
            if force_remove(fp):
                file_cnt += 1

        for d in dirs:
            dp = os.path.join(root, d)
            try:
                if not os.listdir(dp):
                    os.rmdir(dp)
                    dir_cnt += 1
            except:
                pass

    print(f"[DIR ] Cleaned output_files (keep sof/jic): {out_dir} (files removed: {file_cnt}, dirs removed: {dir_cnt})")
else:
    print(f"[DIR ] Not found: {out_dir}")

print("\nCleanup done.")

input("\nPress Enter to exit and delete this tool...")

# ===== 自删除 =====
if getattr(sys, 'frozen', False):
    exe_path = sys.executable
    cmd = f'cmd /c ping 127.0.0.1 -n 2 >nul & del /f /q "{exe_path}"'
    subprocess.Popen(cmd, shell=True)

sys.exit(0)

# 编译命令
# py -m PyInstaller --onefile --icon=BigPig.ico --distpath . --workpath build_temp --specpath . --clean .\Quartus_Clean.py; Remove-Item build_temp -Recurse -Force -ErrorAction SilentlyContinue; Remove-Item Quartus_Clean.spec -Force -ErrorAction SilentlyContinue
