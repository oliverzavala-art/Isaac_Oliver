import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from api import obtener_ubicacion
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

    with RUTA_CACHE.open("r", encoding="utf-8") as archivo:
        cache = json.load(archivo)

    if not isinstance(cache, dict):
        raise ValueError("El contenido del caché debe ser un objeto JSON.")

    return cache

#Este código define una función para guardar un diccionario de caché en un archivo JSON, creando automáticamente la carpeta necesaria si no existe.
def guardar_cache(cache):
    RUTA_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with RUTA_CACHE.open("w", encoding="utf-8") as archivo:
        json.dump(cache, archivo, ensure_ascii=False, indent=4)

#En esta parte del codigo, se define una función para obtener las coordenadas de una ciudad utilizando un caché local. Si las coordenadas 
#ya están en el caché, se devuelven directamente; de lo contrario, se consultan a través de la API y se guardan en el caché para futuras consultas.
def clave_ciudad(ciudad):
    return ciudad.strip().casefold()


def normalizar_texto(texto):
    import unicodedata

    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return " ".join(texto.casefold().split())


def validar_ciudad_y_pais(ciudad):
    partes = [parte.strip() for parte in ciudad.rsplit(",", 1)]
    if len(partes) != 2 or not partes[0] or not partes[1]:
        return None

    nombre_ciudad, nombre_pais = partes
    ciudad_normalizada = normalizar_texto(nombre_ciudad)
    pais_normalizado = normalizar_texto(nombre_pais)
    resultados = obtener_ubicacion(ciudad)

    if not resultados:
        return None

    for resultado in resultados:
        direccion = resultado.get("address", {})
        nombre_resultado = normalizar_texto(
            direccion.get("city")
            or direccion.get("town")
            or direccion.get("village")
            or direccion.get("municipality")
            or resultado.get("name", "")
        )
        pais_resultado = normalizar_texto(direccion.get("country", ""))

        if nombre_resultado == ciudad_normalizada and pais_resultado == pais_normalizado:
            try:
                return float(resultado["lat"]), float(resultado["lon"])
            except (KeyError, TypeError, ValueError):
                return None

    return None


#En este codigo la funcion es obtener las coordenadas de una ciudad utilizando un caché local. 
#Si las coordenadas ya están en el caché, se devuelven directamente; de lo contrario, 
#se consultan a través de la API y se guardan en el caché para futuras consultas.
def obtener_coordenadas_con_cache(ciudad, cache):
    clave = clave_ciudad(ciudad)
    coordenadas = validar_ciudad_y_pais(ciudad)
    if clave in cache:
        coordenadas_cache = cache[clave]
        if (
            isinstance(coordenadas_cache, (list, tuple))
            and len(coordenadas_cache) == 2
        ):
            if coordenadas is not None:
                return float(coordenadas_cache[0]), float(coordenadas_cache[1])

    if coordenadas is not None:
        cache[clave] = list(coordenadas)
        guardar_cache(cache)

    return coordenadas

# esta fubcion se encarga de calcular la distancia entre dos ciudades ingresadas por el usuario en la interfaz gráfica. 
# 1Valida las entradas, obtiene las coordenadas de las ciudades (usando caché si es posible), calcula la distancia y el tiempo estimado de viaje según el medio seleccionado (avión, carro o ambos), y finalmente muestra los resultados en la interfaz.
def calcular():
    origen = entrada_origen.get().strip()
    destino = entrada_destino.get().strip()

    if not origen or not destino:
        messagebox.showwarning("Aviso", "Escribe ambas ciudades.")
        return

    if not any(caracter.isalpha() for caracter in origen) or not any(
        caracter.isalpha() for caracter in destino
    ):
        messagebox.showwarning(
            "Aviso",
            "Escribe solo el nombre de la ciudad y el país, sin usar números.",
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
            coord_destino = obtener_coordenadas_con_cache(destino, cache)

            if coord_origen is None or coord_destino is None:
                resultado = ("no_encontrada", None)
            else:
                ciudad_origen = Ciudad(origen, *coord_origen)
                ciudad_destino = Ciudad(destino, *coord_destino)
                distancia_km = calcular_distancia(
                    ciudad_origen.coordenadas,
                    ciudad_destino.coordenadas,
                )
                resultado = (
                    "ok",
                    {
                        "ciudad_origen": ciudad_origen,
                        "ciudad_destino": ciudad_destino,
                        "distancia_km": distancia_km,
                        "distancias_y_tiempos": obtener_distancias_y_tiempos(
                            distancia_km
                        ),
                    },
                )
        except (OSError, ValueError, TypeError) as error:
            resultado = ("error", str(error))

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
        lbl_resultado.config(
            text="No se encontró una ciudad o falló la consulta."
        )
    elif estado == "error":
        lbl_resultado.config(text="No se pudo completar el cálculo.")
        messagebox.showerror("Error", str(resultado))
    else:
        def formatear(kilometros):
            if unidad.get() == "millas":
                return f"{kilometros / 1.609344:.2f} millas"
            return f"{kilometros:.2f} km"

        ciudad_origen = resultado["ciudad_origen"]
        ciudad_destino = resultado["ciudad_destino"]
        distancias_y_tiempos = resultado["distancias_y_tiempos"]
        medio_seleccionado = medio.get()
        lineas = [
            (
                f"Origen - {ciudad_origen.nombre} (latitud, longitud): "
                f"{ciudad_origen.latitud:.6f}, {ciudad_origen.longitud:.6f}"
            ),
            (
                f"Destino - {ciudad_destino.nombre} (latitud, longitud): "
                f"{ciudad_destino.latitud:.6f}, {ciudad_destino.longitud:.6f}"
            ),
        ]
        if medio_seleccionado == "recta":
            lineas.append(
                f"Distancia en línea recta: "
                f"{formatear(resultado['distancia_km'])}"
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


def limpiar():
    entrada_origen.delete(0, tk.END)
    entrada_destino.delete(0, tk.END)
    unidad.set("km")
    medio.set("ambos")
    lbl_resultado.config(text="")
    boton_calcular.config(state=tk.NORMAL)
    entrada_origen.focus()


class Ciudad:
    def __init__(self, nombre: str, latitud: float, longitud: float):
        if not nombre or not nombre.strip():
            raise ValueError("El nombre de la ciudad no puede estar vacío.")

        self.nombre = nombre.strip()
        self.latitud = float(latitud)
        self.longitud = float(longitud)

        if not (-90.0 <= self.latitud <= 90.0):
            raise ValueError("La latitud debe estar entre -90 y 90.")
        if not (-180.0 <= self.longitud <= 180.0):
            raise ValueError("La longitud debe estar entre -180 y 180.")

    @property
    def coordenadas(self) -> tuple[float, float]:
        return (self.latitud, self.longitud)

    def __str__(self) -> str:
        return f"{self.nombre} ({self.latitud:.6f}, {self.longitud:.6f})"


ventana = tk.Tk()
ventana.title("Calculadora de Distancias")
ventana.geometry("460x490")

try:
    cache = cargar_cache()
except (OSError, json.JSONDecodeError, ValueError) as error:
    cache = {}
    messagebox.showwarning(
        "Caché",
        f"No se pudo cargar el caché; se iniciará uno nuevo.\n{error}",
    )

cola_resultados = queue.Queue()

menu_principal = tk.Menu(ventana)
ventana.config(menu=menu_principal)

menu_archivo = tk.Menu(menu_principal, tearoff=False)
menu_principal.add_cascade(label="Menú", menu=menu_archivo)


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

tk.Label(marco_calculadora, text="Ciudad de destino (con país):").pack(pady=(10, 2))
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
