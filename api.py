import requests

URL_API = "https://jsonplaceholder.typicode.com/todos/1"
URL_GEOCODIFICACION = "https://nominatim.openstreetmap.org/search"
URL_PRONOSTICO = "https://api.open-meteo.com/v1/forecast"
ENCABEZADOS_GEOCODIFICACION = {
    "User-Agent": "calculadora-distancias-isaac-oliver/1.0"
}


def obtener_datos():
    """Realiza la petición HTTPS a la API y devuelve los datos en memoria como diccionario."""
    try:
        respuesta = requests.get(URL_API, timeout=10)
        respuesta.raise_for_status()
        return respuesta.json()
    except requests.exceptions.RequestException as error:
        print(f"Ocurrió un error de conexión: {error}")
        return None
    except ValueError as error:
        print(f"La API devolvió datos no válidos: {error}")
        return None


def obtener_coordenadas(ciudad):
    """Busca una ciudad y devuelve sus coordenadas como (latitud, longitud)."""
    try:
        respuesta = requests.get(
            URL_GEOCODIFICACION,
            params={
                "q": ciudad,
                "format": "jsonv2",
                "limit": 1,
                "addressdetails": 1,
                "accept-language": "es",
            },
            headers=ENCABEZADOS_GEOCODIFICACION,
            timeout=10,
        )
        respuesta.raise_for_status()
        resultados = respuesta.json()
    except (requests.exceptions.RequestException, ValueError) as error:
        print(f"No se pudieron consultar las coordenadas de {ciudad}: {error}")
        return None

    if not resultados:
        print(f"No se encontró la ciudad «{ciudad}».")
        return None

    try:
        return float(resultados[0]["lat"]), float(resultados[0]["lon"])
    except (KeyError, TypeError, ValueError) as error:
        print(f"La API devolvió coordenadas no válidas para {ciudad}: {error}")
        return None


def obtener_ubicacion(ciudad, pais):
    """Busca una ciudad y devuelve sus datos completos para validar ciudad y país."""
    try:
        respuesta = requests.get(
            URL_GEOCODIFICACION,
            params={
                "city": ciudad,
                "country": pais,
                "format": "jsonv2",
                "limit": 5,
                "addressdetails": 1,
                "accept-language": "es",
            },
            headers=ENCABEZADOS_GEOCODIFICACION,
            timeout=10,
        )
        respuesta.raise_for_status()
        resultados = respuesta.json()
    except (requests.exceptions.RequestException, ValueError) as error:
        print(f"No se pudieron consultar las coordenadas de {ciudad}: {error}")
        return None

    if not resultados:
        return None

    return resultados


def obtener_zona_horaria(latitud, longitud):
    """Devuelve el nombre de la zona horaria y su desfase UTC actual."""
    try:
        respuesta = requests.get(
            URL_PRONOSTICO,
            params={
                "latitude": latitud,
                "longitude": longitud,
                "current": "temperature_2m",
                "timezone": "auto",
            },
            timeout=10,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()
    except (requests.exceptions.RequestException, ValueError) as error:
        raise RuntimeError(
            f"No se pudo consultar la zona horaria: {error}"
        ) from error

    try:
        return datos["timezone"], int(datos["utc_offset_seconds"])
    except (KeyError, TypeError, ValueError) as error:
        raise RuntimeError(
            "La API devolvió datos de zona horaria no válidos."
        ) from error
