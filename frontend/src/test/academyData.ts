/**
 * Academia de prueba para el backend falso: dos niveles (1 y 4) con dos lecciones cada uno.
 * Imita la forma de los datos de Django (apps/academy): niveles con sus lecciones completas.
 */

export interface FakeQuiz {
  question: string
  cards: string[]
  options: number[]
  answer: number
  explanation_ok: string
  explanation_ko: string
}

export type FakeBlock = string | { type: 'list'; items: string[] }

export interface FakeLesson {
  slug: string
  title: string
  order: number
  reading_minutes: number
  body: FakeBlock[]
  illustration: string
  quiz: FakeQuiz | null
}

export interface FakeLevel {
  number: number
  title: string
  slug: string
  lessons: FakeLesson[]
}

export const HILO_QUIZ: FakeQuiz = {
  question: '¿Cuál es el Running Count?',
  cards: ['K', '4', '7', '2', 'A', '5'],
  options: [-1, 0, 1, 2],
  answer: 1,
  explanation_ok: 'Bien: K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1 = +1.',
  explanation_ko: 'Casi. Repasa: K y A restan, 4, 2 y 5 suman, el 7 no cuenta.',
}

export const academyFixture = (): FakeLevel[] => [
  {
    number: 1,
    title: 'Reglas del juego',
    slug: 'reglas-del-juego',
    lessons: [
      {
        slug: 'el-objetivo',
        title: 'El objetivo',
        order: 1,
        reading_minutes: 3,
        body: [
          'Ganas a la banca si terminas más cerca de 21 que ella sin pasarte.',
          'Un As y una carta de valor 10 en las dos primeras cartas es un blackjack.',
        ],
        illustration: 'objective-hands',
        quiz: null,
      },
      {
        slug: 'el-valor-de-las-cartas',
        title: 'El valor de las cartas',
        order: 2,
        reading_minutes: 3,
        body: [
          'Del 2 al 9 valen lo que marcan.',
          { type: 'list', items: ['Figuras: valen 10.', 'As: vale 1 u 11.'] },
        ],
        illustration: 'card-values',
        quiz: null,
      },
    ],
  },
  {
    number: 4,
    title: 'Conteo Hi-Lo',
    slug: 'conteo-hi-lo',
    lessons: [
      {
        slug: 'los-valores-hi-lo',
        title: 'Los valores Hi-Lo',
        order: 1,
        reading_minutes: 8,
        body: ['El Hi-Lo asigna un valor a cada carta que ves salir.', 'Una baraja completa suma 0.'],
        illustration: 'hilo-values',
        quiz: HILO_QUIZ,
      },
      {
        slug: 'el-running-count-en-la-practica',
        title: 'El Running Count en la práctica',
        order: 2,
        reading_minutes: 6,
        body: ['Ve sumando carta a carta.'],
        illustration: 'ilustracion-que-no-existe',
        quiz: null,
      },
    ],
  },
]
