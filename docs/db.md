# Modelo de datos

Base de datos PostgreSQL 18 (UTF-8) en Docker y SQLite en el desarrollo local sin Docker (`DJANGO_DB_ENGINE`), gestionadas con el ORM de Django. El SQL de creación de tablas está en [schema.sql](schema.sql), en el dialecto de SQLite, generado con `python manage.py export_schema` (que usa `sqlmigrate`). Un test falla si el archivo no está al día (solo se compara cuando la suite corre sobre SQLite).

## Diagrama ER

```mermaid
erDiagram
    User ||--o{ BalanceTransaction : "movimientos"
    User ||--o{ GameSession : "partidas"
    User ||--o{ TrainingSession : "entrenamientos"
    GameSession ||--o{ Round : "rondas"
    Round ||--o{ Hand : "manos"
    Round |o--o{ BalanceTransaction : "origen"
    Hand ||--o{ Decision : "decisiones"
    TrainingSession ||--o{ TrainingAttempt : "intentos"
    Level ||--o{ Lesson : "lecciones"

    User {
        bigint id PK
        varchar username UK
        varchar email "único sin mayúsculas"
        bool is_active "false hasta activar la cuenta por email"
        decimal virtual_balance "1000.00, >= 0"
        varchar experience_level "none | basic | counter (basic)"
    }
    BalanceTransaction {
        bigint id PK
        bigint user_id FK
        varchar kind "initial | bet | payout | reload"
        decimal amount "!= 0"
        decimal balance_after ">= 0"
        bigint round_id FK "nullable, SET NULL"
        datetime created_at
    }
    Level {
        bigint id PK
        smallint number UK ">= 1"
        varchar title
        varchar slug UK
    }
    Lesson {
        bigint id PK
        bigint level_id FK "PROTECT"
        smallint order ">= 1, único por nivel"
        varchar slug UK
        varchar title
        smallint reading_minutes ">= 1"
        json body "lista de párrafos"
        varchar illustration "clave del componente"
        json quiz "nullable"
    }
    GameSession {
        bigint id PK
        bigint user_id FK
        smallint decks "1..8 (6)"
        bool dealer_hits_soft_17 "false = S17"
        varchar blackjack_payout "3:2 | 6:5"
        bool double_after_split "true"
        varchar surrender "none | early | late (early)"
        bool insurance "true"
        smallint max_splits "0..4 (3)"
        float penetration "0.5..0.9 (0.75)"
        int min_bet ">= 1"
        int max_bet ">= min_bet"
        json shoe "cartas restantes"
        datetime started_at
        datetime ended_at "nullable"
    }
    Round {
        bigint id PK
        bigint session_id FK
        int number ">= 1, único por partida"
        varchar status "in_progress | settled"
        json dealer_cards
        decimal insurance_bet ">= 0"
        decimal net_result "nullable"
        int running_count_at_start
        json engine_state "estado del motor"
        datetime created_at
        datetime settled_at "nullable"
    }
    Hand {
        bigint id PK
        bigint round_id FK
        smallint index "único por ronda; >0 tras dividir"
        json cards
        decimal bet "> 0"
        bool doubled
        varchar outcome "pending | win | lose | push | blackjack | surrender | bust"
        decimal payout "nullable"
    }
    Decision {
        bigint id PK
        bigint hand_id FK
        smallint order ">= 1, único por mano"
        smallint player_total "2..21"
        bool is_soft
        bool is_pair
        smallint dealer_upcard "2..11 (As = 11)"
        varchar action "hit | stand | double | split | surrender"
        varchar correct_action "mismas opciones"
        bool is_correct "== (action = correct_action)"
        datetime created_at
    }
    TrainingSession {
        bigint id PK
        bigint user_id FK
        varchar mode "running_count | true_count | basic_strategy"
        json settings "ajustes del ejercicio (ver abajo)"
        datetime started_at
        datetime finished_at "nullable"
    }
    TrainingAttempt {
        bigint id PK
        bigint session_id FK
        int order ">= 1, único por sesión"
        json prompt "enunciado normalizado (ver abajo)"
        varchar expected_answer
        varchar user_answer
        bool is_correct
        int response_ms ">= 0"
        datetime created_at
    }
```

## Decisiones

- **Email único sin condición.** El índice único es sobre `LOWER(email)` sin `condition`. Se decidió cuando la BD era MySQL, que no admite índices únicos parciales (Django ignoraba el anterior, que excluía el email vacío), y se mantiene con PostgreSQL. Solo puede haber un usuario con el email vacío (p. ej. un superusuario creado a mano). Migración `users.0003`.
- **Cuentas sin activar.** El registro crea el usuario con `is_active = false` (el campo de Django) y lo activa el enlace del email. Los tokens de activación (`apps/users/tokens.py`, `TimestampSigner`, 24 h) y de recuperación de contraseña (`PasswordResetTokenGenerator` de Django, 1 h) no se guardan en la BD: van firmados y dejan de valer solos (la cuenta ya activa, o la contraseña ya cambiada).
- **Restricciones en PostgreSQL.** Un `CHECK` incumplido da `IntegrityError` en las dos BD, pero PostgreSQL rechaza antes un texto más largo que su `varchar(n)` con `DataError` (SQLite no limita la longitud). Los tests de modelos aceptan las dos. PostgreSQL, como SQLite, distingue mayúsculas al comparar texto (`iexact` y `Lower()` lo resuelven en las dos).
- **Un usuario, un saldo.** `User.virtual_balance` es el saldo actual y nunca baja de 0. `BalanceTransaction` es el historial de movimientos; cada uno guarda el saldo resultante para poder auditarlo. Todo es virtual: no hay dinero real.
- **Las reglas se copian en cada partida.** `GameSession` guarda sus reglas (los valores por defecto salen de `apps/game/rules.py`), porque la jugada correcta y los pagos dependen de ellas. La rendición tiene tres modos (`apps/game/rules.py`, con un `CheckConstraint`): `none` (sin rendición: ni se ofrece ni sale el botón), `early` (temprana, por defecto: con las dos primeras cartas antes de que la banca mire la carta oculta; recupera la mitad aunque la banca tenga blackjack) y `late` (tardía: solo después de que la banca mire; con su blackjack la ronda ya ha terminado y se pierde la apuesta entera). Nunca tras pedir, doblar o dividir. Hasta la migración `game.0003` era un booleano: `true` pasó a `early` y `false` a `none` (igual en los ajustes de las tandas de estrategia, `training.0002`).
- **Cartas en JSON.** Zapato, cartas de la banca y de cada mano son listas JSON de códigos (`"AS"`, `"10H"`: valor y palo S/H/D/C). Solo las lee el motor de juego y no se consultan con SQL.
- **`Round.engine_state`** guarda el estado completo del motor (`apps/game/engine`), carta oculta incluida, para continuar la ronda en la siguiente petición. `dealer_cards` y las filas de `Hand` son una copia para las estadísticas. La API nunca devuelve el zapato ni la carta oculta antes de liquidar. Cada jugada de la mano se guarda como `Decision` y `running_count_at_start` guarda el conteo Hi-Lo al repartir.
- **`Decision.is_correct` es redundante a propósito.** Acelera las agregaciones de precisión; una restricción `CHECK` garantiza que coincide con `action = correct_action`.
- **Entrenamiento: el navegador propone y el servidor corrige.** El navegador genera cada ejercicio y mide el tiempo de respuesta (`response_ms`, de 0 a 10 minutos); el servidor comprueba que el enunciado encaja con la sesión, calcula `expected_answer` con `apps/training/drills.py` (Python puro, usa el motor de juego) y guarda el intento. `is_correct` nunca viene del cliente. Los conteos se guardan sin `+` (`"3"`, `"-2"`) y las jugadas con su nombre (`"hit"`, `"surrender"`...). Empezar una sesión cierra la que el usuario tuviera abierta (`finished_at`); una sesión cerrada no admite más intentos.
- **Ajustes y enunciados de cada ejercicio** (`TrainingSession.settings` y `TrainingAttempt.prompt`):

  | Modo | `settings` (por defecto) | `prompt` | Respuesta correcta |
  | --- | --- | --- | --- |
  | `running_count` | `{"cards": 12, "speed_ms": 1200}` (1-52 cartas, 200-3000 ms; Entrenar ofrece 1600, 1200 y 700) | `{"cards": ["KS", "4H", ...]}` (tantas como `settings.cards`) | Suma Hi-Lo |
  | `true_count` | `{"decks": 6}` (1-8) | `{"running_count": 7, "decks_remaining": 2.5}` (RC entre −99 y 99; barajas en medias barajas, de 0,5 a `decks`) | RC ÷ barajas restantes, al entero más cercano; los ,5 se alejan del cero (+2,5 → +3, −2,5 → −3) |
  | `basic_strategy` | `{"decks": 6, "dealer_hits_soft_17": false, "double_after_split": true, "surrender": "early"}` (las reglas de la mesa por defecto; `surrender` es `none`, `early` o `late`) | `{"cards": ["10C", "6D"], "dealer_upcard": "KS", "player_total": 16, "soft": false, "pair": false, "dealer_value": 10}` (el servidor añade la situación de la mano) | Primera decisión con dos cartas según esas reglas; con rendición temprana, contra un 10 o un As se decide antes de que la banca mire, como en la tabla de la academia; con tardía, después de mirar (sin blackjack de la banca) |
- **Las estadísticas no se guardan.** Se calculan al vuelo desde `TrainingSession` y `TrainingAttempt` (`apps/progress/stats.py`). Así no hay datos duplicados que se desincronicen. Por eso `progress` no tiene modelos. Progresar muestra los ejercicios de Entrenar (`GET /api/progress/training/`) y las ganancias de la mesa (`GET /api/progress/balance/`, más abajo):
  - **Tanda** = una `TrainingSession` con al menos un intento (lo que el usuario hace en un ejercicio hasta que cambia de ejercicio o de ajustes). Las sesiones sin intentos no cuentan.
  - **Running Count:** aciertos en cada velocidad. Cada tanda cuenta en la velocidad de Entrenar más cercana a su `speed_ms` (`apps/training/speeds.py`; justo en medio, la más lenta): lenta (1400 ms o más), media (950-1399) y rápida (menos de 950).
  - **True Count:** tiempo medio de respuesta de todos los intentos (no la media de las tandas).
  - **Estrategia básica:** porcentaje de aciertos.
  - **Gráficas:** las 10 últimas tandas de cada ejercicio por `started_at`, de la más antigua a la más reciente, con sus aciertos y su tiempo medio.
  - Los porcentajes llevan un decimal y el tiempo va al milisegundo; los medios se redondean alejándose del cero. Sin intentos, porcentaje y tiempo son `null`.
- **Ganancias desde la última recarga** (`apps/progress/balance.py`, `IsAuthenticated`, solo las del usuario): tampoco tienen tabla propia. Cada recarga ya es un `BalanceTransaction` `reload` y cada ronda liquidada guarda `net_result`. Cuentan las rondas liquidadas cuya primera apuesta (`bet`) tiene un id mayor que el de la última recarga: una ronda que ya estaba en juego al recargar no cuenta. Sin recargas, cuenta desde el principio. Respuesta: `since` (fecha de la recarga o `null`), `start_balance`, `hands`, `net` y `points` (por mano, en orden: `round`, `settled_at`, `net`, `cumulative` y `balance`, el saldo del último movimiento de la ronda). Importes como texto con dos decimales.
- **Borrar las estadísticas** (`POST /api/progress/reset/`, `apps/progress/reset.py`): borra los `TrainingSession` del usuario (y sus intentos), sus `Round` (con manos y decisiones), sus `GameSession` terminadas y sus `BalanceTransaction`. Se quedan `virtual_balance` y la partida abierta con sus reglas y su zapato. Con una ronda en juego no borra nada (409). Después, la serie de ganancias empieza en el saldo de ese momento (`since: null`).
- **La academia está abierta.** No hay tabla de lecciones desbloqueadas ni de rachas. Los niveles no se pueden borrar mientras tengan lecciones (`PROTECT`).
- **El contenido de la academia vive en el código.** `apps/academy/content.py` es la fuente; `python manage.py seed_academy` lo vuelca a `Level` y `Lesson` con `update_or_create` por slug y borra las lecciones y niveles que ya no estén en el contenido (idempotente, y el entrypoint de Docker lo ejecuta tras migrar). Lo que se edite a mano en la BD se sobrescribe en el siguiente arranque. Ningún otro modelo apunta a `Lesson` ni a `Level`, así que retirar contenido no toca datos de usuarios. El orden global de lecciones es (`level.number`, `order`) y admite huecos.
- **`Lesson.body`** es una lista de bloques: un texto es un párrafo y `{"type": "list", "items": [...]}` es una lista.
- **`Lesson.illustration` y `Lesson.quiz`.** `illustration` es una clave (`hilo-values`, `strategy-grid`...) que el frontend traduce a un componente en `components/academy/illustrations.tsx`; una clave desconocida no pinta nada. `quiz` es opcional y tiene la forma `{question, cards, options, answer, explanation_ok, explanation_ko}`, con `options` y `answer` como enteros (el frontend pone el signo). Se corrige en el navegador y no se guarda.
- **Borrados.** Borrar un usuario borra en cascada todo lo suyo. Borrar una ronda conserva sus movimientos de saldo con `round = NULL`.
- **Validación en la base de datos.** Rangos, opciones válidas y unicidades son restricciones `CHECK` y `UNIQUE`, no solo validaciones de formulario: la base de datos rechaza datos incoherentes vengan de donde vengan.
