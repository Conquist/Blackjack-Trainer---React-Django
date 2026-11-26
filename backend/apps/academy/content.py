"""Contenido de la academia: 6 niveles y 15 lecciones, tal como aparecen en docs/maqueta/.

Lo carga `python manage.py seed_academy` (idempotente). Para cambiar una lección, edítala aquí y
vuelve a ejecutar el comando. `illustration` es una clave que el frontend traduce a un componente
(frontend/src/components/academy/illustrations.tsx). `quiz` es un test opcional que se corrige en
el navegador: `options` y `answer` son enteros y el frontend les pone el signo.
"""

HILO_QUIZ = {
    "question": "¿Cuál es el Running Count?",
    "cards": ["K", "4", "7", "2", "A", "5"],
    "options": [-1, 0, 1, 2],
    "answer": 1,
    "explanation_ok": "Bien: K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1 = +1.",
    "explanation_ko": "Casi. Repasa: K y A restan, 4, 2 y 5 suman, el 7 no cuenta.",
}

LEVELS = [
    {
        "slug": "reglas-del-juego",
        "title": "Reglas del juego",
        "lessons": [
            {
                "slug": "el-objetivo",
                "title": "El objetivo",
                "reading_minutes": 3,
                "illustration": "objective-hands",
                "body": [
                    "Ganas a la banca si terminas más cerca de 21 que ella sin pasarte. Si superas 21, "
                    "pierdes al momento, aunque la banca también se pase después.",
                    "Un As y una carta de valor 10 en las dos primeras cartas es un blackjack, y se paga 3 a 2.",
                ],
            },
            {
                "slug": "el-valor-de-las-cartas",
                "title": "El valor de las cartas",
                "reading_minutes": 3,
                "illustration": "card-values",
                "body": [
                    "Del 2 al 9 valen lo que marcan. El 10, la J, la Q y la K valen 10. El As vale 1 u 11, "
                    "lo que más te convenga.",
                    "Una mano con un As que cuenta como 11 se llama blanda (soft): puedes pedir otra carta "
                    "sin riesgo de pasarte.",
                ],
            },
            {
                "slug": "como-juega-la-banca",
                "title": "Cómo juega la banca",
                "reading_minutes": 4,
                "illustration": "dealer-flow",
                "body": [
                    "La banca no decide: sigue una regla fija. Pide carta con 16 o menos y se planta con 17 o más.",
                    "En esta plataforma, por defecto, la banca también se planta con soft 17 (regla S17). "
                    "Puedes cambiarlo en las reglas de la mesa.",
                ],
            },
        ],
    },
    {
        "slug": "estrategia-basica",
        "title": "Estrategia básica",
        "lessons": [
            {
                "slug": "que-es-la-estrategia-basica",
                "title": "Qué es la estrategia básica",
                "reading_minutes": 5,
                "illustration": "strategy-grid",
                "body": [
                    "Para cada combinación de tu mano y la carta visible de la banca hay una jugada que pierde "
                    "menos a largo plazo. Esa tabla es la estrategia básica.",
                    "No hay que intuir nada: se memoriza por bloques. Empieza por las manos duras de 12 a 16, "
                    "que es donde más se falla.",
                ],
            },
            {
                "slug": "doblar-y-dividir",
                "title": "Doblar y dividir",
                "reading_minutes": 5,
                "illustration": "double-split",
                "body": [
                    "Doblar es duplicar la apuesta a cambio de recibir una sola carta más. Con 11 contra "
                    "cualquier carta de la banca, casi siempre conviene.",
                    "Dividir separa una pareja en dos manos. Ases y ochos se dividen siempre; dieces y cincos, nunca.",
                ],
            },
            {
                "slug": "rendirse",
                "title": "Rendirse",
                "reading_minutes": 3,
                "illustration": "surrender",
                "body": [
                    "Algunas mesas permiten rendirse: abandonas la mano y recuperas la mitad de la apuesta.",
                    "Úsalo solo en las peores situaciones, como 16 duro contra un 10 de la banca.",
                ],
            },
        ],
    },
    {
        "slug": "gestion-del-saldo",
        "title": "Gestión del saldo",
        "lessons": [
            {
                "slug": "la-unidad-de-apuesta",
                "title": "La unidad de apuesta",
                "reading_minutes": 4,
                "illustration": "bet-unit",
                "body": [
                    "Divide tu saldo en unidades. Una unidad del 1 % del saldo te permite aguantar las rachas "
                    "malas sin quedarte a cero.",
                    "Con 1.000 fichas, la unidad sería de 10 fichas.",
                ],
            },
            {
                "slug": "la-ventaja-de-la-casa",
                "title": "La ventaja de la casa",
                "reading_minutes": 4,
                "illustration": "house-edge",
                "body": [
                    "Jugando a ciegas, la casa gana alrededor del 2 % de lo apostado. Con estrategia básica y "
                    "buenas reglas, baja a menos del 0,5 %.",
                    "Contando cartas y subiendo la apuesta cuando el conteo es alto, la ventaja puede pasar a tu lado.",
                ],
            },
        ],
    },
    {
        "slug": "conteo-hi-lo",
        "title": "Conteo Hi-Lo",
        "lessons": [
            {
                "slug": "por-que-funciona-contar",
                "title": "Por qué funciona contar",
                "reading_minutes": 4,
                "illustration": "rich-shoe",
                "body": [
                    "Cuando quedan muchas cartas altas en el sabot hay más blackjacks y la banca se pasa más. "
                    "Esas situaciones te favorecen.",
                    "Contar no es memorizar cartas: es llevar un número que resume si lo que queda es bueno o "
                    "malo para ti.",
                ],
            },
            {
                "slug": "los-valores-hi-lo",
                "title": "Los valores Hi-Lo",
                "reading_minutes": 8,
                "illustration": "hilo-values",
                "quiz": HILO_QUIZ,
                "body": [
                    "El Hi-Lo asigna un valor a cada carta que ves salir. Sumando esos valores obtienes el "
                    "Running Count: cuanto más alto, más cartas altas quedan.",
                    "Una baraja completa suma 0. Si cuentas un mazo entero y no terminas en 0, te has "
                    "equivocado en algún sitio.",
                ],
            },
            {
                "slug": "el-running-count-en-la-practica",
                "title": "El Running Count en la práctica",
                "reading_minutes": 6,
                "illustration": "running-tally",
                "body": [
                    "Ve sumando carta a carta. No hace falta recordar las cartas, solo el total.",
                    "Un truco: las cartas se anulan por parejas. Un 5 y una K juntos suman 0 y puedes "
                    "ignorarlas a la vez.",
                ],
            },
        ],
    },
    {
        "slug": "true-count-y-apuestas",
        "title": "True Count y apuestas",
        "lessons": [
            {
                "slug": "del-running-al-true-count",
                "title": "Del Running al True Count",
                "reading_minutes": 6,
                "illustration": "true-count",
                "body": [
                    "Un +6 no significa lo mismo con 1 baraja por jugar que con 5. Para comparar, divide el "
                    "Running Count entre las barajas que quedan.",
                    "Calcula las barajas restantes mirando la bandeja de descartes.",
                ],
            },
            {
                "slug": "la-rampa-de-apuestas",
                "title": "La rampa de apuestas",
                "reading_minutes": 5,
                "illustration": "bet-ramp",
                "body": [
                    "Apuesta el mínimo cuando el True Count es bajo y sube a medida que crece. Así apuestas más "
                    "justo cuando tienes ventaja.",
                    "Una rampa sencilla para empezar:",
                ],
            },
        ],
    },
    {
        "slug": "desviaciones",
        "title": "Desviaciones",
        "lessons": [
            {
                "slug": "el-seguro-con-tc-3",
                "title": "El seguro con TC +3",
                "reading_minutes": 4,
                "illustration": "insurance-tc3",
                "body": [
                    "Cuando la banca muestra un As te ofrece un seguro. Con estrategia básica nunca se toma.",
                    "Pero con un True Count de +3 o más quedan tantas cartas de 10 que el seguro pasa a ser rentable.",
                ],
            },
            {
                "slug": "16-contra-10",
                "title": "16 contra 10",
                "reading_minutes": 4,
                "illustration": "sixteen-vs-ten",
                "body": [
                    "Con estrategia básica, 16 contra 10 se pide (o se rinde si se puede).",
                    "Con True Count de 0 o más, plantarse pasa a ser la mejor jugada: hay más cartas altas que "
                    "te harían pasarte.",
                ],
            },
        ],
    },
]
