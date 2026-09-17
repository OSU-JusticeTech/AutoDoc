import { Route, Routes } from 'react-router-dom'
import DocumentList from './DocumentList'
import DocumentPage from './DocumentPage'

function App() {
  return (
    <div className="flex min-h-screen flex-col bg-gray-50 text-gray-800">
      <header className="flex items-center justify-between border-b border-gray-300 bg-white px-4 py-3">
        <h1 className="text-lg font-semibold text-gray-900">AutoDoc</h1>
        <p className="text-sm text-red-700">Login</p>
      </header>
      <Routes>
        <Route path="/" element={<DocumentList />} />
        <Route path="/documents/:id" element={<DocumentPage />} />
      </Routes>
    </div>
  )
}

export default App
