"""
Esquema Visual de Flujo

[Inicio]
<<<<<<< HEAD



=======
   |
   |
[Declaracion de variables y constantes,  por ejemplo (Km, millas, hectareas)]
   |
   |
[Lectura de informacion o datos: Nombre. Area Terrestre, Area maritima, frontera y la costa]   
   |
   |
[son todos los valores mayores a 0?  > (no) [mostrar errores y volver a leerlos]]
   |
   |
   si
   |
![alt text](pseudocodigo.jpeg)
>>>>>>> 59165f740f1443de15ba5c0574247b670e0d18b7


Pseudocodigo v2.

INICIO
    Abrir interfaz Tkinter y cargar la caché (y alias de países)

    Pedimos pais de  origen y destino

    SI la informacion esta mal ingresada o están vacíos o mal escritos ENTONCES
        Mostrar error y volvera a pedir datos
    FIN SI

    SI origen y destino ya están en el caché ENTONCES
        Leer coordenadas y zona horaria desde el caché
    SINO
        Buscar en la API externa
        SI no se encuentra o no coincide el país o ciudad ENTONCES
            Mostrar "Error: Ciudad no encontrada" y volvera a pedir datos
        SINO
            Guardaran datos en el caché
        FIN SI
    FIN SI

    Crear objetos Ciudad (origen y destino)
    Calcular distancia, tiempo de viaje y diferencia horaria
    Mostrar resultados en pantalla
FIN