import unittest

from ciudad import Ciudad


class CiudadTests(unittest.TestCase):
    def test_convierte_y_guarda_valores_numericos(self):
        ciudad = Ciudad("  Madrid, España  ", "40.4168", "-3.7038")

        self.assertEqual(ciudad.nombre, "Madrid, España")
        self.assertIsInstance(ciudad.latitud, float)
        self.assertIsInstance(ciudad.longitud, float)
        self.assertEqual(ciudad.coordenadas, (40.4168, -3.7038))

    def test_rechaza_latitud_fuera_de_rango(self):
        with self.assertRaisesRegex(ValueError, "latitud"):
            Ciudad("Madrid", 91, 0)

    def test_rechaza_longitud_fuera_de_rango(self):
        with self.assertRaisesRegex(ValueError, "longitud"):
            Ciudad("Madrid", 40, 181)

    def test_rechaza_nombre_vacio(self):
        with self.assertRaisesRegex(ValueError, "nombre"):
            Ciudad("   ", 40, -3)


if __name__ == "__main__":
    unittest.main()
