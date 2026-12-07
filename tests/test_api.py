import unittest

from api import dividir_ciudad_y_pais


class DividirCiudadYPaisTests(unittest.TestCase):
    def test_infiere_estados_unidos_para_ciudad_y_estado(self):
        self.assertEqual(
            dividir_ciudad_y_pais("Ogden, Utah"),
            ("ogden", "estados unidos"),
        )

    def test_acepta_ciudad_estado_y_pais_explicito(self):
        self.assertEqual(
            dividir_ciudad_y_pais("Salt Lake City, Utah, Estados Unidos"),
            ("salt lake city", "estados unidos"),
        )


if __name__ == "__main__":
    unittest.main()
