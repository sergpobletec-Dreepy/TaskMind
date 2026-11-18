from controladores.gestor_tareas import GestorTareasController
from controladores.gestor_usuarios import GestorUsuarios
from persistencia import RepositorioJSON, cargar_configuracion, crear_repositorio
from vistas.app_vista import AppVista


if __name__ == "__main__":
    config = cargar_configuracion()
    repositorio = crear_repositorio(config)
    
    try:
        usuarios, tareas = repositorio.cargar_datos()
    except Exception as error:
        print(f"[Aviso] No se pudo conectar al repositorio principal ({error}). Usando JSON de respaldo.")
        repositorio = RepositorioJSON()
        try:
            usuarios, tareas = repositorio.cargar_datos()
        except Exception as json_error:
            usuarios, tareas = [], []

    gestor_usuarios = GestorUsuarios(usuarios, tareas, repositorio)
    gestor_tareas = GestorTareasController(usuarios, tareas, repositorio)

    if not usuarios:
        carlos = gestor_usuarios.agregar_usuario("Carlos Gomez", "carlos@email.com")
        gestor_tareas.agregar_tarea(
            "Alta",
            "Proyecto de POO",
            "Entregar código",
            carlos.id,
            10,
            "2026-10-15",
        )

    app = AppVista(gestor_usuarios, gestor_tareas)
    app.mainloop()
