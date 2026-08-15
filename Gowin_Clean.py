import os
import sys
import shutil
import stat
import subprocess

print("BigPigBro Gowin_Clean v1.0.0\n")

# ===== 工作目录 =====
if getattr(sys, 'frozen', False):
    work_dir = os.path.dirname(sys.executable)
else:
    work_dir = os.path.dirname(os.path.abspath(__file__))

print(f"Work dir: {work_dir}")

# ===== Gowin工程判断 =====
def is_gowin_project(path):
    return any(f.endswith(".gprj") for f in os.listdir(path))

if not is_gowin_project(work_dir):
    print("Error: Not a Gowin project folder (.gprj not found)")
    input("Press Enter to exit...")
    sys.exit(1)

print("\nStart cleaning...\n")

# ===== 删除当前目录 *.gprj.user =====
for f in os.listdir(work_dir):
    if f.endswith(".gprj.user"):
        fp = os.path.join(work_dir, f)
        try:
            print(f"[FILE] Removing: {fp}")
            os.remove(fp)
        except:
            pass

# ===== 判断递归空目录 =====
def is_dir_really_empty(path):
    for _, _, files in os.walk(path):
        if files:
            return False
    return True

# ===== 删除文件（先清除只读属性，避免 WinError 5）=====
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

# ===== 清理 impl（仅保留 impl/pnr/ 下的 .fs）=====
def clean_impl(path):
    file_cnt = 0
    dir_cnt = 0
    pnr_dir = os.path.normpath(os.path.join(path, "pnr"))

    for root, dirs, files in os.walk(path, topdown=False):
        is_pnr = os.path.normpath(root) == pnr_dir

        for f in files:
            # 仅保留 impl/pnr/ 下的 .fs；pnr 中的 .bin / .binx 等同删
            if is_pnr and f.lower().endswith(".fs"):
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

    print(f"[DIR ] Cleaned impl (keep pnr/*.fs): {path} (files removed: {file_cnt}, dirs removed: {dir_cnt})")

impl_path = os.path.join(work_dir, "impl")
if os.path.isdir(impl_path):
    clean_impl(impl_path)
else:
    print(f"[DIR ] Not found: {impl_path}")

print("\nCleanup done.")

input("\nPress Enter to exit and delete this tool...")

# ===== 自删除 =====
if getattr(sys, 'frozen', False):
    exe_path = sys.executable
    cmd = f'cmd /c ping 127.0.0.1 -n 2 >nul & del /f /q "{exe_path}"'
    subprocess.Popen(cmd, shell=True)

sys.exit(0)

# 编译命令
# py -m PyInstaller --onefile --icon=BigPig.ico --distpath . --workpath build_temp --specpath . --clean .\Gowin_Clean.py; Remove-Item build_temp -Recurse -Force -ErrorAction SilentlyContinue; Remove-Item Gowin_Clean.spec -Force -ErrorAction SilentlyContinue
