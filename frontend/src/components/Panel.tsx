import type {ReactNode} from 'react';
export function Panel({children,className=''}:{children:ReactNode;className?:string}) {return <section className={'rounded-xl border border-slate-200 bg-white shadow-sm p-5 '+className}>{children}</section>}
export function PageHeading({title,description}:{title:string;description:string}) {return <div className="mb-7"><h1 className="text-2xl md:text-3xl font-semibold tracking-tight">{title}</h1><p className="mt-2 text-sm text-slate-500">{description}</p></div>}
