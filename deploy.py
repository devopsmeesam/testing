import subprocess, shutil, os, sys, zipfile, glob
from datetime import datetime

# ---- TEST PATHS (asli server par inhein badal dein) ----
# ---- TEST PATHS ----
REPO_DIR   = r"D:\Test\testing"                # GitHub clone
BUILD_DIR  = os.path.join(REPO_DIR, "build")   # npm run build ka output
LIVE_DIR   = r"D:\Test\live"                   # main folder (pm2 yahan se serve karega)
BACKUP_DIR = r"D:\Test\backups"
PM2_NAME   = "frontend"
LOG_FILE   = r"D:\Test\deploy.log"
KEEP_BACKUPS = 5

def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, shell=True)
    if r.returncode != 0:
        raise RuntimeError(f"'{cmd}' failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout.strip()

def make_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = os.path.join(BACKUP_DIR, f"build_{datetime.now():%Y%m%d_%H%M%S}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(LIVE_DIR):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, LIVE_DIR))
    log(f"Backup bana: {path}")
    # purane backups saaf karo
    zips = sorted(glob.glob(os.path.join(BACKUP_DIR, "build_*.zip")))
    for old in zips[:-KEEP_BACKUPS]:
        os.remove(old)
    return path

def clear_live():
    for item in os.listdir(LIVE_DIR):
        p = os.path.join(LIVE_DIR, item)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

def pm2_start():
    # pehli dafa process pm2 mein nahi hota, is liye restart/start dono handle
    try:
        run(f"pm2 start {PM2_NAME}")
    except RuntimeError:
        run(f'pm2 start "{os.path.join(os.path.dirname(os.path.abspath(__file__)), "serve.js")}" --name {PM2_NAME} -- "{LIVE_DIR}" 3000')

def pm2_stop():
    try:
        run(f"pm2 stop {PM2_NAME}")
    except RuntimeError:
        log("pm2 process pehle se mojood nahi (pehli deploy?), skip stop")

def deploy():
    log("=== Deploy shuru ===")
    os.makedirs(LIVE_DIR, exist_ok=True)
    run("git pull", REPO_DIR)
    commit = run("git rev-parse --short HEAD", REPO_DIR)
    log(f"Commit: {commit}")

    run("npm install", REPO_DIR)
    run("npm run build", REPO_DIR)
    if not os.path.isdir(BUILD_DIR) or not os.listdir(BUILD_DIR):
        raise RuntimeError("Build folder khali hai, deploy cancel")

    backup = make_backup()
    pm2_stop()
    try:
        clear_live()
        shutil.copytree(BUILD_DIR, LIVE_DIR, dirs_exist_ok=True)
    except Exception as e:
        log(f"Copy fail: {e}. Rollback kar raha hun")
        clear_live()
        with zipfile.ZipFile(backup) as z:
            z.extractall(LIVE_DIR)
        raise
    finally:
        pm2_start()
    log("=== Deploy complete ===")

def restore():
    zips = sorted(glob.glob(os.path.join(BACKUP_DIR, "build_*.zip")))
    if not zips:
        raise RuntimeError("Koi backup nahi mila")
    zip_path = zips[-1]
    log(f"Restore: {zip_path}")
    pm2_stop()
    try:
        clear_live()
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(LIVE_DIR)
    finally:
        pm2_start()
    os.remove(zip_path)   # use kiya hua backup hata do taake dobara rollback pichli build par jaye
    log("Rollback complete")

if __name__ == "__main__":
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "--rollback":
            restore()
        else:
            if input("Deploy karna hai? (y/n): ").lower() != "y":
                sys.exit()
            deploy()
    except Exception as e:
        log(f"ERROR: {e}")
        input("Enter dabayein...")
        sys.exit(1)
