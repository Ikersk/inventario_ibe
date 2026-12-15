# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas; mantener solo estado y decisiones útiles.

## Estado actual
- Spec 001 cerrada: T1–T10 completadas. Revisión final @reviewer: **APROBADO**, RF-1…RF-26.
- `uv run pytest` local: **288 passed**. El usuario reporta `uv run pytest tests/test_integracion_excel.py -q` verde en Raspberry Pi, con asserts de RNF-1 (<60 s) y RNF-2 (<300 MB) satisfechos; el agente no ejecutó esa prueba en Pi de forma independiente.
- T9 verificó integración completa, conteos 493/79, persistencia/reapertura/repetibilidad y trazabilidad RF-1…RF-26. No hay defectos de código adicionales.
- Correcciones de revisión: RF-8 normaliza todos los textos y capitaliza solo la primera letra de nombre/ubicación; RF-17 examina columnas reconocidas y excluye ubicación heredada/préstamos; RF-18 maneja fallos de BD sin traza ni falso éxito; XML malformado aborta con informe español y causa concreta, sin modificar inventario previo.
- T10 completó el reinicio de `/home/ikers/workspace/projects/inventario_ibe/data/inventario.db`: esquema objetivo (`Reactivo` actualizado, `MaterialBibliografico` conservado) y WAL activo. Después, con autorización explícita del usuario, se ejecutó exitosamente `uv run python scripts/seed_excel.py`; la BD ya no está vacía.
- La carga autorizada registró 493 reactivos (198 Estantes, 263 Nevera, 32 Mesón 3 central) y 79 bibliográficos; emitió 69 avisos, incluidos duplicados esperados y la fila Nevera 234 sin nombre pero con otros datos. Excel original intacto (SHA-256 `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`).
- T4 implementa parseo estructurado de cantidades, concentración y envases, conservando rechazos normalizados en observaciones. T5 extrae niveles NFPA enteros 0–4 y conserva el residuo descriptivo en `nfpa_especifico` o en observaciones.
- T6 selecciona masa si ambos valores son numéricos y el estado es `Sólido`; para `Líquido`, `Otros` o estado ausente prevalece volumen. Estado físico solo queda `Sólido`, `Líquido`, `Otros` o ausente; el origen no canónico se conserva.
- T7 normaliza categorías de Biblioteca: `Biología celular` ignora tildes/case/espacios; `Revista Cienfi` → `Revista científica`; `Fisicoquimica` → `Fisicoquímica`; categorías nuevas siguen abiertas y normalizadas.
- T7 unifica marcas SIGMA/Sigma → `Sigma`, J.T.Baker/J.T. Baker → `J.T. Baker`, Riedel de Haën/Riedel-de-Haën → `Riedel-de-Haën`. `Marca:` en etiqueta no distingue mayúsculas; se extrae respetando si ya existe marca y se conserva el texto residual según RF-25.
- T7 canoniza recipientes: Viales → Vial; Tubo de ensayo → Tubo; Toper de plástico y Recipiente de plástico blanco/cuadrado → Recipiente plástico; Botella grande/Botella de plástico → Botella; Frasco de compota de vidrio → Frasco. Los detalles aprobados se conservan en observaciones; los demás valores quedan abiertos.
- Orden aprobado de observaciones: texto previo; fragmentos RF-7 (Volumen, Masa, Concentración, cantidad secundaria, Envases, NFPA salud, inflamabilidad y reactividad); origen de estado físico; detalles de recipiente al final. Separador `; `; omitir ausentes.

## Decisiones importantes
- Modelos SQLAlchemy declarativos, no `rx.Model`; pruebas y sesiones temporales independientes del arranque de la app.
- SQLite WAL y reemplazo total atómico (`DELETE` + `INSERT` en `engine.begin()`); inicialización ordinaria no reinicia ni borra datos.
- 493/79 son referencias, no límites: si difieren, avisar y cargar si hay registros válidos.
- `estado_prestamo` canónico `disponible`; ignorar la columna de préstamos del Excel.
- Campos objetivo: cantidad/concentración `float | None`, unidades `str | None`, envases `int | None`, NFPA `int | None` (0–4); descripciones se conservan como texto.
- La ingesta no importa modelos/DB/persistencia. `_fila` identifica filas reales para avisos y se excluye antes de insertar. T8 probó en SQLite temporal persistencia final, reemplazo atómico, idempotencia, rollback, snapshot concurrente y reapertura; `persistencia.py` no necesitó cambios.
- La carga es solo por consola; libro original siempre de solo lectura.
- T3 añade `reiniciar_esquema(ruta)`, probado únicamente en SQLite temporal; valida esquema heredado, descarta filas de ambas tablas, reemplaza el esquema de `Reactivo`, conserva el bibliográfico y revierte ante fallo; mantiene WAL y no lee ni recarga Excel.

## Aprendizajes y errores a evitar
- Filas solo-ubicación (12 Estantes, 1 Nevera) fijan herencia sin aviso; en la carga autorizada, Nevera 234 produjo un aviso por no tener nombre pese a contener otros datos.
- Biblioteca: 79 registros; `Préstamos` vacía; 13 categorías crudas → 11 canónicas. Duplicados reales se conservan y se avisan.
- Recortar nombres de hojas y encabezados; las hojas del libro original tienen espacios finales.
- No usar `pandas.read_excel(dtype=str)`: pierde formato numérico. Usar OpenPyXL (`data_only=True`) y `texto_mostrado`.
- Excel no distingue `500` de `500.0`; OpenPyXL devuelve `int` cuando es entero.
- Context7 no verificó documentación de la técnica de reinicio: rechazó la autenticación. La operación y su rollback sí se validaron localmente con pruebas SQLite temporales.

## Próximo paso
- Iniciar la spec 002 de interfaz de consulta, búsqueda y filtros del inventario. La spec 001 está cerrada y la BD contiene 493 reactivos y 79 registros bibliográficos; cualquier recarga futura que reemplace la BD requiere autorización explícita.
