'use client';
import * as DialogPrimitive from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
export const Dialog=DialogPrimitive.Root;
export const DialogTrigger=DialogPrimitive.Trigger;
export const DialogTitle=DialogPrimitive.Title;
export const DialogDescription=DialogPrimitive.Description;
export function DialogContent({children}:{children:React.ReactNode}){return <DialogPrimitive.Portal><DialogPrimitive.Overlay className="fixed inset-0 bg-black/70 z-50"/><DialogPrimitive.Content className="fixed z-50 left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-xl border border-slate-700 bg-[#121922] p-6 w-[min(94vw,640px)] max-h-[85vh] overflow-auto shadow-2xl">{children}<DialogPrimitive.Close aria-label="Fermer" className="absolute right-4 top-4 text-slate-400 hover:text-white"><X size={18}/></DialogPrimitive.Close></DialogPrimitive.Content></DialogPrimitive.Portal>;}
