import { Route, Routes, useLocation } from 'react-router-dom'
import SiteHeader from './components/layout/SiteHeader'
import ProjectListPage from './pages/ProjectListPage'
import ProjectPage from './pages/ProjectPage'
import ProjectQuestionnairePage from './pages/ProjectQuestionnairePage'
import ProjectFormPage from './pages/ProjectFormPage'
import NotFoundPage from './pages/NotFoundPage'

function App() {
  const location = useLocation()

  return (
    <div className="autodoc-app">
      <SiteHeader />
      {/* New routes get fresh page state, especially when switching projects. */}
      <Routes key={location.pathname}>
        <Route path="/" element={<ProjectListPage />} />
        <Route path="/projects/:projectId" element={<ProjectPage />} />
        <Route path="/projects/:projectId/questionnaire" element={<ProjectQuestionnairePage />} />
        <Route path="/projects/:projectId/forms/:formId" element={<ProjectFormPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </div>
  )
}

export default App
