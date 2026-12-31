"""Lógica pura de la gestión del inventario: bitácora, validación, consumo y Excel.

Regla de capas: este paquete no importa `reflex`, ni `inventario_ibe.db`, ni
`inventario_ibe.models`, ni sesiones ORM vivas. Las funciones reciben y devuelven
estructuras de Python, sin reloj ni estado global, y se prueban con pytest.
"""
