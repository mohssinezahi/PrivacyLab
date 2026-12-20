'use client';
import { createContext,useContext,useState,useEffect,useCallback,useRef,ReactNode } from 'react';
import { toast } from 'sonner';
export type Row=Record<string,any>;
type Context={token:string,profile:string,setProfile:(p:string)=>Promise<void>,request:<T=any>(path:string,body?:unknown)=>Promise<T>,revision:number,refresh:()=>void};
const API=createContext<Context|null>(null);
export function ApiProvider({children}:{children:ReactNode}){
 const [token,setToken]=useState(''),[profile,setRole]=useState('student'),[revision,setRevision]=useState(0),[startupError,setStartupError]=useState('');
 const sessionVersion=useRef(0);
 const setProfile=useCallback(async(p:string)=>{
  const version=++sessionVersion.current;
  const r=await fetch('/api/sessions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({profile:p}),signal:AbortSignal.timeout(15000)});
  if(!r.ok)throw new Error('API indisponible');
  const d=await r.json();
  if(version!==sessionVersion.current)return;
  setToken(d.token);setRole(p);setStartupError('');
  try{localStorage.setItem('privacylab-profile',p)}catch{/* Storage may be disabled by the browser. */}
  setRevision(v=>v+1);
 },[]);
 useEffect(()=>{
  let saved='student';
  try{saved=localStorage.getItem('privacylab-profile')||saved}catch{}
  if(!['public','student','staff','admin'].includes(saved))saved='student';
  setProfile(saved).catch(e=>setStartupError(String(e)));
 },[setProfile]);
 const request=useCallback(async<T=any>(path:string,body?:unknown):Promise<T>=>{
  const version=sessionVersion.current;
  const r=await fetch('/api'+path,{method:body===undefined?'GET':'POST',headers:{Authorization:`Bearer ${token}`,'Content-Type':'application/json'},signal:AbortSignal.timeout(65000),...(body===undefined?{}:{body:JSON.stringify(body)})});
  const d=await r.json().catch(()=>({detail:'Connexion API interrompue'}));
  if(version!==sessionVersion.current)throw new Error('Profil modifié : réponse précédente ignorée.');
  if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:JSON.stringify(d.detail));
  return d;
 },[token]);
 if(startupError)return <div className="error-screen"><h1>Connexion au laboratoire interrompue</h1><p>{startupError}</p><button onClick={()=>location.reload()}>Réessayer</button><p>Vérifiez le service API sur le port 8000.</p></div>;
 return <API.Provider value={{token,profile,setProfile,request,revision,refresh:()=>setRevision(v=>v+1)}}>{children}</API.Provider>;
}
export function useApi(){const c=useContext(API);if(!c)throw new Error('API context missing');return c;}
export function useData<T=any>(path:string){const {token,request,revision}=useApi();const [data,setData]=useState<T|null>(null),[error,setError]=useState('');useEffect(()=>{if(!token)return;let active=true;setError('');setData(null);request<T>(path).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setError(e.message)});return()=>{active=false};},[path,token,request,revision]);return {data,error};}
export async function action<T>(fn:()=>Promise<T>,setBusy:(v:boolean)=>void){setBusy(true);try{return await fn()}catch(e){toast.error((e as Error).message);return null}finally{setBusy(false)}}
