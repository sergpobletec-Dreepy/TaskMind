import json
from pathlib import Path

RUTA_CONFIG = Path(__file__).resolve().parent.parent / "config.json"

CONFIG_POR_DEFECTO = {
    "modo": "MYSQL",  # "MYSQL" o "JSON"
    "mysql": {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "",
        "database": "taskmind_db",
    },
}


def cargar_configuracion():
    """Carga la configuración desde config.json o crea una por defecto si no existe."""
    if not RUTA_CONFIG.exists():
        guardar_configuracion(CONFIG_POR_DEFECTO)
        return dict(CONFIG_POR_DEFECTO)
    try:
        with open(RUTA_CONFIG, "r", encoding="utf-8") as f:
            datos = json.load(f)
            config = dict(CONFIG_POR_DEFECTO)
            config.update(datos)
            if "mysql" in datos:
                config["mysql"] = dict(CONFIG_POR_DEFECTO["mysql"])
                config["mysql"].update(datos["mysql"])
            return config
    except Exception:
        return dict(CONFIG_POR_DEFECTO)


def guardar_configuracion(config):
    """Guarda la configuración en config.json."""
    temporal = RUTA_CONFIG.with_suffix(".tmp")
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    temporal.replace(RUTA_CONFIG)
