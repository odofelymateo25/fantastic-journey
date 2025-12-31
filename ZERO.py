import subprocess
import time
import os
import json
import threading
import zipfile

# Handle requests installation if missing
try:
    import requests
except ImportError:
    print("📦 Instalando 'requests' automáticamente...")
    subprocess.check_call(['pip', 'install', 'requests'])
    import requests

# ------------------------------------
#       CONFIGURACIÓN PRINCIPAL
# ------------------------------------
MINECRAFT_VERSION = "1.21.10"
SERVER_JAR = "paper.jar"
WORLD_FOLDER = "world"
BACKUP_FOLDER = "backups"
LOG_FILE = "server.log"
PROPERTIES_FILE = "server.properties"

# Opciones nuevas
AUTO_BACKUP = True
AUTO_UPDATE = True
AUTO_CREATE_PROPERTIES = True

JAVA_ARGS = [
    "-Xms2G", "-Xmx13G",
    "-XX:+UseG1GC",
    "-XX:+ParallelRefProcEnabled",
    "-XX:MaxGCPauseMillis=200",
    "-XX:+UnlockExperimentalVMOptions",
    "-XX:+DisableExplicitGC",
    "-XX:+AlwaysPreTouch",
    "-XX:G1NewSizePercent=30",
    "-XX:G1MaxNewSizePercent=40",
    "-XX:G1HeapRegionSize=16M",
    "-XX:G1ReservePercent=20",
    "-XX:G1HeapWastePercent=5",
    "-XX:G1MixedGCCountTarget=4",
    "-XX:InitiatingHeapOccupancyPercent=15",
    "-XX:SurvivorRatio=32",
    "-XX:+PerfDisableSharedMem",
    "-XX:MaxTenuringThreshold=1"
]

# ------------------------------------
#       FUNCIONES PRINCIPALES
# ------------------------------------

def check_java_installed():
    try:
        subprocess.run(['java', '-version'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        print("✔ Java detectado.")
        return True
    except:
        print("❌ Java no está instalado. Instala Java 21+.")
        return False


def create_default_properties():
    """Crea un server.properties básico si no existe."""
    default = """
motd=§aServidor Survival
gamemode=survival
difficulty=hard
max-players=20
pvp=true
view-distance=10
simulation-distance=10
online-mode=true
enable-command-block=false
"""
    with open(PROPERTIES_FILE, "w") as f:
        f.write(default.strip())
    print("✔ server.properties creado automáticamente.")


def check_files():
    if not os.path.exists("eula.txt"):
        with open("eula.txt", "w") as f:
            f.write("eula=true\n")
        print("✔ eula.txt creado.")

    if not os.path.exists(PROPERTIES_FILE):
        if AUTO_CREATE_PROPERTIES:
            create_default_properties()
        else:
            print("❌ Falta server.properties")
            return False

    return True


def backup_world():
    if not AUTO_BACKUP:
        print("⏭ Backup desactivado.")
        return

    if os.path.exists(WORLD_FOLDER):
        if not os.path.exists(BACKUP_FOLDER):
            os.makedirs(BACKUP_FOLDER)
        backup_name = f"{BACKUP_FOLDER}/backup_{time.strftime('%Y%m%d_%H%M%S')}.zip"

        print(f"🛡 Creando backup: {backup_name}")
        with zipfile.ZipFile(backup_name, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(WORLD_FOLDER):
                for file in files:
                    path = os.path.join(root, file)
                    arc = os.path.relpath(path, ".")
                    zipf.write(path, arc)
        print("✔ Backup completo\n")
    else:
        print("ℹ No hay mundo para hacer backup.")


def get_latest_build(version):
    """Obtiene el último build disponible de Paper."""
    url = f"https://api.papermc.io/v2/projects/paper/versions/{version}"

    try:
        data = requests.get(url).json()
        return data["builds"][-1]
    except:
        return None


def update_paper():
    if not AUTO_UPDATE:
        print("⏭ Auto-update desactivado.")
        return True

    print(f"🔍 Buscando build para Paper {MINECRAFT_VERSION}...")
    build = get_latest_build(MINECRAFT_VERSION)

    if build is None:
        print("⚠ No se pudo obtener build. Continuando con la versión actual…")
        return False

    print(f"📥 Build encontrado: {build}")
    download_url = f"https://api.papermc.io/v2/projects/paper/versions/{MINECRAFT_VERSION}/builds/{build}/downloads/paper-{MINECRAFT_VERSION}-{build}.jar"

    try:
        data = requests.get(download_url)
        data.raise_for_status()

        with open(SERVER_JAR, "wb") as f:
            f.write(data.content)

        print("✔ Paper actualizado.")
        return True

    except Exception as e:
        print(f"❌ Error al actualizar: {e}")
        return False


def run_server():
    print("🎮 Iniciando servidor...")
    process = subprocess.Popen(
        ["java"] + JAVA_ARGS + ["-jar", SERVER_JAR, "nogui"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    def log_output():
        for line in process.stdout:
            print(line.strip())
            with open(LOG_FILE, "a") as log:
                log.write(line)

    threading.Thread(target=log_output, daemon=True).start()

    while True:
        cmd = input("")
        if cmd.lower() in ("stop", "exit"):
            process.stdin.write("stop\n")
            process.stdin.flush()
            break
        process.stdin.write(cmd + "\n")
        process.stdin.flush()


# ------------------------------------
#       MENÚ PRINCIPAL
# ------------------------------------

def menu():
    global MINECRAFT_VERSION, AUTO_BACKUP, AUTO_UPDATE

    print("\n==============================")
    print("     ZERO.py Paper Manager")
    print("==============================")
    print("1) Cambiar versión de Paper")
    print("2) Activar/desactivar backups")
    print("3) Activar/desactivar auto-update")
    print("4) Iniciar servidor")
    print("5) Salir")

    op = input("👉 Opción: ")

    if op == "1":
        MINECRAFT_VERSION = input("Nueva versión (ej. 1.21.10): ")
        print("✔ Versión cambiada.\n")

    elif op == "2":
        AUTO_BACKUP = not AUTO_BACKUP
        print("✔ Backup:", "Activado" if AUTO_BACKUP else "Desactivado")

    elif op == "3":
        AUTO_UPDATE = not AUTO_UPDATE
        print("✔ Auto-update:", "Activado" if AUTO_UPDATE else "Desactivado")

    elif op == "4":
        if check_java_installed() and check_files():
            backup_world()
            update_paper()
            run_server()

    elif op == "5":
        exit()

    else:
        print("❌ Opción inválida.")

    menu()


menu()