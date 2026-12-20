import type {Metadata} from 'next';
import '@fontsource/geist/400.css';
import '@fontsource/geist/500.css';
import '@fontsource/geist/600.css';
import './globals.css';
import {ApiProvider} from '@/lib/api';
import {Shell} from '@/components/shell';
import {Toaster} from 'sonner';
export const metadata:Metadata={title:'PrivacyLab — Research Workspace',description:'Privacy-Preserving Retrieval-Augmented Generation'};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="fr"><body><ApiProvider><Shell>{children}</Shell><Toaster theme="dark" position="bottom-right" richColors/></ApiProvider></body></html>;}
