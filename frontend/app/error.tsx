'use client';
export default function ErrorPage({reset}:{reset:()=>void}){return <div className="empty"><h2>Cette vue n’a pas pu être chargée.</h2><button onClick={reset}>Réessayer</button></div>;}
