import {notFound} from 'next/navigation';
import {Dashboard} from '@/components/dashboard';
export default async function Page({params}:{params:Promise<{section:string}>}){const {section}=await params;if(!['playground','attacks','privacy','access','comparison','results','methodology'].includes(section))notFound();return <Dashboard section={section}/>;}
