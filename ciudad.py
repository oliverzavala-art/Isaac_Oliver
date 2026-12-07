from dataclasses import dataclass


@dataclass(frozen=True)
class Ciudad:
    nombre: str
    latitud: float
    longitud: float

    def __post_init__(self):
        nombre = self.nombre.strip() if isinstance(self.nombre, str) else ""
        if not nombre:
            raise ValueError("El nombre de la ciudad no puede estar vacío.")

        try:
            latitud = float(self.latitud)
            longitud = float(self.longitud)
        except (TypeError, ValueError) as error:
            raise ValueError("Las coordenadas deben ser números.") from error

        if not -90.0 <= latitud <= 90.0:
            raise ValueError("La latitud debe estar entre -90 y 90.")
        if not -180.0 <= longitud <= 180.0:
            raise ValueError("La longitud debe estar entre -180 y 180.")

        object.__setattr__(self, "nombre", nombre)
        object.__setattr__(self, "latitud", latitud)
        object.__setattr__(self, "longitud", longitud)

    @property
    def coordenadas(self) -> tuple[float, float]:
        return self.latitud, self.longitud

    def __str__(self) -> str:
        return f"{self.nombre} ({self.latitud:.6f}, {self.longitud:.6f})"

