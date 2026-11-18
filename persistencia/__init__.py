from persistencia.configuracion import cargar_configuracion, guardar_configuracion
from persistencia.repositorio import RepositorioJSON
from persistencia.repositorio_mysql import RepositorioMySQL


def crear_repositorio(config=None):
    if config is None:
        config = cargar_configuracion()
    modo = config.get("modo", "MYSQL").upper()
    if modo == "MYSQL":
        cfg_mysql = config.get("mysql", {})
        return RepositorioMySQL(
            host=cfg_mysql.get("host", "localhost"),
            port=cfg_mysql.get("port", 3306),
            user=cfg_mysql.get("user", "root"),
            password=cfg_mysql.get("password", ""),
            database=cfg_mysql.get("database", "taskmind_db"),
        )
    return RepositorioJSON()


__all__ = [
    "RepositorioJSON",
    "RepositorioMySQL",
    "cargar_configuracion",
    "guardar_configuracion",
    "crear_repositorio",
]
