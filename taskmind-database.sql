-- ==========================================================
-- PROYECTO: TaskMind
-- SCRIPT DE BASE DE DATOS (MySQL / MariaDB)
-- Estructurado siguiendo el ejemplo y buenas prácticas del docente
-- ==========================================================

-- 1. CREACIÓN Y USO DE LA BASE DE DATOS
CREATE DATABASE IF NOT EXISTS taskmind_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_general_ci;

USE taskmind_db;

-- ----------------------------------------------------------
-- 2. DDL: CREACIÓN DE TABLAS PRINCIPALES (SUPERCLASES / ENTIDADES)
-- ----------------------------------------------------------

-- TABLA: USUARIOS
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    activo BOOLEAN DEFAULT TRUE,
    CONSTRAINT chk_nombre_len CHECK (CHAR_LENGTH(TRIM(nombre)) >= 3)
);

-- TABLA: TAREAS (Entidad Base / Superclase)
CREATE TABLE IF NOT EXISTS tareas (
    id_tarea INT AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(80) NOT NULL,
    descripcion VARCHAR(250) NULL,
    estado ENUM('PENDIENTE', 'COMPLETADA', 'CANCELADA') NOT NULL DEFAULT 'PENDIENTE',
    tipo_prioridad ENUM('Alta', 'Media', 'Baja') NOT NULL,
    id_usuario INT NOT NULL,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tareas_usuario FOREIGN KEY (id_usuario) 
        REFERENCES usuarios(id_usuario) 
        ON DELETE RESTRICT 
        ON UPDATE CASCADE,
    CONSTRAINT chk_titulo_len CHECK (CHAR_LENGTH(TRIM(titulo)) >= 3)
);

-- ----------------------------------------------------------
-- 3. DDL: ESPECIALIZACIÓN / SUBCLASES DE TAREAS (HERENCIA POO A SQL)
-- Siguiendo el modelo de herencia (Class Table Inheritance) visto en clase
-- ----------------------------------------------------------

-- SUBCLASE: TAREAS DE ALTA PRIORIDAD
CREATE TABLE IF NOT EXISTS tareas_alta_prioridad (
    id_tarea INT PRIMARY KEY,
    horas_estimadas INT NOT NULL,
    fecha_limite DATE NOT NULL,
    CONSTRAINT fk_alta_tarea FOREIGN KEY (id_tarea) 
        REFERENCES tareas(id_tarea) 
        ON DELETE CASCADE 
        ON UPDATE CASCADE,
    CONSTRAINT chk_horas_estimadas CHECK (horas_estimadas > 0)
);

-- SUBCLASE: TAREAS DE MEDIA PRIORIDAD
CREATE TABLE IF NOT EXISTS tareas_media_prioridad (
    id_tarea INT PRIMARY KEY,
    dias_vencimiento INT NOT NULL,
    frecuencia VARCHAR(40) NOT NULL,
    CONSTRAINT fk_media_tarea FOREIGN KEY (id_tarea) 
        REFERENCES tareas(id_tarea) 
        ON DELETE CASCADE 
        ON UPDATE CASCADE,
    CONSTRAINT chk_dias_vencimiento CHECK (dias_vencimiento > 0)
);

-- SUBCLASE: TAREAS DE BAJA PRIORIDAD
CREATE TABLE IF NOT EXISTS tareas_baja_prioridad (
    id_tarea INT PRIMARY KEY,
    es_postergable BOOLEAN NOT NULL DEFAULT TRUE,
    condicion VARCHAR(80) NOT NULL,
    CONSTRAINT fk_baja_tarea FOREIGN KEY (id_tarea) 
        REFERENCES tareas(id_tarea) 
        ON DELETE CASCADE 
        ON UPDATE CASCADE
);

-- ----------------------------------------------------------
-- 4. ÍNDICES DE RENDIMIENTO (Como en el ejemplo del docente)
-- ----------------------------------------------------------
CREATE INDEX idx_tareas_estado ON tareas(estado);
CREATE INDEX idx_tareas_tipo_prioridad ON tareas(tipo_prioridad);
CREATE INDEX idx_tareas_id_usuario ON tareas(id_usuario);
CREATE INDEX idx_tareas_alta_fecha_limite ON tareas_alta_prioridad(fecha_limite);

-- ----------------------------------------------------------
-- 5. VISTA INTEGRADORA (JOIN para consultar tareas con su detalle)
-- ----------------------------------------------------------
CREATE OR REPLACE VIEW vista_tareas_completas AS
SELECT 
    t.id_tarea,
    t.titulo,
    t.descripcion,
    t.estado,
    t.tipo_prioridad,
    t.fecha_creacion,
    u.id_usuario,
    u.nombre AS nombre_usuario,
    u.email AS email_usuario,
    -- Datos específicos según prioridad
    ta.horas_estimadas,
    ta.fecha_limite,
    tm.dias_vencimiento,
    tm.frecuencia,
    tb.es_postergable,
    tb.condicion
FROM tareas t
JOIN usuarios u ON t.id_usuario = u.id_usuario
LEFT JOIN tareas_alta_prioridad ta ON t.id_tarea = ta.id_tarea
LEFT JOIN tareas_media_prioridad tm ON t.id_tarea = tm.id_tarea
LEFT JOIN tareas_baja_prioridad tb ON t.id_tarea = tb.id_tarea;

-- ==========================================================
-- 6. DML: INSERCIÓN DE DATOS DE PRUEBA (Extraídos de TaskMind)
-- ==========================================================

-- Usuarios de prueba (desde usuarios.json)
INSERT INTO usuarios (id_usuario, nombre, email) VALUES
(1, 'Carlos Gomez', 'carlos@email.com'),
(2, 'Sergio Poblete', 'serg.pobletec@duocuc.cl'),
(3, 'Carla Cataldo', 'carla@duocuc.cl'),
(4, 'Alejandra Santa Cruz', 'alejasantacruz@gmail.com')
ON DUPLICATE KEY UPDATE nombre = VALUES(nombre), email = VALUES(email);

-- Tareas base (desde tareas.json)
INSERT INTO tareas (id_tarea, titulo, descripcion, estado, tipo_prioridad, id_usuario) VALUES
(1, 'Proyecto de POO', 'Entregar código fuenteee', 'PENDIENTE', 'Alta', 1),
(2, 'Gimnacio', 'sentadillas', 'COMPLETADA', 'Alta', 2),
(3, 'Estudiar', 'prueba de matematicas', 'CANCELADA', 'Media', 2),
(4, 'ducharme', 'me hace falta', 'COMPLETADA', 'Alta', 2)
ON DUPLICATE KEY UPDATE titulo = VALUES(titulo), descripcion = VALUES(descripcion), estado = VALUES(estado);

-- Detalle de Alta Prioridad
INSERT INTO tareas_alta_prioridad (id_tarea, horas_estimadas, fecha_limite) VALUES
(1, 10, '2026-10-15'),
(2, 1, '2026-11-01'),
(4, 1, '2026-12-12')
ON DUPLICATE KEY UPDATE horas_estimadas = VALUES(horas_estimadas), fecha_limite = VALUES(fecha_limite);

-- Detalle de Media Prioridad
INSERT INTO tareas_media_prioridad (id_tarea, dias_vencimiento, frecuencia) VALUES
(3, 15, '10')
ON DUPLICATE KEY UPDATE dias_vencimiento = VALUES(dias_vencimiento), frecuencia = VALUES(frecuencia);

-- ==========================================================
-- 7. DML: CONSULTAS DE EJEMPLO (Como las mostradas en clase)
-- ==========================================================

-- A) Listar todas las tareas con su usuario y detalles completos
SELECT * FROM vista_tareas_completas;

-- B) Cantidad de tareas asignadas por usuario (GROUP BY similar al ejercicio del profesor)
SELECT 
    u.id_usuario,
    u.nombre,
    COUNT(t.id_tarea) AS total_tareas
FROM usuarios u
LEFT JOIN tareas t ON u.id_usuario = t.id_usuario
GROUP BY u.id_usuario, u.nombre
ORDER BY total_tareas DESC;

-- C) Tareas pendientes ordenadas por fecha de creación
SELECT 
    id_tarea,
    titulo,
    tipo_prioridad,
    estado
FROM tareas
WHERE estado = 'PENDIENTE'
ORDER BY id_tarea ASC;
