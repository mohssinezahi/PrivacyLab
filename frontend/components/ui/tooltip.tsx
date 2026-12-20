'use client';
import * as Primitive from '@radix-ui/react-tooltip';
export function Tip({label,children}:{label:string,children:React.ReactNode}){return <Primitive.Provider delayDuration={150}><Primitive.Root><Primitive.Trigger asChild>{children}</Primitive.Trigger><Primitive.Portal><Primitive.Content sideOffset={7} className="z-50 max-w-64 rounded-md bg-slate-700 px-3 py-2 text-xs text-white shadow-xl">{label}<Primitive.Arrow className="fill-slate-700"/></Primitive.Content></Primitive.Portal></Primitive.Root></Primitive.Provider>;}
