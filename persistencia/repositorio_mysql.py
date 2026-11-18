import mysql.connector
from modelos import TareaFactory, Usuario


class RepositorioMySQL:
    def __init__(self, host="localhost", port=3306, user="root", password="", database="taskmind_db"):
        self.host = host
        self.port = int(port)
        self.user = user
        self.password = password
        self.database = database

    def conectar(self):
        """Crea y retorna una nueva conexión a la base de datos MySQL."""
        return mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="utf8mb4",
        )

    def probar_conexion(self):
        """Prueba la conexión a MySQL y devuelve (éxito: bool, mensaje: str)."""
        try:
            conn = self.conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT 1;")
            cursor.fetchone()
            cursor.close()
            conn.close()
            return True, f"Conexión exitosa a MySQL ({self.database} en {self.host}:{self.port})."
        except Exception as error:
            return False, f"No se pudo conectar a MySQL: {error}"

    def cargar_datos(self):
        """Carga usuarios y tareas directamente desde las tablas de MySQL."""
        conn = self.conectar()
        cursor = conn.cursor(dictionary=True)
        try:
            # 1. Cargar usuarios
            cursor.execute("SELECT id_usuario, nombre, email FROM usuarios ORDER BY id_usuario ASC;")
            filas_usuarios = cursor.fetchall()
            usuarios = [Usuario(f["id_usuario"], f["nombre"], f["email"]) for f in filas_usuarios]
            usuarios_por_id = {u.id: u for u in usuarios}

            # 2. Cargar tareas (a través de la vista o joins con las tablas de especialización)
            consulta_tareas = """
            SELECT 
                t.id_tarea,
                t.titulo,
                t.descripcion,
                t.estado,
                t.tipo_prioridad,
                t.id_usuario,
                ta.horas_estimadas,
                ta.fecha_limite,
                tm.dias_vencimiento,
                tm.frecuencia,
                tb.es_postergable,
                tb.condicion
            FROM tareas t
            LEFT JOIN tareas_alta_prioridad ta ON t.id_tarea = ta.id_tarea
            LEFT JOIN tareas_media_prioridad tm ON t.id_tarea = tm.id_tarea
            LEFT JOIN tareas_baja_prioridad tb ON t.id_tarea = tb.id_tarea
            ORDER BY t.id_tarea ASC;
            """
            cursor.execute(consulta_tareas)
            filas_tareas = cursor.fetchall()

            tareas = []
            for f in filas_tareas:
                usuario = usuarios_por_id.get(f["id_usuario"])
                if not usuario:
                    continue

                tipo = f["tipo_prioridad"]
                p1, p2 = None, None
                if tipo == "Alta":
                    p1 = f["horas_estimadas"]
                    p2 = str(f["fecha_limite"]) if f["fecha_limite"] else None
                elif tipo == "Media":
                    p1 = f["dias_vencimiento"]
                    p2 = f["frecuencia"]
                elif tipo == "Baja":
                    p1 = bool(f["es_postergable"])
                    p2 = f["condicion"]

                tarea = TareaFactory.crear(
                    tipo,
                    f["id_tarea"],
                    f["titulo"],
                    f["descripcion"] or "",
                    f["estado"],
                    usuario,
                    p1,
                    p2,
                )
                tareas.append(tarea)

            return usuarios, tareas
        except Exception as error:
            raise ValueError(f"Error al leer datos desde MySQL: {error}") from error
        finally:
            cursor.close()
            conn.close()

    def guardar_datos(self, usuarios, tareas):
        """Sincroniza y guarda los usuarios y tareas en las tablas de MySQL."""
        conn = self.conectar()
        cursor = conn.cursor()
        try:
            # 1. Eliminar tareas que ya no existen en memoria
            ids_tareas = [t.id for t in tareas]
            if ids_tareas:
                formato_t = ",".join(["%s"] * len(ids_tareas))
                cursor.execute(f"DELETE FROM tareas WHERE id_tarea NOT IN ({formato_t})", ids_tareas)
            else:
                cursor.execute("DELETE FROM tareas")

            # 2. Eliminar usuarios que ya no existen en memoria
            ids_usuarios = [u.id for u in usuarios]
            if ids_usuarios:
                formato_u = ",".join(["%s"] * len(ids_usuarios))
                cursor.execute(f"DELETE FROM usuarios WHERE id_usuario NOT IN ({formato_u})", ids_usuarios)
            else:
                cursor.execute("DELETE FROM usuarios")

            # 3. Guardar / actualizar usuarios
            for u in usuarios:
                cursor.execute(
                    """
                    INSERT INTO usuarios (id_usuario, nombre, email)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE 
                        nombre = VALUES(nombre),
                        email = VALUES(email)
                    """,
                    (u.id, u.nombre, u.email),
                )

            # 4. Guardar / actualizar tareas
            for t in tareas:
                cursor.execute(
                    """
                    INSERT INTO tareas (id_tarea, titulo, descripcion, estado, tipo_prioridad, id_usuario)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE 
                        titulo = VALUES(titulo),
                        descripcion = VALUES(descripcion),
                        estado = VALUES(estado),
                        tipo_prioridad = VALUES(tipo_prioridad),
                        id_usuario = VALUES(id_usuario)
                    """,
                    (
                        t.id,
                        t.titulo,
                        t.descripcion or "",
                        t.estado.value if hasattr(t.estado, "value") else str(t.estado),
                        t.tipo_prioridad,
                        t.usuario_asignado.id,
                    ),
                )

                # Limpiar posibles subtipos previos si cambió la prioridad
                if t.tipo_prioridad == "Alta":
                    cursor.execute("DELETE FROM tareas_media_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute("DELETE FROM tareas_baja_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute(
                        """
                        INSERT INTO tareas_alta_prioridad (id_tarea, horas_estimadas, fecha_limite)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE 
                            horas_estimadas = VALUES(horas_estimadas),
                            fecha_limite = VALUES(fecha_limite)
                        """,
                        (t.id, t.horas_estimadas, str(t.fecha_limite)),
                    )
                elif t.tipo_prioridad == "Media":
                    cursor.execute("DELETE FROM tareas_alta_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute("DELETE FROM tareas_baja_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute(
                        """
                        INSERT INTO tareas_media_prioridad (id_tarea, dias_vencimiento, frecuencia)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE 
                            dias_vencimiento = VALUES(dias_vencimiento),
                            frecuencia = VALUES(frecuencia)
                        """,
                        (t.id, t.dias_vencimiento, t.frecuencia),
                    )
                elif t.tipo_prioridad == "Baja":
                    cursor.execute("DELETE FROM tareas_alta_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute("DELETE FROM tareas_media_prioridad WHERE id_tarea = %s", (t.id,))
                    cursor.execute(
                        """
                        INSERT INTO tareas_baja_prioridad (id_tarea, es_postergable, condicion)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE 
                            es_postergable = VALUES(es_postergable),
                            condicion = VALUES(condicion)
                        """,
                        (t.id, 1 if t.es_postergable else 0, t.condicion),
                    )

            conn.commit()
        except Exception as error:
            conn.rollback()
            raise ValueError(f"Error al guardar datos en MySQL: {error}") from error
        finally:
            cursor.close()
            conn.close()
