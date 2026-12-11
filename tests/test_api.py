import unittest
from unittest.mock import Mock, patch

from api import (
    URL_GEOCODIFICACION,
    dividir_ciudad_y_pais,
    obtener_ubicacion,
    pais_coincide,
)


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

    def test_acepta_un_pais_que_no_esta_en_el_catalogo_fijo(self):
        self.assertEqual(
            dividir_ciudad_y_pais("Reykjavik, Islandia"),
            ("reykjavik", "islandia"),
        )

    def test_rechaza_nombre_de_pais_con_letra_adicional(self):
        resultado = {
            "address": {
                "country": "Peru",
                "country_code": "pe",
            }
        }

        self.assertFalse(pais_coincide(resultado, "Peruu"))

    @patch("api.requests.get")
    def test_consulta_en_linea_un_pais_fuera_del_catalogo(self, obtener):
        respuesta = Mock()
        respuesta.json.return_value = [
            {
                "lat": "64.1466",
                "lon": "-21.9426",
                "address": {
                    "country": "Islandia",
                    "country_code": "is",
                },
            }
        ]
        obtener.return_value = respuesta

        resultados = obtener_ubicacion("Reykjavik", "islandia")

        self.assertEqual(resultados[0]["address"]["country_code"], "is")
        obtener.assert_called_once()
        argumentos, opciones = obtener.call_args
        self.assertEqual(argumentos[0], URL_GEOCODIFICACION)
        self.assertEqual(opciones["params"]["country"], "islandia")


if __name__ == "__main__":
    unittest.main()
