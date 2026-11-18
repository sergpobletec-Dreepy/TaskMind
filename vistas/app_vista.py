import tkinter as tk
from tkinter import ttk

from vistas.tab_configuracion import TabConfiguracion
from vistas.tab_tareas import TabTareas
from vistas.tab_usuarios import TabUsuarios


class AppVista(tk.Tk): #hace que se construya la ventana principal de la aplicacion, con las pestanas de tareas, usuarios y configuracion
    def __init__(self, gestor_usuarios, gestor_tareas):
        super().__init__()
        self.gestor_usuarios = gestor_usuarios
        self.gestor_tareas = gestor_tareas
        self.title("TaskMind — Gestor de tareas")
        self.geometry("1100x720")
        self.minsize(960, 640)
        self._aplicar_estilo()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_tareas = TabTareas(self.notebook, gestor_tareas)
        self.tab_usuarios = TabUsuarios(self.notebook, gestor_usuarios, al_cambiar=self._al_cambiar_usuarios)
        self.tab_configuracion = TabConfiguracion(
            self.notebook,
            gestor_usuarios,
            gestor_tareas,
            al_cambiar_repositorio=self._al_cambiar_repositorio,
        )

        self.notebook.add(self.tab_tareas, text="Tareas")
        self.notebook.add(self.tab_usuarios, text="Usuarios")
        self.notebook.add(self.tab_configuracion, text="Configuración")

    def _al_cambiar_usuarios(self): #hace que al cambiar los datos de un usuario, se actualicen los datos de la tabla de usuarios 
        self.tab_tareas.refrescar_usuarios()
        self.tab_tareas.refrescar()

    def _al_cambiar_repositorio(self): #actualiza todas las pestanas si se cambia entre JSON y Base de Datos
        self.tab_usuarios.refrescar()
        self.tab_tareas.refrescar_usuarios()
        self.tab_tareas.refrescar()

    def _aplicar_estilo(self): #hace que se aplique un estilo a la ventana principal de la aplicacion
        estilo = ttk.Style(self)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("TNotebook.Tab", padding=(16, 8)) #tamano pestanas 
        estilo.configure("Treeview", rowheight=40, font=("Segoe UI", 10)) # tamano celdas tareas y usuarios 
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))# tamano y tipo letras titulos cuadros
        estilo.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))#tamano y tipo letras debajo del titutlo
        estilo.configure("TButton", padding=(10, 4))
