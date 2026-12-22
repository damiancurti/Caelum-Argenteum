// Generado por generate_travel_chart.py a partir del atlas y sus portales.
class CaelumChartData : Object
{
    const LINKS = 160;
    const AMBA_X = 680;
    const AMBA_Y = 373;
    const AMBA_RADIUS = 14;
    const AMBA_LEFT = 742;
    const AMBA_TOP = 284;
    const AMBA_RIGHT = 1036;
    const AMBA_BOTTOM = 538;
    const AMBA_LANE = 1045;
    static clearscope int Metropolitan(int sheet)
    {
        static const int values[] = {0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : 0;
    }
    static clearscope int LongitudeX(int sheet)
    {
        static const int values[] = {115, 176, 917, 901, 848, 940, 665, 652, 647, 635, 620, 605, 591, 559, 568, 541, 522, 534, 640, 662, 680, 688, 671, 718, 683, 668, 475, 489, 466, 238, 453, 446, 545, 562, 524, 515, 115, 176, 577, 238, 606, 629, 648, 667, 729, 769, 758, 744, 762, 111, 175, 239, 560, 538, 425, 437, 458, 492, 514, 966, 914, 488, 599, 857, 903, 966, 998, 851, 888, 925, 962, 997, 840, 874, 905, 938, 971, 1004, 130, 222};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : 0;
    }
    static clearscope int LatitudeY(int sheet)
    {
        static const int values[] = {291, 291, 485, 367, 379, 418, 395, 376, 404, 386, 404, 387, 360, 332, 303, 312, 298, 278, 331, 317, 303, 282, 271, 247, 238, 217, 337, 352, 362, 291, 344, 324, 134, 151, 145, 167, 343, 343, 132, 343, 180, 198, 211, 194, 230, 205, 216, 223, 192, 478, 478, 478, 535, 550, 511, 532, 718, 787, 788, 646, 645, 675, 787, 786, 804, 776, 803, 231, 243, 231, 243, 231, 133, 119, 132, 119, 132, 119, 631, 631};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : 0;
    }
    static clearscope String Title(int sheet)
    {
        static const String values[] = {"La mansión del Limbo", "Las cuatro aguas", "Barracas al Sud", "La ciudad al otro lado del puente", "Mercado de los patios", "Los varaderos de la vuelta", "Posta de las dos huellas", "El corral de las mangas", "Tambo de la cañada", "La pulpería del ombú", "Los caminos de la sal", "El molino de Ronnie", "Guardia del espinal", "El camino de las sierras", "Córdoba de los patios", "La quebrada del arroyo", "La cantera de Argento", "La capilla de la cuesta", "Las islas del Paraná", "El terraplén anegado", "Los ojos de agua de Caella", "Las cuchillas de los malezales", "El taller de las compuertas", "Los juncales del Iberá", "La capilla del albardón", "El cruce de las tres banderas", "Mendoza de las acequias", "El viñedo de los turnos", "El monte de las jarillas", "Las galerías del deshielo", "Las dos postas de arrieros", "El paso del cordón blanco", "El pueblo de la quebrada", "Los abanicos del desierto", "El espejo del salar", "El Tren del Cielo", "Las minas de la Pachamama", "El nivel de las vetas ciegas", "El anfiteatro de las Yungas", "La Salamanca de las dos bocas", "El quebrachal de las marcas", "La laguna de la media luna", "Los hornos del obraje", "Las pasarelas del bañado", "La picada de tierra colorada", "Los saltos de la bruma", "El yerbal de la sombra", "Los patios de piedra roja", "La barranca de la triple raíz", "El umbral de las costras", "La caldera de Zupay", "El tribunal de las brasas", "El cañadón del viento", "El telégrafo de la meseta", "El paraje del Nahuel Huapi", "Los mallines de la cordillera", "El llano de la turba", "Los canales de Tierra del Fuego", "El bosque de los castillos de viento", "Malvinas, la bahía de dos puntas", "Los ríos de piedra", "Los acantilados de la costa", "La travesía del Mar Argentino", "La bahía de los témpanos", "La grieta de las sombras azules", "El observatorio bajo la escarcha", "La boca bajo el hielo", "El talud de las sondas", "La fosa de las campanas", "La ciudad Caelith sumergida", "El jardín de las mareas cautivas", "Los astilleros de profundidad", "La escala de los dirigibles", "La ciudad Caelith en el aire", "Los huertos suspendidos", "El archivo de la Dispersión", "La dársena de la última nave", "El embarcadero del cielo nocturno", "La Luna, el cráter de El Mundo", "La Luna, el palacio de Selene"};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : "";
    }
    static clearscope String Region(int sheet)
    {
        static const String values[] = {"Limbo y mansión", "Alcantarillas", "Buenos Aires y Barracas", "Buenos Aires y Barracas", "Buenos Aires y Barracas", "Buenos Aires y Barracas", "Pampa bonaerense", "Pampa bonaerense", "Pampa bonaerense", "Pampa bonaerense", "Pampa bonaerense", "Pampa bonaerense", "Espinal y bosque de ñandubay", "Córdoba y sierras", "Córdoba y sierras", "Córdoba y sierras", "Córdoba y sierras", "Córdoba y sierras", "Delta, Litoral y esteros", "Delta, Litoral y esteros", "Termas de Entre Ríos", "Campos y malezales de Corrientes", "Delta, Litoral y esteros", "Delta, Litoral y esteros", "Delta, Litoral y esteros", "Delta, Litoral y esteros", "Cuyo y cordillera", "Cuyo y cordillera", "Cuyo y cordillera", "Cuyo y cordillera", "Cuyo y cordillera", "Cuyo y cordillera", "Quebradas y desierto del NOA", "Quebradas y desierto del NOA", "Puna y salares", "Tren del Cielo", "Minas de la Pachamama", "Minas de la Pachamama", "Yungas y selva de montaña", "Quebradas y desierto del NOA", "Chaco, monte y bañados", "Chaco, monte y bañados", "Chaco, monte y bañados", "Chaco, monte y bañados", "Selva misionera", "Selva misionera", "Selva misionera", "Selva misionera", "Selva misionera", "Infierno y dominios sobrenaturales", "Infierno y dominios sobrenaturales", "Infierno y dominios sobrenaturales", "Estepa patagónica", "Estepa patagónica", "Andes patagónicos y Nahuel Huapi", "Andes patagónicos y Nahuel Huapi", "Tundra austral", "Tierra del Fuego", "Tierra del Fuego", "Islas Malvinas", "Islas Malvinas", "Costa y Mar Argentino", "Costa y Mar Argentino", "Antártida y glaciares", "Antártida y glaciares", "Antártida y glaciares", "Antártida y glaciares", "Mar profundo", "Mar profundo", "Ciudad Caelith submarina", "Ciudad Caelith submarina", "Ciudad Caelith submarina", "Ciudad y rutas Caelith aéreas", "Ciudad y rutas Caelith aéreas", "Ciudad y rutas Caelith aéreas", "Ciudad y rutas Caelith aéreas", "Ciudad y rutas Caelith aéreas", "Ciudad y rutas Caelith aéreas", "Luna, cráter y mar basáltico", "Luna, palacio de Selene"};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : "";
    }
    static clearscope int Climate(int sheet)
    {
        static const int values[] = {-1, -1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 1, 1, 1, 5, 5, 5, 5, 5, 3, 3, 3, -1, 3, 3, 4, 4, 4, 4, -1, -1, 4, -1, 4, 4, 5, 5, 5, 5, 5, 5, 5, -1, -1, -1, 6, 6, 7, 7, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1};
        int i = sheet-1; return i >= 0 && i < 80 ? values[i] : -1;
    }
    static clearscope int FromSheet(int sheet)
    {
        static const int values[] = {3, 4, 4, 4, 5, 5, 6, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14, 15, 15, 15, 15, 16, 16, 17, 17, 17, 18, 18, 18, 19, 19, 20, 20, 21, 21, 22, 22, 23, 23, 24, 24, 25, 25, 26, 26, 27, 27, 28, 28, 29, 29, 30, 30, 31, 31, 32, 32, 33, 33, 34, 34, 35, 35, 36, 36, 37, 37, 38, 38, 39, 39, 40, 40, 41, 41, 42, 42, 43, 43, 44, 44, 45, 45, 46, 46, 47, 47, 48, 48, 49, 49, 50, 50, 51, 51, 52, 52, 53, 53, 54, 54, 55, 55, 56, 56, 57, 57, 58, 58, 59, 59, 60, 60, 61, 61, 62, 62, 63, 63, 64, 64, 65, 65, 66, 66, 67, 67, 68, 68, 69, 69, 70, 70, 71, 71, 72, 72, 73, 73, 74, 74, 75, 75, 76, 76, 77, 77, 78, 78, 79, 79, 80};
        int i = sheet; return i >= 0 && i < 160 ? values[i] : 0;
    }
    static clearscope int ToSheet(int sheet)
    {
        static const int values[] = {4, 3, 5, 6, 4, 6, 4, 5, 7, 6, 8, 7, 9, 8, 10, 9, 11, 10, 12, 11, 13, 12, 14, 13, 15, 14, 16, 17, 18, 15, 17, 15, 16, 18, 15, 17, 19, 18, 20, 19, 21, 20, 22, 21, 23, 22, 24, 23, 25, 24, 26, 25, 27, 26, 28, 27, 29, 28, 30, 29, 31, 30, 32, 31, 33, 32, 34, 33, 35, 34, 36, 35, 37, 36, 38, 37, 39, 38, 40, 39, 41, 40, 42, 41, 43, 42, 44, 43, 45, 44, 46, 45, 47, 46, 48, 47, 49, 48, 50, 49, 51, 50, 52, 51, 53, 52, 54, 53, 55, 54, 56, 55, 57, 56, 58, 57, 59, 58, 60, 59, 61, 60, 62, 61, 63, 62, 64, 63, 65, 64, 66, 65, 67, 66, 68, 67, 69, 68, 70, 69, 71, 70, 72, 71, 73, 72, 74, 73, 75, 74, 76, 75, 77, 76, 78, 77, 79, 78, 80, 79};
        int i = sheet; return i >= 0 && i < 160 ? values[i] : 0;
    }
    static clearscope int Entry(int sheet)
    {
        static const int values[] = {1, 2, 1, 3, 2, 1, 3, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 3, 3, 2, 1, 3, 2, 1, 4, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2};
        int i = sheet; return i >= 0 && i < 160 ? values[i] : 0;
    }
    static clearscope double Km(int sheet)
    {
        static const double values[] = {5.718, 5.718, 2.622, 3.055, 2.622, 4.782, 3.055, 4.782, 98.553, 98.553, 19.875, 19.875, 37.004, 37.004, 19.113, 19.113, 133.145, 133.145, 13.379, 13.379, 211.398, 211.398, 209.735, 209.735, 100.826, 100.826, 18.415, 27.049, 34.47, 18.415, 8.817, 27.049, 8.817, 7.426, 34.47, 7.426, 396.699, 396.699, 89.371, 89.371, 242.028, 242.028, 141.269, 141.269, 46.836, 46.836, 197.935, 197.935, 175.298, 175.298, 61.165, 61.165, 1133.662, 1133.662, 13.856, 13.856, 22.921, 22.921, 0.0, 0.0, 0.0, 0.0, 33.661, 33.661, 1118.641, 1118.641, 74.84, 74.84, 91.764, 91.764, 73.957, 73.957, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 30.312, 30.312, 147.898, 147.898, 92.936, 92.936, 372.672, 372.672, 234.882, 234.882, 50.747, 50.747, 156.275, 156.275, 207.95, 207.95, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 59.051, 59.051, 547.472, 547.472, 31.492, 31.492, 1152.014, 1152.014, 360.828, 360.828, 30.818, 30.818, 744.722, 744.722, 23.163, 23.163, 725.17, 725.17, 757.553, 757.553, 784.57, 784.57, 18.951, 18.951, 153.301, 153.301, 9.744, 9.744, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
        int i = sheet; return i >= 0 && i < 160 ? values[i] : 0;
    }
    static clearscope int Ship(int sheet)
    {
        static const int values[] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
        int i = sheet; return i >= 0 && i < 160 ? values[i] : 0;
    }
}
