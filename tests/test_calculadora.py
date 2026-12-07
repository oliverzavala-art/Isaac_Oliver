import unittest

from calculadora_de_distancias import (
    calcular_distancia,
    calcular_tiempo_viaje,
    convertir_horas_a_horas_y_minutos,
)


class CalculadoraTests(unittest.TestCase):
    def test_ciudades_iguales_tienen_distancia_cero(self):
        coordenadas = (19.4326, -99.1332)

        self.assertEqual(calcular_distancia(coordenadas, coordenadas), 0.0)

    def test_rechaza_velocidad_cero(self):
        with self.assertRaises(ValueError):
            calcular_tiempo_viaje(100, 0)

    def test_rechaza_distancia_negativa(self):
        with self.assertRaises(ValueError):
            calcular_tiempo_viaje(-1, 80)

    def test_convierte_horas_a_horas_y_minutos(self):
        self.assertEqual(
            convertir_horas_a_horas_y_minutos(1.5),
            "1 hora 30 minutos",
        )


if __name__ == "__main__":
    unittest.main()
