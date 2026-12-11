import { Toaster } from 'react-hot-toast'
import EditorPage from './pages/EditorPage'

export default function App() {
  return (
    <>
      <EditorPage />
      <Toaster
        position="top-right"
        toastOptions={{ style: { background: '#27272a', color: '#f4f4f5', border: '1px solid #3f3f46' } }}
      />
    </>
  )
}
