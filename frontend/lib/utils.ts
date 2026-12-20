import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
export function cn(...inputs: ClassValue[]) {return twMerge(clsx(inputs));}
export function number(value: unknown, digits=2) {return typeof value==='number'?value.toLocaleString('fr-FR',{maximumFractionDigits:digits}):'—';}
export function date(value: string | undefined) {return value?new Date(value).toLocaleString('fr-FR'):'Aucune exécution';}
