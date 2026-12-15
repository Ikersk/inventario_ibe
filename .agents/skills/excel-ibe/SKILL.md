---
name: excel-ibe
description: Úsala siempre que trabajes con archivos Excel (.xlsx) del Laboratorio de Biofísica (IBE - UCV): scripts de carga inicial (seed_excel.py), importación masiva desde la interfaz o exportación de reportes con Pandas y OpenPyXL.
---

# Manejo del Excel — Inventario Biofísica (IBE - UCV)

Reglas y mapeo exacto para leer, limpiar y exportar el inventario (`data/inventario lab biofisica ibe.xlsx`) hacia los modelos SQLite (`Reactivo` y `MaterialBibliografico`).

## 1. Estructura del libro Excel original
El archivo contiene **4 hojas** cuyos nombres reales tienen espacios finales (aplicar `.strip()` al buscarlas):
1. `'Estantes '` -> `zona = "Estantes"` (**198** reactivos válidos).
2. `'Nevera '` -> `zona = "Nevera"` (**263** reactivos/muestras válidos).
3. `'Mesón 3 central '` -> `zona = "Mesón 3 central"` (**32** reactivos válidos).
4. `'Biblioteca '` -> tabla `material_bibliografico` (**79** libros y revistas).

## 2. Reglas de limpieza al importar (Pandas + OpenPyXL)

### A. Hojas de sustancias (`Estantes`, `Nevera`, `Mesón 3 central`)
- **Doble encabezado:** La primera fila de datos (índice `0` tras leer con `pd.read_excel`) contiene los subencabezados de `Fórmula`, `Cantidad inicial` (`volumen (ml)`, `masa (g)`, `nro. de envases`) y `NFPA 704` (`Peligro a la salud`, `Riesgo de inflamabilidad`, `Riesgo por reactividad`, `Peligro específico`). Descartar esa fila (`df = df.iloc[1:].copy()`) tras mapear las columnas por posición/nombre.
- **Ubicaciones heredadas (`ffill`):** En `Estantes` y `Nevera`, la ubicación física aparece en una sola fila y queda `NaN` en las filas inferiores del mismo tramo o repisa. Ejecutar `df["ubicacion"] = df["ubicacion"].ffill()` **antes** de eliminar filas sin `Nombre`.
- **Filtrado de filas estructurales:** En `Estantes` existen 12 filas que solo contienen el título del estante y tienen `Nombre` vacío. Una vez aplicado `ffill()`, eliminar toda fila donde `Nombre` sea `NaN` o cadena vacía.
- **Mapeo exacto de columnas por hoja:**
  - **`Estantes` (16 cols):** `0: clasificacion`, `1: ubicacion`, `2: nombre`, `3: marca`, `4: formula`, `5: etiqueta`, `6: estado_fisico`, `7: concentracion`, `8: volumen_ml`, `9: masa_g`, `10: nro_envases`, `11: nfpa_salud`, `12: nfpa_inflamabilidad`, `13: nfpa_reactividad`, `14: nfpa_especifico`, `15: observaciones` (`recipiente = None`).
  - **`Nevera` (16 cols):** `0: clasificacion`, `1: ubicacion`, `2: recipiente`, `3: nombre`, `4: formula`, `5: etiqueta`, `6: estado_fisico`, `7: concentracion`, `8: volumen_ml`, `9: masa_g`, `10: nro_envases`, `11: nfpa_salud`, `12: nfpa_inflamabilidad`, `13: nfpa_reactividad`, `14: nfpa_especifico`, `15: observaciones` (`marca = None`; notar que `Etiqueta` puede contener códigos, años como `"2015"` o `"Marca: SIGMA"`).
  - **`Mesón 3 central` (15 cols):** `0: clasificacion` (`Orgánicos`, `Ácidos`, `Bases`, `Sólidos`), `1: nombre`, `2: marca`, `3: formula`, `4: etiqueta`, `5: estado_fisico`, `6: concentracion`, `7: volumen_ml`, `8: masa_g`, `9: nro_envases`, `10: nfpa_salud`, `11: nfpa_inflamabilidad`, `12: nfpa_reactividad`, `13: nfpa_especifico`, `14: observaciones` (`ubicacion = "Mesón 3 central"`, `recipiente = None`).
- **Tipado estricto como texto (`str | None`):** Convertir todos los valores no nulos a `str(val).strip()` (convirtiendo `NaN` o strings vacíos en `None`). Nunca convertir cantidades ni riesgos NFPA a `int` o `float`, ya que hay valores mixtos (`"1L=1,08kg"`, `"1 C/U"`, `"2 o 3"`, `"3 o 4"`).

### B. Hoja `Biblioteca`
- Tiene encabezado simple (1 fila) con 5 columnas (`Libro`, `Autor`, `Categoría `, `Código`, `Préstamos `).
- Mapear: `Libro -> titulo`, `Autor -> autor`, `Categoría  -> categoria`, `Código -> codigo`.
- Normalizar `categoria` con `.strip().capitalize()` para unificar variantes con espacios o mayúsculas inconsistentes (ej. `"Biología Celular "`, `"Biología Celular"`, `"Biología celular"`).

### C. Idempotencia y protección de archivos
- Nunca sobrescribir ni modificar el archivo `.xlsx` original del laboratorio.
- `seed_excel.py` debe limpiar las tablas `reactivo` y `material_bibliografico` antes de reinsertar (o verificar si ya existen registros) para que ejecutarlo varias veces no duplique datos.

## 3. Reglas para exportación a `.xlsx`
- Al exportar desde la aplicación web, generar el archivo en memoria (`io.BytesIO`) usando `pd.ExcelWriter(..., engine="openpyxl")` y servirlo con `rx.download`.
- Separar la exportación en pestañas limpias (`Estantes`, `Nevera`, `Mesón 3 central`, `Biblioteca`) o permitir exportar los resultados filtrados actuales con encabezados legibles en español.

## 4. Verificación obligatoria
Tras ejecutar `seed_excel.py` o una importación desde la web, comprobar en SQLite:
- Total `Reactivo`: **493** registros (`Estantes`: **198**, `Nevera`: **263**, `Mesón 3 central`: **32**).
- Total `MaterialBibliografico`: **79** registros.
- Ningún registro con `ubicacion` nula en las zonas `Estantes` y `Nevera`.