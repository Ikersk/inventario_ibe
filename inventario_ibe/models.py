"""Modelos declarativos del inventario (SQLAlchemy 2.0 tipado).

Las cantidades y concentraciones numéricas se almacenan en campos float con sus
unidades; el número de envases y los niveles NFPA se almacenan como enteros.
Los campos descriptivos conservan texto para no perder la información no
estructurada del libro (RF-7, RF-21 y RF-22).

No hay fechas, historial de préstamos, ubicación bibliográfica ni número de fila
de origen: la spec 001 no los pide.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

#: Valor canónico del estado de préstamo de todo el material bibliográfico (RF-5).
ESTADO_PRESTAMO_DISPONIBLE = "disponible"


class Base(DeclarativeBase):
    """Base declarativa común: expone la metadata que usa `db.init_db`."""


class Reactivo(Base):
    """Reactivo o muestra de laboratorio, con su zona y su ubicación física."""

    __tablename__ = "reactivo"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # `zona` es la hoja de origen: "Estantes", "Nevera" o "Mesón 3 central".
    zona: Mapped[str]
    ubicacion: Mapped[str | None]
    categoria: Mapped[str | None]
    nombre: Mapped[str]
    marca: Mapped[str | None]
    formula: Mapped[str | None]
    etiqueta: Mapped[str | None]
    estado_fisico: Mapped[str | None]
    cantidad: Mapped[float | None]
    unidad: Mapped[str | None]
    concentracion_valor: Mapped[float | None]
    concentracion_unidad: Mapped[str | None]
    recipiente: Mapped[str | None]
    observaciones: Mapped[str | None]

    nro_envases: Mapped[int | None]

    # Niveles NFPA 704 estructurados; las descripciones permanecen como texto.
    nfpa_salud: Mapped[int | None]
    nfpa_inflamabilidad: Mapped[int | None]
    nfpa_reactividad: Mapped[int | None]
    nfpa_especifico: Mapped[str | None]

    # Umbral opcional de stock, en la misma unidad que `cantidad` (RF-23).
    stock_minimo: Mapped[float | None]


class MaterialBibliografico(Base):
    """Libro o revista de la biblioteca del laboratorio."""

    __tablename__ = "material_bibliografico"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str]
    autor: Mapped[str | None]
    categoria: Mapped[str | None]
    codigo: Mapped[str | None]
    estado_prestamo: Mapped[str] = mapped_column(default=ESTADO_PRESTAMO_DISPONIBLE)


class HistorialCambio(Base):
    """Entrada de la bitácora de cambios (RF-5, RF-8, RF-38; spec 008: RF-13).

    La bitácora es de solo anexar salvo el vaciado total confirmado de la spec
    008; sigue prohibido editar o eliminar entradas individuales o parciales.
    """

    __tablename__ = "historial_cambio"
    __table_args__ = (Index("ix_historial_fecha_hora", "fecha_hora"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    fecha_hora: Mapped[datetime]
    responsable: Mapped[str]
    # Tipos de acción (lista cerrada): creación, edición, edición de catálogo,
    # descuento, eliminación, importación, limpieza de historial.
    tipo_accion: Mapped[str]
    # "reactivo" | "bibliográfico" | "catálogo" | "historial" | None (importación).
    tipo_registro: Mapped[str | None]
    nombre_registro: Mapped[str | None]
    impacto: Mapped[str]


class Responsable(Base):
    """Nombre de responsable conocido y compartido por la red local (RF-1, RF-2)."""

    __tablename__ = "responsable"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # La longitud normalizada de 1 a 60 se valida en la capa de escritura (RF-2).
    nombre: Mapped[str] = mapped_column(unique=True)
