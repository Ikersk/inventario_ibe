"""Ingesta del libro de Excel: funciones puras, sin base de datos ni interfaz.

Regla de capas: este paquete no importa `inventario_ibe.db`, `inventario_ibe.models`,
`inventario_ibe.persistencia` ni `reflex`. Todo lo que hay aquí recibe y devuelve
estructuras de Python y se puede probar sin tocar disco ni red.
"""
