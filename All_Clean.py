import os
import sys
import shutil
import stat
import subprocess

print("BigPigBro All_Clean v1.0.0\n")

# ===== 工作目录 =====
if getattr(sys, 'frozen', False):
    work_dir = os.path.dirname(sys.executable)
else:
    work_dir = os.path.dirname(os.path.abspath(__file__))

print(f"Work dir: {work_dir}")

# ===== 工程类型判断（.gprj.user 不会误判为 .gprj）=====
def detect_project(path):
    has_xpr = any(f.endswith(".xpr") for f in os.listdir(path))
    has_gprj = any(f.endswith(".gprj") for f in os.listdir(path))
    has_qpf = any(f.lower().endswith(".qpf") for f in os.listdir(path))
    return has_xpr, has_gprj, has_qpf

has_xpr, has_gprj, has_qpf = detect_project(work_dir)
proj_count = sum([has_xpr, has_gprj, has_qpf])

# 仅识别到一种工程文件才工作；都没有 / 多个（.xpr / .gprj / .qpf 混用）均不工作
if proj_count > 1:
    print("Error: Multiple project files detected (.xpr / .gprj / .qpf). Aborting.")
    input("Press Enter to exit...")
    sys.exit(1)

if proj_count == 0:
    print("Error: No project file detected (.xpr / .gprj / .qpf not found). Aborting.")
    input("Press Enter to exit...")
    sys.exit(1)

if has_xpr:
    print("Detected: Vivado project (.xpr)\n")
    proj_type = "vivado"
elif has_gprj:
    print("Detected: Gowin project (.gprj)\n")
    proj_type = "gowin"
else:
    print("Detected: Quartus project (.qpf)\n")
    proj_type = "quartus"

print("Start cleaning...\n")

# ===== 通用：判断递归空目录 =====
def is_dir_really_empty(path):
    for _, _, files in os.walk(path):
        if files:
            return False
    return True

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

# ===== Vivado 清理 =====
def clean_vivado():
    # 删除 .Xil / ip_patch
    for d in [".Xil", "ip_patch"]:
        p = os.path.join(work_dir, d)
        if os.path.exists(p):
            print(f"[DIR ] Removing: {p}")
            shutil.rmtree(p, ignore_errors=True)

    # 清理 runs（保留 bit / ltx）
    def clean_runs_dir(path):
        file_cnt = 0
        dir_cnt = 0

        for root, dirs, files in os.walk(path, topdown=False):
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext not in [".bit", ".ltx"]:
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

        print(f"[DIR ] Cleaned runs: {path} (files removed: {file_cnt}, dirs removed: {dir_cnt})")

    # 删除 runs / cache 等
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

    # 判断 srcs 是否应删除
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

    # 清理 *.srcs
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

    # 删除日志文件
    exts_to_remove = [
        ".log", ".jou", ".str", ".debug",
        ".wdb", ".wcfg"
    ]

    for root, _, files in os.walk(work_dir):
        for f in files:
            ext = os.path.splitext(f)[1]
            if ext in exts_to_remove:
                fp = os.path.join(root, f)
                if force_remove(fp):
                    print(f"[FILE] Removing: {fp}")

# ===== Gowin 清理 =====
def clean_gowin():
    # 删除当前目录 *.gprj.user
    for f in os.listdir(work_dir):
        if f.endswith(".gprj.user"):
            fp = os.path.join(work_dir, f)
            if force_remove(fp):
                print(f"[FILE] Removing: {fp}")

    # 清理 impl（仅保留 impl/pnr/ 下的 .fs）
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

# ===== Quartus 清理 =====
def clean_quartus():
    # 1. 删除根目录独立文件（保留 .qpf / .qsf / .sof / .jic）
    keep_exts = {".qpf", ".qsf", ".sof", ".jic"}

    for f in os.listdir(work_dir):
        fp = os.path.join(work_dir, f)
        if not os.path.isfile(fp):
            continue
        if os.path.splitext(f)[1].lower() in keep_exts:
            continue
        if force_remove(fp):
            print(f"[FILE] Removing: {fp}")

    # 2. 删除 db / incremental_db / .qsys_edit
    for d in ["db", "incremental_db", ".qsys_edit"]:
        p = os.path.join(work_dir, d)
        if os.path.exists(p):
            print(f"[DIR ] Removing: {p}")
            force_rmtree(p)

    # 3. output_files 保留 .sof / .jic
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

# ===== 执行 =====
if proj_type == "vivado":
    clean_vivado()
elif proj_type == "gowin":
    clean_gowin()
else:
    clean_quartus()

print("\nCleanup done.")

input("\nPress Enter to exit and delete this tool...")

# ===== 自删除 =====
if getattr(sys, 'frozen', False):
    exe_path = sys.executable
    cmd = f'cmd /c ping 127.0.0.1 -n 2 >nul & del /f /q "{exe_path}"'
    subprocess.Popen(cmd, shell=True)

sys.exit(0)

# 编译命令
# py -m PyInstaller --onefile --icon=BigPig.ico --distpath . --workpath build_temp --specpath . --clean .\All_Clean.py; Remove-Item build_temp -Recurse -Force -ErrorAction SilentlyContinue; Remove-Item All_Clean.spec -Force -ErrorAction SilentlyContinue
