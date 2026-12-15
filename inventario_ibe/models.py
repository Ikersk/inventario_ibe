"""Modelos declarativos del inventario (SQLAlchemy 2.0 tipado).

Las cantidades y concentraciones numéricas se almacenan en campos float con sus
unidades; el número de envases y los niveles NFPA se almacenan como enteros.
Los campos descriptivos conservan texto para no perder la información no
estructurada del libro (RF-7, RF-21 y RF-22).

No hay fechas, historial de préstamos, ubicación bibliográfica ni número de fila
de origen: la spec 001 no los pide.
"""

from __future__ import annotations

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


class MaterialBibliografico(Base):
    """Libro o revista de la biblioteca del laboratorio."""

    __tablename__ = "material_bibliografico"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str]
    autor: Mapped[str | None]
    categoria: Mapped[str | None]
    codigo: Mapped[str | None]
    estado_prestamo: Mapped[str] = mapped_column(default=ESTADO_PRESTAMO_DISPONIBLE)
