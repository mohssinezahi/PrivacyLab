import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';
const variants=cva('inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400 disabled:pointer-events-none disabled:opacity-50 cursor-pointer',{variants:{variant:{default:'bg-cyan-400 text-slate-950 hover:bg-cyan-300',outline:'border border-slate-700 bg-transparent hover:bg-slate-800 text-slate-200',ghost:'text-slate-400 hover:text-white hover:bg-slate-800',destructive:'bg-red-950 text-red-300 hover:bg-red-900'},size:{default:'h-9 px-4',sm:'h-8 px-3 text-xs',icon:'h-9 w-9'}},defaultVariants:{variant:'default',size:'default'}});
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>,VariantProps<typeof variants>{asChild?:boolean}
export function Button({className,variant,size,asChild=false,...props}:ButtonProps){const Comp=asChild?Slot:'button';return <Comp className={cn(variants({variant,size,className}))} {...props}/>;}
