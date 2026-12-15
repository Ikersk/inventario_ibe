"""Modelos declarativos del inventario (SQLAlchemy 2.0 tipado).

Las cantidades (`volumen`, `masa`, `nro_envases`) y los riesgos NFPA 704 se
guardan **siempre como texto** (`str | None`). El libro del laboratorio mezcla
números y expresiones (`"1L=1,08kg"`, `"1 C/U"`, `"500"`, `"0.5L"`, `"2 o 3"`),
y conservar la representación literal es un requisito de negocio (RF-7), no un
descuido de tipos: por eso no se usan `float`, `int` ni `Numeric`.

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
    concentracion: Mapped[str | None]
    recipiente: Mapped[str | None]
    observaciones: Mapped[str | None]

    # Cantidades: texto literal tal como lo muestra el libro (RF-7).
    volumen: Mapped[str | None]
    masa: Mapped[str | None]
    nro_envases: Mapped[str | None]

    # Riesgos NFPA 704: texto literal, igual que las cantidades (RF-7).
    nfpa_salud: Mapped[str | None]
    nfpa_inflamabilidad: Mapped[str | None]
    nfpa_reactividad: Mapped[str | None]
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
