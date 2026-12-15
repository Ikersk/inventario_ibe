# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- Fase de levantamiento y diseño completada; listos para iniciar codificación en WSL 2.
- Excel original conservado en `data/inventario lab biofisica ibe.xlsx`; contiene **493 reactivos/muestras** (`Estantes`: 198, `Nevera`: 263, `Mesón 3 central`: 32) y **79 libros/revistas** (`Biblioteca`).
- Hardware servidor inspeccionado en el IBE: Raspberry Pi 4 (ARM64, 2 GB RAM + 1.8 GB Swap, Debian 13, Python 3.13.5)

## Decisiones (y por qué)
- **Python + Reflex full-stack:** Permite desarrollar frontend reactivo, backend y exportación Excel en un solo lenguaje sin mantener dos repositorios.
- **SQLite con modo WAL:** Cero procesos extra en RAM (crítico por los 2 GB de la Raspberry Pi) y soporte seguro para lecturas/escrituras concurrentes en red local.
- **Despliegue nativo con `uv` + `systemd` (sin Docker):** Docker consumiría demasiada memoria en la Pi de 2 GB; compilar el frontend en la PC de desarrollo evita picos de RAM al desplegar.
- **Unificar las 3 hojas de sustancias en la tabla `Reactivo`:** Diferenciadas por el campo `zona` (`"Estantes"`, `"Nevera"`, `"Mesón 3 central"`), simplifica búsquedas globales y filtros por riesgo NFPA 704.
- **Guardar cantidades y valores NFPA como `str | None`:** El Excel contiene expresiones mixtas (`"1L=1,08kg"`, `"1 C/U"`, `"2 o 3"`) que fallarían con validación numérica estricta.

## Aprendizajes y errores a evitar
- En el Excel, `Estantes` y `Nevera` heredan la ubicación hacia abajo dejando celdas vacías; omitir `ffill()` deja la mayoría de los registros sin ubicación física.
- En la hoja `Nevera`, la columna `Etiqueta` mezcla códigos, años (`2015`, `2017`) y marcas (`Marca: SIGMA`); conservar el texto limpio sin asumir formato único.

## Próximos pasos
- Inicializar el proyecto Reflex con `uv` en WSL 2 y crear `inventario_ibe/db.py` y `inventario_ibe/models.py`.
- Implementar y verificar `scripts/seed_excel.py` comprobando la carga íntegra de los 493 reactivos y 79 libros.
- Construir la interfaz web (tablas con búsqueda/filtros por zona y NFPA, CRUD y exportación `.xlsx`).
