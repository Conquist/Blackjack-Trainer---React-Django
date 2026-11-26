import type { ComponentType, SVGProps } from 'react'
import { HomeIcon, LearnIcon, PlayIcon, ProgressIcon, TrainIcon } from './icons'

export interface NavItem {
  to: string
  label: string
  Icon: ComponentType<SVGProps<SVGSVGElement>>
}

export const navItems: NavItem[] = [
  { to: '/', label: 'Inicio', Icon: HomeIcon },
  { to: '/jugar', label: 'Jugar', Icon: PlayIcon },
  { to: '/aprender', label: 'Aprender', Icon: LearnIcon },
  { to: '/entrenar', label: 'Entrenar', Icon: TrainIcon },
  { to: '/progresar', label: 'Progresar', Icon: ProgressIcon },
]
