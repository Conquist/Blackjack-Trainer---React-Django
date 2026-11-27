"""Contenido de la academia: 7 niveles y 29 lecciones.

Lo carga `python manage.py seed_academy` (idempotente: crea, actualiza y retira lo que ya no esté
aquí). Para cambiar una lección, edítala aquí y vuelve a ejecutar el comando.

- `body` es una lista de bloques: un texto es un párrafo y `{"type": "list", "items": [...]}` es una
  lista. Cada lección empieza con un párrafo.
- `illustration` es una clave que el frontend traduce a un componente
  (frontend/src/components/academy/illustrations.tsx).
- `quiz` es un test opcional que se corrige en el navegador: `options` y `answer` son enteros y el
  frontend les pone el signo.

La estrategia básica de la academia es la de 6 barajas, S17, blackjack 3:2, doblar con dos cartas
cualesquiera, doblar tras separar y rendición temprana (las reglas por defecto de apps/game/rules.py).
Es la tabla de Wizard of Odds para 4-8 barajas y S17 con su rendición temprana, y coincide con el motor
de la mesa (apps/game/engine/strategy.py).
"""


def bullet(*items):
    return {"type": "list", "items": list(items)}


HILO_QUIZ = {
    "question": "¿Cuál es el Running Count?",
    "cards": ["K", "4", "7", "2", "A", "5"],
    "options": [-1, 0, 1, 2],
    "answer": 1,
    "explanation_ok": "Bien: K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1 = +1.",
    "explanation_ko": "Casi. Repasa: K y A restan, 4, 2 y 5 suman, el 7 no cuenta.",
}

LEVELS = [
    # ------------------------------------------------------------------ 1
    {
        "slug": "reglas-del-juego",
        "title": "Reglas del juego",
        "lessons": [
            {
                "slug": "el-objetivo",
                "title": "El objetivo",
                "reading_minutes": 4,
                "illustration": "objective-hands",
                "body": [
                    "En el blackjack juegas contra la banca, no contra los demás jugadores de la mesa. Cada "
                    "jugador decide su mano por su cuenta y al final la compara solo con la de la banca.",
                    "Ganas si terminas más cerca de 21 que la banca sin pasarte. Si superas 21, pierdes en el "
                    "acto, aunque después la banca también se pase: por eso el jugador siempre arriesga primero, "
                    "y esa es la principal ventaja de la casa.",
                    "Hay cuatro formas de que acabe una mano:",
                    bullet(
                        "Ganas: tu total es mayor que el de la banca, o la banca se pasa y tú no. Cobras lo apostado (1 a 1).",
                        "Pierdes: te pasas de 21, o la banca termina más cerca de 21 que tú.",
                        "Empate: tú y la banca tenéis el mismo total. Recuperas tu apuesta, ni ganas ni pierdes.",
                        "Blackjack: un As y una carta de valor 10 en las dos primeras cartas. Se paga 3 a 2 y gana "
                        "a cualquier 21 hecho con tres cartas o más.",
                    ),
                    "Un blackjack solo cuenta como tal con las dos primeras cartas. Un As y un 10 que aparecen "
                    "después de separar una pareja valen 21, pero se pagan como una mano ganadora normal.",
                ],
            },
            {
                "slug": "el-valor-de-las-cartas",
                "title": "El valor de las cartas",
                "reading_minutes": 4,
                "illustration": "card-values",
                "body": [
                    "En el blackjack los palos no importan: solo cuenta el valor de cada carta. Tu mano vale la "
                    "suma de sus cartas.",
                    bullet(
                        "Del 2 al 9: valen lo que marcan.",
                        "10, J, Q y K: valen 10. Por eso hay tantas cartas de valor 10 (16 de cada 52).",
                        "As: vale 1 u 11, lo que más te convenga en cada momento.",
                    ),
                    "Una mano con un As que cuenta como 11 se llama blanda (soft). A + 6 es un 17 blando: puedes "
                    "pedir otra carta sin miedo, porque si te pasarías, el As pasa a valer 1 y sigues en juego.",
                    "Cualquier otra mano es dura (hard). A + 6 + 10 vale 17, pero ya es un 17 duro: el As tiene "
                    "que valer 1 y cualquier carta alta te pasaría. Distinguir manos duras y blandas es clave, "
                    "porque la estrategia básica las juega de forma muy distinta.",
                ],
            },
            {
                "slug": "como-juega-la-banca",
                "title": "Cómo juega la banca",
                "reading_minutes": 4,
                "illustration": "dealer-flow",
                "body": [
                    "La banca recibe dos cartas: una boca arriba, la carta visible, y otra boca abajo, la carta "
                    "oculta. Toda tu estrategia se basa en esa carta visible, porque es lo único que sabes de su mano.",
                    "La banca no decide nada: juega cuando todos los jugadores han terminado y sigue siempre la "
                    "misma regla.",
                    bullet(
                        "Con 16 o menos, pide carta.",
                        "Con 17 o más, se planta.",
                        "Con un 17 blando (por ejemplo A + 6) depende de la mesa: en las mesas S17 se planta y en "
                        "las H17 pide. En esta plataforma, por defecto, se planta (S17).",
                    ),
                    "Si la banca se pasa de 21, ganan todos los jugadores que sigan en juego. Por eso una carta "
                    "visible baja, del 2 al 6, es mala noticia para la banca: tiene muchas opciones de acabar con "
                    "un total entre 12 y 16, pedir y pasarse.",
                ],
            },
            {
                "slug": "pedir-y-plantarse",
                "title": "Pedir y plantarse",
                "reading_minutes": 4,
                "illustration": "hit-stand",
                "body": [
                    "Son las dos decisiones básicas de cada mano. Pedir es recibir una carta más; puedes pedir "
                    "tantas veces como quieras mientras no te pases. Plantarse es quedarte con lo que tienes y "
                    "ceder el turno.",
                    "En un casino se pide golpeando la mesa con el dedo y se planta pasando la mano por encima de "
                    "las cartas, con la palma hacia abajo. Los gestos existen para que las cámaras registren cada "
                    "decisión sin confusiones.",
                    "La decisión depende de tu total y de la carta visible de la banca:",
                    bullet(
                        "Con 11 o menos nunca te puedes pasar: pide siempre (o dobla, como verás en la siguiente lección).",
                        "Con 17 duro o más, plántate: el riesgo de pasarte es demasiado alto.",
                        "Entre 12 y 16 está la zona difícil. Si la banca muestra 2 a 6, suele convenir plantarse y "
                        "dejar que sea ella quien se arriesgue. Si muestra 7 a As, conviene pedir.",
                    ),
                    "Ejemplo: tienes 10 + 3 = 13 y la banca enseña un 6. Te plantas: la banca tiene muchas "
                    "opciones de pasarse. Con el mismo 13 contra un 10, pides: plantarte con 13 casi siempre pierde.",
                ],
            },
            {
                "slug": "doblar",
                "title": "Doblar",
                "reading_minutes": 4,
                "illustration": "double-down",
                "body": [
                    "Doblar es duplicar tu apuesta a cambio de recibir exactamente una carta más. Después de esa "
                    "carta tu mano queda cerrada: no puedes pedir otra ni plantarte antes.",
                    "Solo se puede doblar como primera decisión, con tus dos primeras cartas. En esta plataforma "
                    "puedes doblar con cualquier pareja de cartas; algunos casinos solo lo permiten con 9, 10 u 11.",
                    "Doblar sirve para apostar más justo cuando tienes ventaja:",
                    bullet(
                        "Con 11 la mejor carta posible, un 10, es la más frecuente, y te deja en 21.",
                        "Con 10 o 9 contra una banca débil (2 a 6), la banca se pasa a menudo y tú ganas el doble.",
                        "Con algunas manos blandas, como A + 6 contra un 5, también conviene: no te puedes pasar.",
                    ),
                    "Ejemplo: apuestas 10 fichas, recibes 6 + 5 = 11 y la banca muestra un 6. Doblas: pones otras "
                    "10 fichas, recibes una sola carta y, si ganas, cobras 20 en lugar de 10.",
                ],
            },
            {
                "slug": "separar",
                "title": "Separar",
                "reading_minutes": 5,
                "illustration": "split-pair",
                "body": [
                    "Si tus dos primeras cartas tienen el mismo valor, puedes separarlas (también se dice "
                    "dividir) en dos manos independientes. Pones una segunda apuesta igual a la primera y cada "
                    "carta recibe una carta nueva.",
                    "Después juegas cada mano por separado: puedes pedir, plantarte y, en esta plataforma, también "
                    "doblar después de separar. Si vuelve a salir otra carta igual, puedes volver a separar hasta "
                    "tener cuatro manos.",
                    "Hay detalles que cambian de un casino a otro:",
                    bullet(
                        "Ases separados: en la mayoría de casinos cada As recibe una sola carta y no se puede pedir más.",
                        "Un As y un 10 después de separar valen 21, pero no son blackjack: se pagan 1 a 1.",
                        "Las cartas de valor 10 (por ejemplo K y Q) se pueden separar, aunque casi nunca conviene: un 20 es una mano excelente.",
                    ),
                    "La idea es convertir una mano mala en dos manos con futuro. Un par de 8 suma 16, el peor "
                    "total posible; separado, son dos manos que empiezan con 8. Un par de ases suma 2 o 12; "
                    "separado, son dos manos que empiezan con 11.",
                ],
            },
            {
                "slug": "rendirse",
                "title": "Rendirse",
                "reading_minutes": 4,
                "illustration": "surrender",
                "body": [
                    "Rendirse es abandonar la mano nada más recibirla y recuperar la mitad de la apuesta. "
                    "Pierdes medio, pero te ahorras jugar una mano que, a la larga, pierde más de la mitad de las veces.",
                    "Solo se puede hacer como primera decisión, con tus dos primeras cartas y antes de pedir, "
                    "doblar o separar. No todas las mesas lo permiten: en esta plataforma está activada por "
                    "defecto, con rendición temprana, y se puede quitar en las reglas de la mesa.",
                    bullet(
                        "Rendición tardía: la banca comprueba antes si tiene blackjack. Si lo tiene, pierdes la "
                        "apuesta entera y no te puedes rendir. Es la más habitual.",
                        "Rendición temprana: te puedes rendir antes de que la banca mire. Es mucho más favorable "
                        "para el jugador y hoy casi no se ve en los casinos. Es la de esta plataforma.",
                    ),
                    "Úsala solo en las peores situaciones: sobre todo con 12 a 17 duro contra un As y con 14 a 16 "
                    "duro contra un 10. Lo verás en detalle en «Cuándo rendirse».",
                ],
            },
            {
                "slug": "el-seguro",
                "title": "El seguro",
                "reading_minutes": 5,
                "illustration": "insurance",
                "body": [
                    "Cuando la carta visible de la banca es un As, la banca ofrece un seguro antes de mirar su "
                    "carta oculta. Es una apuesta aparte de hasta la mitad de tu apuesta a que la banca tiene blackjack.",
                    "Si la banca tiene blackjack, el seguro se paga 2 a 1 y compensa lo que pierdes en la mano. "
                    "Si no lo tiene, pierdes el seguro y la mano sigue con normalidad.",
                    bullet(
                        "Ejemplo: apuestas 10 fichas y aseguras con 5.",
                        "La banca tiene blackjack: pierdes las 10 de la mano y cobras 10 por el seguro. Te quedas igual.",
                        "La banca no lo tiene: pierdes las 5 del seguro y juegas la mano.",
                    ),
                    "A pesar del nombre, el seguro no protege tu mano: es una apuesta independiente y mala. Para "
                    "que valga la pena con un pago de 2 a 1, más de una de cada tres cartas restantes tendría que "
                    "valer 10, y en un zapato normal son menos (alrededor del 31 %). La casa gana unos 7 céntimos "
                    "por cada euro asegurado.",
                    "Por eso la estrategia básica dice no tomar nunca el seguro, tampoco el «dinero par» que te "
                    "ofrecen cuando tú tienes blackjack, que es exactamente lo mismo. La excepción llega con el "
                    "conteo de cartas: lo verás en «El seguro con TC +3».",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 2
    {
        "slug": "variantes-del-blackjack",
        "title": "Variantes del blackjack",
        "lessons": [
            {
                "slug": "el-numero-de-barajas",
                "title": "El número de barajas",
                "reading_minutes": 4,
                "illustration": "deck-count",
                "body": [
                    "El blackjack se juega con 1, 2, 6 u 8 barajas. Con 6 u 8, las cartas se mezclan y se reparten "
                    "desde una caja llamada zapato (shoe); es lo más habitual en los casinos actuales.",
                    "Cuantas menos barajas, mejor para el jugador: los blackjacks son algo más frecuentes y las "
                    "manos para doblar salen mejor. Comparado con 8 barajas, la ventaja de la casa baja más o menos:",
                    bullet(
                        "6 barajas: un 0,02 %.",
                        "4 barajas: un 0,06 %.",
                        "2 barajas: un 0,19 %.",
                        "1 baraja: un 0,48 %.",
                    ),
                    "Cuidado con las mesas de una baraja: muchas pagan el blackjack 6 a 5, y eso cuesta mucho más "
                    "de lo que ganas con la baraja única. Mira siempre el pago antes de sentarte.",
                    "Esta plataforma juega por defecto con 6 barajas. La estrategia básica cambia muy poco entre "
                    "4 y 8 barajas, así que la tabla de esta academia te sirve para casi cualquier zapato.",
                ],
            },
            {
                "slug": "s17-y-h17",
                "title": "S17 y H17: cuándo se planta la banca",
                "reading_minutes": 5,
                "illustration": "soft-17",
                "body": [
                    "La banca siempre se planta con 17 o más, salvo en un caso que depende de la mesa: el 17 "
                    "blando, por ejemplo A + 6. La regla viene impresa en el tapete.",
                    bullet(
                        "S17 (stands on soft 17): la banca se planta con 17 blando.",
                        "H17 (hits soft 17): la banca pide con 17 blando y puede mejorar su mano.",
                    ),
                    "H17 es la regla más extendida hoy en los casinos, sobre todo en las mesas de apuesta mínima "
                    "baja; S17 se encuentra sobre todo en mesas de apuesta alta. H17 sube la ventaja de la casa "
                    "unos 0,2 puntos, porque la banca convierte muchos 17 en totales mejores.",
                    "La estrategia básica de esta academia está calculada para S17, que es la regla por defecto de "
                    "la plataforma. Si juegas en una mesa H17, cambian estas casillas:",
                    bullet(
                        "11 contra As: doblar (con S17, pedir).",
                        "A,7 (18 blando) contra 2: doblar; si no se puede, plantarse (con S17, plantarse).",
                        "A,8 (19 blando) contra 6: doblar; si no se puede, plantarse (con S17, plantarse).",
                        "2,2 contra As: rendirse; si no se puede, pedir (con S17, pedir).",
                    ),
                ],
            },
            {
                "slug": "el-pago-del-blackjack",
                "title": "El pago del blackjack: 3:2 o 6:5",
                "reading_minutes": 4,
                "illustration": "payout",
                "body": [
                    "El blackjack clásico se paga 3 a 2: por cada 2 fichas apostadas, cobras 3. Muchas mesas, "
                    "sobre todo de apuesta baja, lo pagan solo 6 a 5: por cada 5 fichas, cobras 6.",
                    bullet(
                        "Apuestas 10 fichas con 3:2: un blackjack te paga 15.",
                        "Apuestas 10 fichas con 6:5: un blackjack te paga 12.",
                    ),
                    "Parece poco, pero sale un blackjack cada 21 manos, más o menos. El pago 6:5 sube la ventaja "
                    "de la casa alrededor de 1,4 puntos: más que todas las demás reglas malas juntas, y suficiente "
                    "para anular cualquier ventaja del conteo de cartas.",
                    "Algunas mesas, como ciertos juegos de una baraja o algunas máquinas, llegan a pagar el "
                    "blackjack 1 a 1, que es todavía peor. El consejo es sencillo: si la mesa no paga 3:2, busca otra.",
                    "Esta plataforma paga 3:2 por defecto. Puedes cambiar a 6:5 en las reglas de la mesa para ver "
                    "por ti mismo cómo se nota en el saldo.",
                ],
            },
            {
                "slug": "doblar-separar-y-rendirse-segun-la-mesa",
                "title": "Doblar, separar y rendirse según la mesa",
                "reading_minutes": 5,
                "illustration": "table-options",
                "body": [
                    "Las opciones del jugador no son iguales en todos los casinos. Antes de sentarte, conviene "
                    "saber qué permite la mesa, porque cada restricción te quita un poco de ventaja.",
                    bullet(
                        "Doblar: lo mejor es poder doblar con cualquier par de cartas. Algunas mesas solo lo "
                        "permiten con 9, 10 u 11, o solo con 10 u 11.",
                        "Doblar tras separar (DAS): poder doblar una mano que viene de separar. Si no se permite, "
                        "la ventaja de la casa sube unos 0,14 puntos.",
                        "Volver a separar: casi siempre se puede llegar a 3 o 4 manos; con los ases suele haber "
                        "más límites, y cada As separado recibe una sola carta.",
                        "Rendición: la tardía (después de que la banca mire si tiene blackjack) mejora al jugador "
                        "alrededor de 0,07 puntos. La temprana vale mucho más, pero casi ha desaparecido.",
                    ),
                    "Algunas de estas reglas cambian la estrategia básica. Sin doblar tras separar, por ejemplo, "
                    "se separan menos parejas pequeñas: 2,2 y 3,3 contra 2 o 3, 4,4 contra 5 o 6 y 6,6 contra 2 "
                    "pasan a pedirse en lugar de separarse.",
                    "La tabla de esta academia supone doblar con dos cartas cualesquiera, doblar tras separar y "
                    "rendición temprana, como esta plataforma. Si tu mesa no permite algo, la leyenda de la tabla te "
                    "dice qué hacer en su lugar.",
                ],
            },
            {
                "slug": "la-carta-oculta",
                "title": "La carta oculta: blackjack americano y europeo",
                "reading_minutes": 5,
                "illustration": "hole-card",
                "body": [
                    "La gran diferencia entre el blackjack americano y el europeo es cuándo recibe la banca su "
                    "segunda carta.",
                    bullet(
                        "Americano: la banca recibe su segunda carta boca abajo desde el principio. Si muestra un "
                        "As o una carta de valor 10, mira si tiene blackjack antes de que juegues. Si lo tiene, la "
                        "mano termina en el acto y solo pierdes tu apuesta inicial.",
                        "Europeo (sin carta oculta): la banca recibe su segunda carta cuando todos los jugadores han "
                        "terminado. Si entonces hace blackjack, puedes perder también lo que pusiste al doblar o "
                        "separar (en algunos casinos se devuelve).",
                    ),
                    "El juego sin carta oculta es el más común en Europa y sube la ventaja de la casa alrededor "
                    "de 0,11 puntos. También cambia algo la estrategia: si te arriesgas a perder lo doblado contra "
                    "un blackjack, conviene ser más prudente contra un 10 o un As. Por ejemplo, con 11 contra 10 "
                    "o As se pide en lugar de doblar.",
                    "Esta plataforma y la tabla de la academia siguen el juego americano: la banca tiene carta "
                    "oculta y mira si tiene blackjack.",
                ],
            },
            {
                "slug": "las-reglas-de-esta-mesa",
                "title": "Las reglas de esta mesa",
                "reading_minutes": 4,
                "illustration": "house-rules",
                "body": [
                    "Todo lo que practiques aquí se juega por defecto con estas reglas. Son las mismas para las "
                    "que está calculada la estrategia básica de la academia:",
                    bullet(
                        "6 barajas en el zapato, que se mezclan cuando se ha repartido el 75 %.",
                        "La banca se planta con 17 blando (S17).",
                        "El blackjack se paga 3:2.",
                        "Puedes doblar con dos cartas cualesquiera y también después de separar.",
                        "Puedes separar hasta tener cuatro manos.",
                        "La banca tiene carta oculta y mira si tiene blackjack (juego americano).",
                        "Hay seguro cuando la banca muestra un As. La rendición es temprana: puedes rendirte antes de "
                        "que la banca mire si tiene blackjack.",
                        "Apuesta mínima de 10 fichas y máxima de 500. Todo el saldo es virtual.",
                    ),
                    "¿Por qué S17 si la mayoría de casinos juegan H17? Porque es la versión más favorable al "
                    "jugador y la más estudiada, y la diferencia en la tabla es de solo seis casillas, que tienes "
                    "en «S17 y H17».",
                    "Puedes cambiar las reglas de la mesa cuando quieras para practicar las de tu casino. Las "
                    "lecciones te avisan siempre de qué cambia cuando una regla es distinta.",
                ],
            },
            {
                "slug": "probabilidades-segun-el-numero-de-barajas",
                "title": "Probabilidades según el número de barajas",
                "reading_minutes": 4,
                "illustration": "deck-odds",
                "body": [
                    "Con menos barajas, cada carta que sale cambia más lo que queda en el zapato, y eso favorece "
                    "al jugador justo en las jugadas que más pagan: el blackjack y los dobles.",
                    "La probabilidad de que te salga un blackjack en las dos primeras cartas baja un poco con "
                    "cada baraja que se añade:",
                    bullet(
                        "1 baraja: 4,83 %.",
                        "2 barajas: 4,78 %.",
                        "4 barajas: 4,76 %.",
                        "6 y 8 barajas: 4,75 %.",
                    ),
                    "El motivo: si tu primera carta es un As, con una sola baraja quedan 16 cartas de valor 10 "
                    "entre 51 (un 31,4 %); con 8 barajas quedan 128 entre 415 (un 30,8 %). Es poca diferencia, "
                    "pero se repite en cada mano.",
                    "La ventaja de la casa sube con el número de barajas: del 0,01 % con 1 baraja al 0,34 % con "
                    "2, el 0,50 % con 4, el 0,55 % con 6 y el 0,58 % con 8. Son cifras de Wizard of Odds con H17, "
                    "blackjack 3:2, doblar tras separar y sin rendición; con S17, como en esta plataforma, todas "
                    "bajan unos 0,2 puntos.",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 3
    {
        "slug": "estrategia-basica",
        "title": "Estrategia básica",
        "lessons": [
            {
                "slug": "que-es-la-estrategia-basica",
                "title": "Qué es la estrategia básica",
                "reading_minutes": 6,
                "illustration": "strategy-grid",
                "body": [
                    "Para cada combinación de tu mano y la carta visible de la banca hay una jugada que pierde "
                    "menos (o gana más) a largo plazo. La tabla con todas esas jugadas es la estrategia básica. "
                    "Se calculó simulando millones de manos, y con ella la ventaja de la casa baja a menos del 0,5 %.",
                    "No hay que intuir nada: la tabla ya ha hecho las cuentas. Se lee así:",
                    bullet(
                        "Busca tu mano en las filas y la carta visible de la banca en las columnas.",
                        "Mira primero si tienes una pareja (bloque de pares): decide si separas.",
                        "Si no separas y tienes un As que cuenta como 11, usa el bloque de manos blandas.",
                        "En cualquier otro caso, usa el bloque de manos duras.",
                    ),
                    "Las casillas con dos opciones, como «doblar; si no se puede, plantarse», existen porque no "
                    "siempre se puede hacer la jugada ideal: por ejemplo, solo puedes doblar con tus dos primeras "
                    "cartas. Si ya has pedido, haz la segunda opción.",
                    "Esta tabla es para 6 barajas, S17, blackjack 3:2, doblar con dos cartas cualesquiera, doblar "
                    "tras separar, rendición temprana y banca con carta oculta. Si la banca pide con 17 blando (H17), "
                    "cambian cuatro casillas: las tienes en «S17 y H17».",
                    "No intentes memorizarla de golpe. Empieza por las manos duras, sigue con las blandas y acaba "
                    "con las parejas; las siguientes lecciones van bloque a bloque.",
                ],
            },
            {
                "slug": "manos-duras",
                "title": "Manos duras",
                "reading_minutes": 6,
                "illustration": "strategy-hard",
                "body": [
                    "Las manos duras son las que no tienen un As que cuente como 11. Son las más frecuentes y la "
                    "base de toda la estrategia.",
                    "La clave es la carta visible de la banca. Con 2 a 6, la banca se pasa alrededor del 35-42 % "
                    "de las veces; con 7 a As, mucho menos, del 12 al 26 %. Contra una banca débil te conviene no "
                    "arriesgar y dejar que se pase; contra una fuerte tienes que mejorar tu mano.",
                    bullet(
                        "8 o menos: pide siempre.",
                        "9: dobla contra 3 a 6; si no, pide.",
                        "10: dobla contra 2 a 9; pide contra 10 y As.",
                        "11: dobla contra 2 a 10; pide contra As (con H17, dobla también contra As).",
                        "12: plántate contra 4, 5 y 6; pide contra el resto.",
                        "13 a 16: plántate contra 2 a 6; pide contra 7 a As (o ríndete en los casos de la última lección del bloque).",
                        "17 o más: plántate siempre.",
                    ),
                    "El 12 contra 2 o 3 es la excepción que más sorprende: pides porque solo te pasa un 10 y la "
                    "banca, con 2 o 3, no es tan débil como parece.",
                    "Y si pides y te queda una mano dura de 12 a 16 contra un 7 o más, sigue pidiendo: perderás "
                    "muchas, pero plantarte pierde todavía más.",
                ],
            },
            {
                "slug": "manos-blandas",
                "title": "Manos blandas",
                "reading_minutes": 5,
                "illustration": "strategy-soft",
                "body": [
                    "Una mano blanda tiene un As que cuenta como 11. Con una sola carta no te puedes pasar, así que "
                    "puedes ser más agresivo: es el momento de doblar contra una banca débil.",
                    bullet(
                        "A,2 y A,3: dobla contra 5 y 6; si no, pide.",
                        "A,4 y A,5: dobla contra 4 a 6; si no, pide.",
                        "A,6 (17 blando): dobla contra 3 a 6; si no, pide. Nunca te plantes con 17 blando.",
                        "A,7 (18 blando): plántate contra 2, 7 y 8; dobla contra 3 a 6 (si no puedes, plántate); "
                        "pide contra 9, 10 y As.",
                        "A,8 y A,9: plántate siempre (con H17, A,8 contra 6 se dobla).",
                    ),
                    "El A,7 es la mano blanda que más se juega mal. Un 18 parece bueno, pero contra un 9, un 10 o "
                    "un As pierde a menudo, y pedir no te puede hacer daño: si sale una carta alta, la mano pasa a "
                    "ser dura y sigues jugando.",
                    "Cuando una mano blanda se vuelve dura al pedir (por ejemplo A,5 + 9 = 15 duro), deja de usar "
                    "este bloque y juega con el de manos duras.",
                ],
            },
            {
                "slug": "pares-cuando-separar",
                "title": "Pares: cuándo separar",
                "reading_minutes": 6,
                "illustration": "strategy-pairs",
                "body": [
                    "Con una pareja, la primera pregunta es si separas. Si la respuesta es no, juegas la mano como "
                    "dura (o blanda, si son ases) con su total.",
                    bullet(
                        "Ases y ochos: sepáralos siempre.",
                        "Dieces y cincos: no los separes nunca. Un 20 es una mano excelente y un 5,5 es un 10: dóblalo contra 2 a 9.",
                        "2,2, 3,3 y 7,7: separa contra 2 a 7; pide contra 8 a As.",
                        "6,6: separa contra 2 a 6; pide contra 7 a As.",
                        "4,4: separa solo contra 5 y 6; si no, pide.",
                        "9,9: separa contra 2 a 6, 8 y 9; plántate contra 7, 10 y As.",
                    ),
                    "El 9,9 contra 7 parece raro: te plantas porque tu 18 ya gana al 17 que la banca hace a menudo "
                    "con un 7. Contra 10 o As, separar daría dos manos de 9 contra una banca fuerte.",
                    "Esta tabla supone que puedes doblar tras separar. Si la mesa no lo permite, separa menos: "
                    "2,2 y 3,3 contra 2 y 3, 4,4 contra 5 y 6 y 6,6 contra 2 pasan a pedirse.",
                ],
            },
            {
                "slug": "cuando-rendirse",
                "title": "Cuándo rendirse",
                "reading_minutes": 4,
                "illustration": "surrender-spots",
                "body": [
                    "Rendirse te cuesta exactamente media apuesta. Solo compensa cuando jugar la mano te costaría, "
                    "de media, más que eso: cuando pierdes bastante más de la mitad de las veces.",
                    "Esta plataforma tiene rendición temprana: te puedes rendir antes de que la banca mire si tiene "
                    "blackjack. Con ella y la banca plantándose con 17 blando (S17), ríndete con:",
                    bullet(
                        "Contra un As: 5 a 7 duro y 12 a 17 duro, también si son pareja (3,3, 6,6, 7,7 y 8,8).",
                        "Contra un 10: 14 a 16 duro, también 7,7 y 8,8.",
                        "Contra un 9: 16 duro. Si el 16 es una pareja de 8, no te rindas: sepárala.",
                    ),
                    "Si la banca ya ha mirado (rendición tardía, la más habitual en los casinos), quedan solo tres "
                    "casos: 16 duro contra 9, 10 y As y 15 duro contra 10; los ochos se separan. Con H17, la "
                    "temprana añade 2,2 contra As, y la tardía, 15 y 17 duro y 8,8 contra As.",
                    "Si la mesa no permite rendirse, juega esas manos como dice la tabla en segunda opción: pide, "
                    "plántate con 17 y separa los ochos. Es una de las reglas que más se nota a la larga, así que "
                    "búscala cuando elijas mesa.",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 4
    {
        "slug": "gestion-del-saldo",
        "title": "Gestión del saldo",
        "lessons": [
            {
                "slug": "la-unidad-de-apuesta",
                "title": "La unidad de apuesta",
                "reading_minutes": 5,
                "illustration": "bet-unit",
                "body": [
                    "Incluso jugando perfecto, el blackjack tiene rachas. Perder seis u ocho manos seguidas es "
                    "normal, y si cada apuesta es una parte grande de tu saldo, una mala racha te deja fuera antes "
                    "de que la estrategia tenga tiempo de funcionar.",
                    "Por eso se apuesta en unidades: una cantidad fija pequeña respecto a tu saldo. Una unidad del "
                    "1 % te permite aguantar las rachas sin quedarte a cero.",
                    bullet(
                        "Con 1.000 fichas, la unidad sería de 10 fichas.",
                        "Doblar o separar pone en juego dos unidades o más en una sola mano: cuéntalo al elegir la unidad.",
                        "Si tu saldo baja mucho, baja también la unidad. Si sube, puedes subirla poco a poco.",
                    ),
                    "Lo que nunca funciona es subir la apuesta para recuperar lo perdido. Cada mano es "
                    "independiente: después de cinco derrotas, la siguiente no tiene más probabilidades de salir "
                    "bien. Los sistemas que doblan tras perder solo hacen que la racha mala sea más cara.",
                    "En esta plataforma el saldo es virtual y puedes recargarlo, pero conviene practicar como si "
                    "fuera de verdad: así aprendes a ver cuánto se mueve el saldo jugando bien.",
                ],
            },
            {
                "slug": "la-ventaja-de-la-casa",
                "title": "La ventaja de la casa",
                "reading_minutes": 5,
                "illustration": "house-edge",
                "body": [
                    "La ventaja de la casa es el porcentaje de cada apuesta que el casino gana de media a largo "
                    "plazo. Con un 0,5 %, por cada 100 fichas apostadas pierdes 0,5 de media, aunque en una sesión "
                    "concreta puedas ganar o perder mucho más.",
                    "En el blackjack esa ventaja depende de cómo juegues y de las reglas de la mesa:",
                    bullet(
                        "Jugando por intuición, la casa suele ganar el 2 % o más.",
                        "Con estrategia básica y buenas reglas (como las de esta plataforma), baja a alrededor del 0,4 %.",
                        "Contando cartas y subiendo la apuesta cuando el conteo es alto, la ventaja puede pasar a ser tuya, en torno al 1 %.",
                    ),
                    "Las reglas pesan tanto como tu juego. Respecto a una buena mesa, el pago 6:5 añade unos 1,4 "
                    "puntos a la casa, la regla H17 unos 0,2, no poder doblar tras separar unos 0,14 y jugar sin "
                    "carta oculta unos 0,11.",
                    "Ejemplo: 100 manos de 10 fichas con una ventaja del 0,4 % suponen una pérdida media de 4 "
                    "fichas. Con 6:5, la misma sesión cuesta de media unas 18.",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 5
    {
        "slug": "conteo-hi-lo",
        "title": "Conteo Hi-Lo",
        "lessons": [
            {
                "slug": "por-que-funciona-contar",
                "title": "Por qué funciona contar",
                "reading_minutes": 5,
                "illustration": "rich-shoe",
                "body": [
                    "En el blackjack las cartas que salen no vuelven al zapato hasta que se mezcla. Eso hace que "
                    "cada mano dependa de las anteriores, y es lo que el matemático Edward Thorp demostró en 1962: "
                    "llevando la cuenta de las cartas se puede saber cuándo el resto del zapato te favorece.",
                    "Cuando quedan muchas cartas altas (dieces y ases), el jugador sale ganando:",
                    bullet(
                        "Salen más blackjacks, y el tuyo se paga 3:2 mientras que el de la banca solo te cuesta tu apuesta.",
                        "La banca, obligada a pedir con 12 a 16, se pasa más a menudo.",
                        "Tus dobles con 10 y 11 reciben más cartas buenas.",
                    ),
                    "Cuando quedan muchas cartas bajas pasa lo contrario: la banca casi no se pasa y tus manos "
                    "rara vez mejoran. Contar no es memorizar cartas: es llevar un número que resume si lo que "
                    "queda es bueno o malo para ti.",
                    "Contar cartas con la cabeza es legal, pero los casinos pueden pedirte que dejes de jugar o "
                    "mezclar antes. Aquí puedes practicar sin ese problema.",
                ],
            },
            {
                "slug": "los-valores-hi-lo",
                "title": "Los valores Hi-Lo",
                "reading_minutes": 6,
                "illustration": "hilo-values",
                "quiz": HILO_QUIZ,
                "body": [
                    "El Hi-Lo es el sistema de conteo más usado porque es sencillo y funciona bien. Asigna un valor "
                    "a cada carta que ves salir, y la suma de esos valores es el Running Count: cuanto más alto, "
                    "más cartas altas quedan.",
                    bullet(
                        "2, 3, 4, 5 y 6: +1. Son cartas que ayudan a la banca; si salen, lo que queda es mejor para ti.",
                        "7, 8 y 9: 0. Son neutras y no cambian el conteo.",
                        "10, J, Q, K y As: −1. Son las cartas que te favorecen; si salen, lo que queda es peor.",
                    ),
                    "Hay cinco valores +1 y cinco −1 por cada palo, así que una baraja completa suma 0. Si cuentas "
                    "un mazo entero y no terminas en 0, te has equivocado en algún sitio: es la mejor forma de "
                    "comprobar que cuentas bien.",
                    "Para practicar, coge una baraja, ve pasando cartas y cuenta. Un buen objetivo es contar una "
                    "baraja entera en menos de 30 segundos sin errores.",
                ],
            },
            {
                "slug": "el-running-count-en-la-practica",
                "title": "El Running Count en la práctica",
                "reading_minutes": 5,
                "illustration": "running-tally",
                "body": [
                    "En la mesa vas sumando carta a carta todas las que ves: las tuyas, las de los demás jugadores "
                    "y las de la banca, incluida su carta oculta cuando la descubre. No hace falta recordar las "
                    "cartas, solo el total.",
                    "Cuando se mezcla el zapato, el conteo vuelve a 0.",
                    bullet(
                        "Las cartas se anulan por parejas: un 5 y una K juntos suman 0 y puedes ignorarlas a la vez.",
                        "Cuenta por grupos: mira las cartas de cada jugador como un bloque y suma su resultado.",
                        "Di el número en voz baja (o en tu cabeza) siempre de la misma forma: «más dos», «menos uno».",
                    ),
                    "Errores típicos: olvidar las cartas de la banca, contar dos veces una carta al recoger, o "
                    "perder el hilo al hablar o apostar. En el modo Entrenar puedes practicar con cartas que salen "
                    "cada vez más rápido.",
                    "En el ejemplo de la ilustración salen K, 4, 7, 2, A, 5 y 6: el conteo pasa por −1, 0, 0, +1, "
                    "0 y +1 y termina en +2.",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 6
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
                    "Un Running Count de +6 no significa lo mismo con 1 baraja por jugar que con 5. Con una baraja, "
                    "esas cartas altas de más están muy concentradas; con cinco, se diluyen.",
                    "Para comparar, se divide el Running Count entre las barajas que quedan por jugar. El "
                    "resultado es el True Count, y es el número que usas para decidir cuánto apostar.",
                    bullet(
                        "Running Count +6 con 3 barajas por jugar: True Count +2.",
                        "Running Count +6 con 1,5 barajas: True Count +4.",
                        "Running Count −4 con 4 barajas: True Count −1.",
                    ),
                    "Las barajas restantes se calculan mirando la bandeja de descartes: si en un zapato de 6 ves "
                    "unas 2 barajas descartadas, quedan unas 4. Con estimar la mitad de baraja más cercana es suficiente.",
                    "Como regla aproximada, cada punto de True Count te da medio punto de ventaja. Con estrategia "
                    "básica la casa gana un 0,4-0,5 %, así que hacia TC +1 la partida está igualada y por encima "
                    "empieza a ser tuya.",
                ],
            },
            {
                "slug": "la-rampa-de-apuestas",
                "title": "La rampa de apuestas",
                "reading_minutes": 5,
                "illustration": "bet-ramp",
                "body": [
                    "Contar solo sirve si cambias algo. Lo principal es la apuesta: apuesta el mínimo cuando el "
                    "True Count es bajo y sube a medida que crece. Así pones más dinero justo cuando tienes ventaja.",
                    "Una rampa sencilla para empezar:",
                    bullet(
                        "TC +1 o menos: 1 unidad.",
                        "TC +2: 2 unidades.",
                        "TC +3: 4 unidades.",
                        "TC +4 o más: 8 unidades.",
                    ),
                    "La diferencia entre tu apuesta mínima y la máxima se llama horquilla (en el ejemplo, de 1 a "
                    "8). Cuanto más amplia, más ganas con los conteos altos, pero más se mueve tu saldo y, en un "
                    "casino real, más se nota que cuentas.",
                    "Aunque tengas ventaja, la mayoría de las manos se siguen jugando con conteos neutros o "
                    "negativos. Por eso la gestión del saldo sigue siendo imprescindible: ganar con el conteo es "
                    "cuestión de miles de manos, no de una noche.",
                ],
            },
        ],
    },
    # ------------------------------------------------------------------ 7
    {
        "slug": "desviaciones",
        "title": "Desviaciones",
        "lessons": [
            {
                "slug": "el-seguro-con-tc-3",
                "title": "El seguro con TC +3",
                "reading_minutes": 5,
                "illustration": "insurance-tc3",
                "body": [
                    "La estrategia básica supone un zapato normal. Cuando el conteo te dice que no lo es, algunas "
                    "jugadas cambian: son las desviaciones, y la más rentable es el seguro.",
                    "Con estrategia básica el seguro nunca se toma: paga 2 a 1 y necesitaría que más de un tercio "
                    "de las cartas restantes valiera 10. Pero con un True Count de +3 o más quedan tantas cartas "
                    "de 10 que esa proporción se supera y el seguro pasa a ser rentable.",
                    bullet(
                        "Banca muestra As y TC +3 o más: toma el seguro.",
                        "Banca muestra As y TC por debajo de +3: no lo tomes.",
                        "Con tu blackjack («dinero par»), aplica la misma regla.",
                    ),
                    "Esta desviación encabeza la lista conocida como las Ilustres 18, las 18 desviaciones que más "
                    "valor aportan al contador. Con solo unas pocas ya consigues la mayor parte de la ganancia.",
                ],
            },
            {
                "slug": "16-contra-10",
                "title": "16 contra 10",
                "reading_minutes": 5,
                "illustration": "sixteen-vs-ten",
                "body": [
                    "16 contra 10 es la mano más incómoda del blackjack: pierdes la mayoría de las veces hagas lo "
                    "que hagas. Con estrategia básica se pide (o se rinde, si la mesa lo permite).",
                    "Con un True Count de 0 o más, plantarse pasa a ser mejor jugada: quedan suficientes cartas "
                    "altas para que pedir te pase de 21 demasiadas veces. En la práctica, si el conteo es positivo, "
                    "plántate.",
                    "Otras desviaciones de las Ilustres 18 para zapatos de varias barajas con S17:",
                    bullet(
                        "15 contra 10: plántate con TC +4 o más.",
                        "12 contra 3: plántate con TC +2 o más; 12 contra 2, con TC +3 o más.",
                        "11 contra As: dobla con TC +1 o más.",
                        "10 contra 10: dobla con TC +4 o más.",
                        "10,10 contra 5: separa con TC +5 o más; contra 6, con TC +4 o más.",
                    ),
                    "Aprende primero el seguro y el 16 contra 10, que son las que más valen, y añade el resto poco "
                    "a poco. Una desviación mal aplicada cuesta más que no usarla.",
                ],
            },
        ],
    },
]
