import {Route,Routes,Navigate} from 'react-router-dom';
import {Layout} from './components/Layout';
import {Overview} from './pages/Overview';
import {Chat} from './pages/Chat';
import {Documents} from './pages/Documents';
import {Sources} from './pages/Sources';
export default function App(){return <Routes><Route element={<Layout/>}><Route index element={<Overview/>}/><Route path="chat" element={<Chat/>}/><Route path="documents" element={<Documents/>}/><Route path="sources" element={<Sources/>}/><Route path="*" element={<Navigate to="/" replace/>}/></Route></Routes>}
