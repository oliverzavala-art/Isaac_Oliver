# inportando módulos y bibliotecas necesarias para la aplicación
import json
import queue
import threading
import tkinter as tk
from builtins import isinstance
from pathlib import Path
from tkinter import messagebox
# es te codigo de api nos permite interactuar con servicios web 
# para obtener información de ubicaciones y zonas horarias.
from api import (
    dividir_ciudad_y_pais,
    obtener_ubicacion,
    obtener_zona_horaria,
    pais_coincide,
)
# Importando módulos y clases que nos ayudaran  en la aplicacion.
from ciudad import Ciudad
from calculadora_de_distancias import (
    calcular_distancia,
    convertir_horas_a_horas_y_minutos,
    obtener_distancias_y_tiempos,
)


RUTA_CACHE = Path(__file__).resolve().parent / "data" / "coordenadas_cache.json"

#Este código define funciones para cargar y guardar un caché de coordenadas de ciudades en un archivo JSON, así como para obtener coordenadas con caché y calcular distancias entre ciudades usando una interfaz gráfica de usuario (GUI) con Tkinter.
#GUI es un entorno visual que permite interactuar con una computadora o dispositivo electrónico mediante elementos gráficos.
#Tkinter. es una aplicación visual creada en Python usando su biblioteca estándar Tkinter para interactuar mediante ventanas, botones, menús y cuadros de texto en lugar de escribir comandos en una consola
def cargar_cache():
    if not RUTA_CACHE.exists():
        return {}

    try:
        with RUTA_CACHE.open("r", encoding="utf-8") as archivo:
            cache = json.load(archivo)
    except json.JSONDecodeError as error:
        raise ValueError("El archivo del caché no contiene JSON válido.") from error

    if not isinstance(cache, dict):
        raise ValueError("El contenido del caché debe ser un objeto JSON.")

    cache_valido = {}
    for clave, coordenadas in cache.items():
        if not isinstance(clave, str):
            continue
        if not isinstance(coordenadas, (list, tuple)) or len(coordenadas) != 2:
            continue
        try:
            latitud, longitud = map(float, coordenadas)
            Ciudad("Ciudad temporal", latitud, longitud)
        except (TypeError, ValueError):
            continue
        cache_valido[clave] = [latitud, longitud]

    return cache_valido

#Este código define una función para guardar un diccionario de caché en un archivo JSON, creando automáticamente la carpeta necesaria si no existe.
def guardar_cache(cache):
    RUTA_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with RUTA_CACHE.open("w", encoding="utf-8") as archivo:
        json.dump(cache, archivo, ensure_ascii=False, indent=4)

#En esta parte del codigo, se define una función para obtener las coordenadas de una ciudad utilizando un caché local. Si las coordenadas 
#ya están en el caché, se devuelven directamente; de lo contrario, se consultan a través de la API y se guardan en el caché para futuras consultas.
def clase_ciudad(ciudad):
    return ciudad.strip().casefold()


def normalizar_texto(texto):
    import unicodedata

    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return " ".join(texto.casefold().split())

# esta funcion sirve para validar si la información proporcionada es correcta.
# Devuelve las coordenadas de la ciudad si la información es válida, o None si no lo es.
def validar_ciudad_y_pais(ciudad):
    ubicacion = dividir_ciudad_y_pais(ciudad)
    if ubicacion is None:
        return None

    nombre_ciudad, nombre_pais = ubicacion
    ciudad_normalizada = normalizar_texto(nombre_ciudad)
    resultados = obtener_ubicacion(nombre_ciudad, nombre_pais)

    if not resultados:
        return None

    for resultado in resultados:
        if not pais_coincide(resultado, nombre_pais):
            continue
        direccion = resultado.get("address") or {}
        if not isinstance(direccion, dict):
            continue
        nombre_resultado = normalizar_texto(
            direccion.get("city")
            or direccion.get("town")
            or direccion.get("village")
            or direccion.get("municipality")
            or resultado.get("name", "")
        )
        if nombre_resultado == ciudad_normalizada:
            try:
                return float(resultado["lat"]), float(resultado["lon"])
            except (KeyError, TypeError, ValueError):
                return None

    return None

# Esta función obtiene las coordenadas de una ciudad utilizando caché si está disponible.
# Si no hay caché, llama a la función de validación para obtener las coordenadas.
def obtener_coordenadas_con_cache(ciudad, cache):
    clave = clase_ciudad(ciudad)
    coordenadas_cache = cache.get(clave)
    if (
        isinstance(coordenadas_cache, (list, tuple))
        and len(coordenadas_cache) == 2
    ):
        try:
            latitud, longitud = map(float, coordenadas_cache)
        except (TypeError, ValueError):
            pass
        else:
            if -90.0 <= latitud <= 90.0 and -180.0 <= longitud <= 180.0:
                return latitud, longitud

    coordenadas = validar_ciudad_y_pais(ciudad)
    if coordenadas is not None:
        cache[clave] = list(coordenadas)
        guardar_cache(cache)

    return coordenadas


def consultar_zona_horaria(coordenadas):
    try:
        return obtener_zona_horaria(*coordenadas), None
    except RuntimeError as error:
        return None, str(error)

# Esta función calcula la distancia entre dos ciudades ingresadas por el usuario en la interfaz gráfica.
# 1. Valida las entradas y obtiene las coordenadas de las ciudades usando caché si está disponible.
# 2. Calcula la distancia y el tiempo estimado de viaje según el medio seleccionado.
# 3. Muestra los resultados en la interfaz.
def calcular():
    origen = entrada_origen.get().strip()
    destinos = [
        destino.strip()
        for destino in entrada_destino.get().split(";")
        if destino.strip()
    ]

    if not origen or not destinos:
        messagebox.showwarning(
            "Aviso",
            "Escribe la ciudad de origen y al menos un destino.",
        )
        return

    ciudades = [origen] + destinos
    if any(
        not any(caracter.isalpha() for caracter in ciudad)
        for ciudad in ciudades
    ):
        messagebox.showwarning(
            "Aviso",
            "Escribe solo el nombre de la ciudad y el país, sin usar números.",
        )
        return

    if any(dividir_ciudad_y_pais(ciudad) is None for ciudad in ciudades):
        messagebox.showwarning(
            "Formato",
            "Escribe cada ubicación como «Ciudad, País»; puedes incluir "
            "estado o región antes del país.",
        )
        return

    boton_calcular.config(state=tk.DISABLED)
    lbl_resultado.config(text="Calculando...")
#Aqui def trabajo es una funcion anidada, que la funcion proincipal es calcular, y se ejecuta en un hilo separado para no bloquear 
# la interfaz gráfica mientras se realizan las operaciones de obtención de coordenadas y cálculo de distancias.
# Es por eso que se utiliza threading.Thread para ejecutar la función trabajo en segundo plano, y luego se revisa el resultado periódicamente con ventana.after.
#Threading threads permite ejecutar múltiples operaciones al mismo tiempo en un programa, lo que es útil para mantener la interfaz de usuario receptiva mientras se realizan tareas que pueden tardar en completarse.

    def trabajo():
        try:
            coord_origen = obtener_coordenadas_con_cache(origen, cache)
            coordenadas_destinos = [
                (
                    destino,
                    obtener_coordenadas_con_cache(destino, cache),
                )
                for destino in destinos
            ]

            destinos_no_encontrados = [
                destino
                for destino, coordenadas in coordenadas_destinos
                if coordenadas is None
            ]
            if coord_origen is None or destinos_no_encontrados:
                resultado = (
                    "no_encontrada",
                    ([origen] if coord_origen is None else [])
                    + destinos_no_encontrados,
                )
            else:
                ciudad_origen = Ciudad(origen, *coord_origen)
                zona_origen, error_zona_origen = consultar_zona_horaria(
                    coord_origen
                )
                resultados_destinos = []
                for destino, coordenadas in coordenadas_destinos:
                    ciudad_destino = Ciudad(destino, *coordenadas)
                    distancia_km = calcular_distancia(
                        ciudad_origen.coordenadas,
                        ciudad_destino.coordenadas,
                    )
                    resultados_destinos.append(
                        {
                            "ciudad": ciudad_destino,
                            "distancia_km": distancia_km,
                            "distancias_y_tiempos": obtener_distancias_y_tiempos(
                                distancia_km
                            ),
                            "zona_horaria": consultar_zona_horaria(coordenadas),
                        }
                    )
                resultado = (
                    "ok",
                    {
                        "ciudad_origen": ciudad_origen,
                        "zona_origen": zona_origen,
                        "error_zona_origen": error_zona_origen,
                        "destinos": resultados_destinos,
                    },
                )
                # except captura errores y los almacena en la variable resultado.
                # Esto permite que la interfaz de usuario siga respondiendo mientras se realiza el cálculo en segundo plano.
        except (OSError, RuntimeError, ValueError, TypeError) as error:
            resultado = ("error", str(error))
#este bloque de código se encarga de colocar el resultado en la cola para que la interfaz de usuario pueda revisarlo.
        cola_resultados.put(resultado)

    threading.Thread(target=trabajo, daemon=True).start()
    ventana.after(100, revisar_resultado)

#
def revisar_resultado():
    try:
        estado, resultado = cola_resultados.get_nowait()
    except queue.Empty:
        ventana.after(100, revisar_resultado)
        return

    boton_calcular.config(state=tk.NORMAL)

    if estado == "no_encontrada":
        mensaje = (
            "No se encontraron estas ciudades: "
            + ", ".join(resultado)
            + ".\nEscribe correctamente el nombre de la ciudad y el país."
        )
        lbl_resultado.config(
            text=mensaje
        )
        messagebox.showwarning("Ubicación no encontrada", mensaje)
    elif estado == "error":
        lbl_resultado.config(text="No se pudo completar el cálculo.")
        messagebox.showerror("Error", str(resultado))
    else:
        def formatear(kilometros):
            if unidad.get() == "millas":
                return f"{kilometros / 1.609344:.2f} millas"
            return f"{kilometros:.2f} km"

        ciudad_origen = resultado["ciudad_origen"]
        zona_origen = resultado["zona_origen"]
        medio_seleccionado = medio.get()
        lineas = [
            (
                f"Origen - {ciudad_origen.nombre} (latitud, longitud): "
                f"{ciudad_origen.latitud:.6f}, {ciudad_origen.longitud:.6f}"
            ),
        ]
        # Aquí se comienza a construir la lista de líneas que se mostrarán en la interfaz de usuario.
        if zona_origen is None:
            lineas.append(
                "Zona horaria del origen no disponible: "
                f"{resultado['error_zona_origen']}"
            )
        else:
            nombre_zona_origen, desfase_origen = zona_origen
            lineas.append(f"Zona horaria del origen: {nombre_zona_origen}")
        for indice, destino in enumerate(resultado["destinos"], start=1):
            ciudad_destino = destino["ciudad"]
            distancias_y_tiempos = destino["distancias_y_tiempos"]
            zona_destino, error_zona_destino = destino["zona_horaria"]
            lineas.extend(
                [
                    "",
                    (
                        f"Destino {indice} - {ciudad_destino.nombre} "
                        f"(latitud, longitud): "
                        f"{ciudad_destino.latitud:.6f}, "
                        f"{ciudad_destino.longitud:.6f}"
                    ),
                ]
            )
            # Aquí se agregan las líneas correspondientes a la zona horaria del destino y la diferencia horaria.
            if zona_destino is None:
                lineas.append(
                    "Zona horaria no disponible: "
                    f"{error_zona_destino}"
                )
            else:
                nombre_zona_destino, desfase_destino = zona_destino
                lineas.append(f"Zona horaria: {nombre_zona_destino}")
            if zona_origen is None or zona_destino is None:
                lineas.append(
                    "Diferencia horaria no disponible porque no se "
                    "pudieron consultar ambas zonas."
                )
            else:
                diferencia = desfase_destino - desfase_origen
                lineas.append(
                    "Diferencia horaria respecto al origen: "
                    f"{formatear_diferencia_horaria(diferencia)}"
                )  
    # Aquí se agregan las líneas correspondientes a las distancias y tiempos de viaje según el medio seleccionado.
            if medio_seleccionado == "recta":
                lineas.append(
                    "Distancia en línea recta: "
                    f"{formatear(destino['distancia_km'])}"
                )
            else:
                if medio_seleccionado in ("avion", "ambos"):
                    avion = distancias_y_tiempos["avion"]
                    lineas.append(
                        "Avión: "
                        f"{formatear(avion['distancia_km'])} | "
                        f"{convertir_horas_a_horas_y_minutos(avion['tiempo_horas'])}"
                    )
                if medio_seleccionado in ("carro", "ambos"):
                    carro = distancias_y_tiempos["carro"]
                    lineas.append(
                        "Carro: "
                        f"{formatear(carro['distancia_km'])} | "
                        f"{convertir_horas_a_horas_y_minutos(carro['tiempo_horas'])}"
                    )
        lbl_resultado.config(text="\n".join(lineas))


def formatear_diferencia_horaria(diferencia_segundos):
    minutos_totales = abs(diferencia_segundos) // 60
    horas, minutos = divmod(minutos_totales, 60)
    if diferencia_segundos > 0:
        direccion = "adelantado"
        signo = "+"
    elif diferencia_segundos < 0:
        direccion = "atrasado"
        signo = "-"
    else:
        return "misma hora"
    return f"{signo}{horas} h {minutos:02d} min ({direccion})"

# Esta función limpia los campos de entrada y el resultado, y restablece las opciones a sus valores predeterminados.
def limpiar():
    entrada_origen.delete(0, tk.END)
    entrada_destino.delete(0, tk.END)
    unidad.set("km")
    medio.set("ambos")
    lbl_resultado.config(text="")
    boton_calcular.config(state=tk.NORMAL)
    entrada_origen.focus()

# Aquí se crea la ventana principal de la aplicación y se configuran sus propiedades básicas.
ventana = tk.Tk()
ventana.title("Calculadora de Distancias")
ventana.geometry("520x620")

try:
    cache = cargar_cache()
except (OSError, json.JSONDecodeError, ValueError) as error:
    cache = {}
    messagebox.showwarning(
        "Caché",
        f"No se pudo cargar el caché; se iniciará uno nuevo.\n{error}",
    )

cola_resultados = queue.Queue()
# Aquí se crea el menú principal de la aplicación y se agregan las opciones correspondientes.
menu_principal = tk.Menu(ventana)
ventana.config(menu=menu_principal)

menu_archivo = tk.Menu(menu_principal, tearoff=False)
menu_principal.add_cascade(label="Menú", menu=menu_archivo)

# Aquí se crean los marcos para la pantalla de bienvenida y la calculadora.
marco_bienvenida = tk.Frame(ventana)
marco_calculadora = tk.Frame(ventana)


def mostrar_bienvenida():
    marco_calculadora.pack_forget()
    marco_bienvenida.pack(expand=True, fill="both")


def mostrar_calculadora():
    marco_bienvenida.pack_forget()
    marco_calculadora.pack(expand=True, fill="both")

menu_archivo.add_command(label="Bienvenida", command=mostrar_bienvenida)
menu_archivo.add_command(label="Calculadora", command=mostrar_calculadora)
menu_archivo.add_separator()
menu_archivo.add_command(label="Salir", command=ventana.destroy)

tk.Label(
    marco_bienvenida,
    text="Bienvenido a la Calculadora de Distancias",
    font=("Arial", 16, "bold"),
).pack(pady=(100, 15))
tk.Label(
    marco_bienvenida,
    text="Calcula distancias entre dos ciudades.",
    font=("Arial", 11),
).pack(pady=(0, 25))
tk.Button(
    marco_bienvenida,
    text="Iniciar",
    width=15,
    command=mostrar_calculadora,
).pack()

tk.Label(marco_calculadora, text="Ciudad de origen (con país):").pack(pady=(15, 2))
entrada_origen = tk.Entry(marco_calculadora, width=38)
entrada_origen.pack()
# Aquí se crean los campos de entrada para la ciudad de origen y los destinos.
tk.Label(
    marco_calculadora,
    text="Destinos (con país; separados por punto y coma):",
    # Aquí se define el texto que se mostrará en la etiqueta de los destinos , 
    #  incluyendo la instrucción de separar los destinos por punto y coma.
).pack(pady=(10, 2))
entrada_destino = tk.Entry(marco_calculadora, width=38)
entrada_destino.pack()

unidad = tk.StringVar(value="km")
tk.Radiobutton(
    marco_calculadora, text="Kilómetros", variable=unidad, value="km"
).pack(pady=(10, 0))
tk.Radiobutton(
    marco_calculadora, text="Millas", variable=unidad, value="millas"
).pack()

medio = tk.StringVar(value="ambos")
tk.Label(marco_calculadora, text="Tipo de resultado:").pack(pady=(8, 0))
tk.Radiobutton(
    marco_calculadora, text="Línea recta", variable=medio, value="recta"
).pack()
tk.Radiobutton(
    marco_calculadora, text="Avión", variable=medio, value="avion"
).pack()
tk.Radiobutton(
    marco_calculadora, text="Carro", variable=medio, value="carro"
).pack()
tk.Radiobutton(
    marco_calculadora, text="Ambos", variable=medio, value="ambos"
).pack()

lbl_resultado = tk.Label(
    marco_calculadora,
    text="",
    font=("Arial", 10, "bold"),
    justify=tk.LEFT,
    wraplength=480,
)
lbl_resultado.pack(padx=10, pady=5)

boton_calcular = tk.Button(
    marco_calculadora,
    text="Calcular",
    command=calcular,
)
boton_calcular.pack(pady=(10, 5))

marco_botones = tk.Frame(marco_calculadora)
marco_botones.pack(pady=(0, 15))

boton_limpiar = tk.Button(
    marco_botones,
    text="Limpiar",
    command=limpiar,
)
boton_limpiar.pack(side=tk.LEFT, padx=5)

boton_salir = tk.Button(
    marco_botones,
    text="Salir",
    command=ventana.destroy,
)
boton_salir.pack(side=tk.LEFT, padx=5)

mostrar_bienvenida()

ventana.mainloop()