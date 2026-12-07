import requests
import unicodedata

URL_API = "https://jsonplaceholder.typicode.com/todos/1"
URL_GEOCODIFICACION = "https://nominatim.openstreetmap.org/search"
URL_PRONOSTICO = "https://api.open-meteo.com/v1/forecast"
ENCABEZADOS_GEOCODIFICACION = {
    "User-Agent": "calculadora-distancias-isaac-oliver/1.0"
}

CODIGOS_PAISES = {
    "argentina": "ar",
    "bolivia": "bo",
    "brasil": "br",
    "brazil": "br",
    "chile": "cl",
    "colombia": "co",
    "costa rica": "cr",
    "cuba": "cu",
    "ecuador": "ec",
    "el salvador": "sv",
    "espana": "es",
    "estados unidos": "us",
    "ee uu": "us",
    "usa": "us",
    "guatemala": "gt",
    "honduras": "hn",
    "japon": "jp",
    "mexico": "mx",
    "nicaragua": "ni",
    "panama": "pa",
    "paraguay": "py",
    "peru": "pe",
    "puerto rico": "pr",
    "reino unido": "gb",
    "republica dominicana": "do",
    "rusia": "ru",
    "uruguay": "uy",
    "venezuela": "ve",
    "alemania": "de",
    "francia": "fr",
    "italia": "it",
    "portugal": "pt",
    "marruecos": "ma",
    "india": "in",
    "china": "cn",
    "corea del sur": "kr",
    "corea del norte": "kp",
    "canada": "ca",
    "australia": "au",
}

ESTADOS_USA = {
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado",
    "connecticut", "delaware", "florida", "georgia", "hawaii", "idaho",
    "illinois", "indiana", "iowa", "kansas", "kentucky", "luisiana",
    "maine", "maryland", "massachusetts", "michigan", "minnesota",
    "mississippi", "misuri", "montana", "nebraska", "nevada",
    "nuevo hampshire", "nueva jersey", "nuevo mexico", "nueva york",
    "carolina del norte", "carolina del sur", "dakota del norte",
    "dakota del sur", "ohio", "oklahoma", "oregon", "pensilvania",
    "rhode island", "tennessee", "texas", "utah", "vermont",
    "virginia", "virginia occidental", "washington",
    "virginia del oeste", "wisconsin", "wyoming",
    "district of columbia", "distrito de columbia",
}


def _normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return " ".join(texto.casefold().strip().split())


def _codigo_pais(pais):
    pais_normalizado = _normalizar_texto(pais)
    if len(pais_normalizado) == 2:
        return pais_normalizado
    return CODIGOS_PAISES.get(pais_normalizado)


def dividir_ciudad_y_pais(texto):
    """Extrae ciudad y país de formatos con o sin coma, incluidos estados de EE. UU."""
    texto_normalizado = _normalizar_texto(texto).rstrip(" .")
    pais_encontrado = None
    lugar = texto_normalizado

    nombres_paises = sorted(
        (nombre for nombre in CODIGOS_PAISES if len(nombre) > 2),
        key=len,
        reverse=True,
    )
    for nombre_pais in nombres_paises:
        if texto_normalizado.endswith(" " + nombre_pais):
            pais_encontrado = nombre_pais
            lugar = texto_normalizado[: -len(nombre_pais)].rstrip(" ,")
            break

    if pais_encontrado is None:
        partes = [parte.strip() for parte in texto_normalizado.rsplit(",", 1)]
        if len(partes) == 2 and partes[1] in ESTADOS_USA:
            lugar = partes[0]
            pais_encontrado = "estados unidos"

    if pais_encontrado is None:
        partes = [parte.strip() for parte in texto_normalizado.rsplit(",", 1)]
        if len(partes) == 2 and partes[0] and partes[1]:
            lugar = partes[0]
            pais_encontrado = partes[1]

    if pais_encontrado is None:
        return None

    partes_lugar = [parte.strip() for parte in lugar.split(",") if parte.strip()]
    ciudad = partes_lugar[0] if partes_lugar else lugar.strip()

    codigo_pais = _codigo_pais(pais_encontrado)
    if codigo_pais == "us" and "," not in lugar:
        for estado in sorted(ESTADOS_USA, key=len, reverse=True):
            if ciudad.endswith(" " + estado):
                ciudad = ciudad[: -len(estado)].rstrip()
                break

    if not ciudad or not pais_encontrado:
        return None
    return ciudad, pais_encontrado


def pais_coincide(resultado, pais):
    """Comprueba que el resultado pertenezca al país solicitado."""
    direccion = resultado.get("address")
    if not isinstance(direccion, dict):
        return False

    codigo_esperado = _codigo_pais(pais)
    codigo_resultado = _normalizar_texto(direccion.get("country_code", ""))
    if codigo_esperado and codigo_resultado:
        return codigo_esperado == codigo_resultado

    nombre_esperado = _normalizar_texto(pais)
    nombre_resultado = _normalizar_texto(direccion.get("country", ""))
    return bool(
        nombre_resultado
        and (
            nombre_esperado == nombre_resultado
            or nombre_esperado in nombre_resultado
            or nombre_resultado in nombre_esperado
        )
    )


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
    consultas = [
        {
            "city": ciudad,
            "country": pais,
            "format": "jsonv2",
            "limit": 10,
            "addressdetails": 1,
            "accept-language": "es",
        },
        {
            "q": f"{ciudad}, {pais}",
            "format": "jsonv2",
            "limit": 10,
            "addressdetails": 1,
            "accept-language": "es",
        },
    ]

    codigo_pais = _codigo_pais(pais)
    if codigo_pais:
        consultas.append({
            "q": f"{ciudad}, {pais}",
            "countrycodes": codigo_pais,
            "format": "jsonv2",
            "limit": 10,
            "addressdetails": 1,
            "accept-language": "es",
        })

    for parametros in consultas:
        try:
            respuesta = requests.get(
                URL_GEOCODIFICACION,
                params=parametros,
                headers=ENCABEZADOS_GEOCODIFICACION,
                timeout=10,
            )
            respuesta.raise_for_status()
            resultados = respuesta.json()
        except (requests.exceptions.RequestException, ValueError) as error:
            print(f"No se pudieron consultar las coordenadas de {ciudad}: {error}")
            continue

        if not isinstance(resultados, list):
            continue

        coincidentes = [
            resultado
            for resultado in resultados
            if isinstance(resultado, dict)
            and pais_coincide(resultado, pais)
        ]
        if coincidentes:
            return coincidentes

    print(f"No se encontró la ciudad «{ciudad}» en «{pais}».")
    return None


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
