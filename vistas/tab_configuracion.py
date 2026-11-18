import socket
import tkinter as tk
from tkinter import messagebox, ttk

from persistencia.configuracion import cargar_configuracion, guardar_configuracion
from persistencia.repositorio import RepositorioJSON
from persistencia.repositorio_mysql import RepositorioMySQL


class TabConfiguracion(ttk.Frame):
    def __init__(self, parent, gestor_usuarios, gestor_tareas, al_cambiar_repositorio):
        super().__init__(parent)
        self.gestor_usuarios = gestor_usuarios
        self.gestor_tareas = gestor_tareas
        self.al_cambiar_repositorio = al_cambiar_repositorio

        self.config_actual = cargar_configuracion()
        self.var_modo = tk.StringVar(value=self.config_actual.get("modo", "MYSQL"))
        self.var_mostrar_pass = tk.BooleanVar(value=False)

        self._construir()
        self._cargar_valores()
        self._actualizar_estado_visual()

    def _obtener_ip_local(self):
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"

    def _construir(self):
        # Contenedor con scroll o centrado
        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        contenedor.columnconfigure(0, weight=1)

        # 1. SECCIÓN: MODO DE ALMACENAMIENTO
        frame_modo = ttk.LabelFrame(contenedor, text="Origen de Datos (Almacenamiento)", padding=14)
        frame_modo.pack(fill="x", pady=(0, 12))

        ttk.Radiobutton(
            frame_modo,
            text="Base de Datos MySQL (XAMPP / MariaDB)",
            variable=self.var_modo,
            value="MYSQL",
            command=self._al_cambiar_modo,
        ).pack(anchor="w", pady=4)

        ttk.Radiobutton(
            frame_modo,
            text="Archivos JSON locales (usuarios.json / tareas.json)",
            variable=self.var_modo,
            value="JSON",
            command=self._al_cambiar_modo,
        ).pack(anchor="w", pady=4)

        # 2. SECCIÓN: PARÁMETROS MYSQL
        self.frame_mysql = ttk.LabelFrame(contenedor, text="Parámetros de Conexión MySQL", padding=14)
        self.frame_mysql.pack(fill="x", pady=(0, 12))
        self.frame_mysql.columnconfigure(1, weight=1)
        self.frame_mysql.columnconfigure(3, weight=1)

        # Host y Puerto
        ttk.Label(self.frame_mysql, text="Servidor (Host):").grid(row=0, column=0, sticky="e", padx=(0, 8), pady=6)
        self.ent_host = ttk.Entry(self.frame_mysql)
        self.ent_host.grid(row=0, column=1, sticky="ew", pady=6)

        ttk.Label(self.frame_mysql, text="Puerto:").grid(row=0, column=2, sticky="e", padx=(16, 8), pady=6)
        self.ent_port = ttk.Entry(self.frame_mysql, width=10)
        self.ent_port.grid(row=0, column=3, sticky="w", pady=6)

        # Usuario y Contraseña
        ttk.Label(self.frame_mysql, text="Usuario:").grid(row=1, column=0, sticky="e", padx=(0, 8), pady=6)
        self.ent_user = ttk.Entry(self.frame_mysql)
        self.ent_user.grid(row=1, column=1, sticky="ew", pady=6)

        ttk.Label(self.frame_mysql, text="Contraseña:").grid(row=1, column=2, sticky="e", padx=(16, 8), pady=6)
        self.ent_pass = ttk.Entry(self.frame_mysql, show="*")
        self.ent_pass.grid(row=1, column=3, sticky="ew", pady=6)

        # Base de datos y Check ver contraseña
        ttk.Label(self.frame_mysql, text="Base de Datos:").grid(row=2, column=0, sticky="e", padx=(0, 8), pady=6)
        self.ent_db = ttk.Entry(self.frame_mysql)
        self.ent_db.grid(row=2, column=1, sticky="ew", pady=6)

        self.chk_pass = ttk.Checkbutton(
            self.frame_mysql,
            text="Mostrar contraseña",
            variable=self.var_mostrar_pass,
            command=self._toggle_password,
        )
        self.chk_pass.grid(row=2, column=3, sticky="w", padx=(0, 8), pady=6)

        # Información de autoconfiguración para XAMPP
        ip_detectada = self._obtener_ip_local()
        lbl_info = ttk.Label(
            self.frame_mysql,
            text=(
                f"ℹ️ Valores por defecto en XAMPP: Host='localhost', Puerto='3306', Usuario='root', sin contraseña.\n"
                f"IP detectada de este equipo: {ip_detectada} (o localhost: 127.0.0.1)"
            ),
            foreground="#555555",
            justify="left",
        )
        lbl_info.grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 0))

        # 3. SECCIÓN: ESTADO ACTUAL
        frame_estado = ttk.LabelFrame(contenedor, text="Estado del Almacenamiento", padding=14)
        frame_estado.pack(fill="x", pady=(0, 14))

        self.lbl_estado_icono = ttk.Label(frame_estado, text="●", font=("Segoe UI", 14), foreground="#28a745")
        self.lbl_estado_icono.pack(side="left", padx=(0, 8))

        self.lbl_estado_texto = ttk.Label(
            frame_estado,
            text="Conectando...",
            font=("Segoe UI", 10),
        )
        self.lbl_estado_texto.pack(side="left")

        # 4. BOTONES DE ACCIÓN
        frame_acciones = ttk.Frame(contenedor)
        frame_acciones.pack(fill="x", pady=6)

        self.btn_probar = ttk.Button(
            frame_acciones,
            text="🔌 Probar Conexión",
            command=self.probar_conexion,
        )
        self.btn_probar.pack(side="left", padx=(0, 10))

        self.btn_guardar = ttk.Button(
            frame_acciones,
            text="💾 Guardar Configuración",
            command=self.guardar_configuracion,
        )
        self.btn_guardar.pack(side="left", padx=10)

    def _toggle_password(self):
        if self.var_mostrar_pass.get():
            self.ent_pass.config(show="")
        else:
            self.ent_pass.config(show="*")

    def _cargar_valores(self):
        cfg_mysql = self.config_actual.get("mysql", {})
        self.ent_host.delete(0, "end")
        self.ent_host.insert(0, cfg_mysql.get("host", "localhost"))

        self.ent_port.delete(0, "end")
        self.ent_port.insert(0, str(cfg_mysql.get("port", 3306)))

        self.ent_user.delete(0, "end")
        self.ent_user.insert(0, cfg_mysql.get("user", "root"))

        self.ent_pass.delete(0, "end")
        self.ent_pass.insert(0, cfg_mysql.get("password", ""))

        self.ent_db.delete(0, "end")
        self.ent_db.insert(0, cfg_mysql.get("database", "taskmind_db"))

    def _al_cambiar_modo(self):
        modo = self.var_modo.get()
        estado = "normal" if modo == "MYSQL" else "disabled"
        for widget in (self.ent_host, self.ent_port, self.ent_user, self.ent_pass, self.ent_db, self.chk_pass):
            widget.config(state=estado)
        self._actualizar_estado_visual()

    def _construir_repo_mysql_desde_formulario(self):
        host = self.ent_host.get().strip() or "localhost"
        try:
            port = int(self.ent_port.get().strip() or 3306)
        except ValueError:
            raise ValueError("El puerto debe ser un número entero (ej. 3306).")
        user = self.ent_user.get().strip() or "root"
        password = self.ent_pass.get()
        database = self.ent_db.get().strip() or "taskmind_db"

        return RepositorioMySQL(host=host, port=port, user=user, password=password, database=database)

    def _actualizar_estado_visual(self):
        modo = self.config_actual.get("modo", "MYSQL")
        if modo == "MYSQL":
            repo = self._construir_repo_mysql_desde_formulario()
            ok, msg = repo.probar_conexion()
            if ok:
                self.lbl_estado_icono.config(foreground="#28a745")  # Verde
                self.lbl_estado_texto.config(
                    text=f"Modo MySQL ACTIVO — Conectado a '{repo.database}' en {repo.host}:{repo.port} (XAMPP)"
                )
            else:
                self.lbl_estado_icono.config(foreground="#dc3545")  # Rojo
                self.lbl_estado_texto.config(
                    text=f"Modo MySQL ACTIVO con errores — No se pudo conectar a {repo.host}:{repo.port}"
                )
        else:
            self.lbl_estado_icono.config(foreground="#007acc")  # Azul
            self.lbl_estado_texto.config(
                text="Modo JSON ACTIVO — Guardando en archivos locales (usuarios.json / tareas.json)"
            )

    def probar_conexion(self):
        try:
            repo = self._construir_repo_mysql_desde_formulario()
            ok, msg = repo.probar_conexion()
            if ok:
                self.lbl_estado_icono.config(foreground="#28a745")
                self.lbl_estado_texto.config(
                    text=f"Conexión exitosa a '{repo.database}' en {repo.host}:{repo.port}"
                )
                messagebox.showinfo(
                    "Conexión Exitosa",
                    f"¡Se estableció la conexión con MySQL exitosamente!\n\n"
                    f"• Host: {repo.host}\n"
                    f"• Puerto: {repo.port}\n"
                    f"• Base de datos: {repo.database}\n"
                    f"• Usuario: {repo.user}",
                    parent=self,
                )
            else:
                self.lbl_estado_icono.config(foreground="#dc3545")
                self.lbl_estado_texto.config(text="Fallo al conectar con MySQL.")
                messagebox.showerror(
                    "Error de Conexión",
                    f"No se pudo conectar al servidor MySQL de XAMPP.\n\n"
                    f"Detalle del error:\n{msg}\n\n"
                    "Verifica que en el panel de XAMPP el módulo MySQL esté en verde (Start).",
                    parent=self,
                )
        except Exception as error:
            messagebox.showerror("Error", str(error), parent=self)

    def guardar_configuracion(self):
        modo_elegido = self.var_modo.get()
        try:
            nuevo_repo_mysql = self._construir_repo_mysql_desde_formulario()
        except ValueError as error:
            messagebox.showerror("Dato inválido", str(error), parent=self)
            return

        nueva_config = {
            "modo": modo_elegido,
            "mysql": {
                "host": nuevo_repo_mysql.host,
                "port": nuevo_repo_mysql.port,
                "user": nuevo_repo_mysql.user,
                "password": nuevo_repo_mysql.password,
                "database": nuevo_repo_mysql.database,
            },
        }

        # Si eligió MySQL, verificamos que funcione antes de guardar
        if modo_elegido == "MYSQL":
            ok, msg = nuevo_repo_mysql.probar_conexion()
            if not ok:
                if not messagebox.askyesno(
                    "Advertencia de Conexión",
                    f"No se pudo conectar a MySQL:\n{msg}\n\n¿Deseas guardar la configuración de todas formas?",
                    parent=self,
                ):
                    return

        # Guardar archivo config.json
        guardar_configuracion(nueva_config)
        modo_anterior = self.config_actual.get("modo", "MYSQL")
        self.config_actual = nueva_config

        # Instanciar el nuevo repositorio activo
        if modo_elegido == "MYSQL":
            nuevo_repo = nuevo_repo_mysql
        else:
            nuevo_repo = RepositorioJSON()

        # Preguntar sincronización o recarga si cambió el modo
        if modo_anterior != modo_elegido:
            origen_nombre = "MySQL" if modo_elegido == "MYSQL" else "JSON"
            respuesta = messagebox.askyesno(
                "Cambio de Origen de Datos",
                f"Has cambiado a modo {origen_nombre}.\n\n"
                f"¿Deseas cargar los datos existentes en {origen_nombre}?\n"
                f"• 'Sí': Carga las tareas y usuarios guardados en {origen_nombre}.\n"
                f"• 'No': Mantiene los datos actuales de pantalla y los sincroniza en {origen_nombre}.",
                parent=self,
            )
            try:
                if respuesta:  # Cargar datos desde el nuevo origen
                    u, t = nuevo_repo.cargar_datos()
                    self.gestor_usuarios.cambiar_repositorio(nuevo_repo)
                    self.gestor_tareas.cambiar_repositorio(nuevo_repo)
                    self.gestor_usuarios.reemplazar_datos(u, t)
                else:  # Mantener actuales y guardarlos en el nuevo origen
                    self.gestor_usuarios.cambiar_repositorio(nuevo_repo)
                    self.gestor_tareas.cambiar_repositorio(nuevo_repo)
                    nuevo_repo.guardar_datos(self.gestor_usuarios.usuarios, self.gestor_tareas.tareas)
            except Exception as e:
                messagebox.showerror("Error al transferir datos", str(e), parent=self)
                return
        else:
            # Solo actualizar el repositorio en los controladores
            self.gestor_usuarios.cambiar_repositorio(nuevo_repo)
            self.gestor_tareas.cambiar_repositorio(nuevo_repo)

        self._actualizar_estado_visual()
        self.al_cambiar_repositorio()
        messagebox.showinfo("Configuración", "Configuración guardada y aplicada con éxito.", parent=self)
