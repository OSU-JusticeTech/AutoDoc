import { useEffect } from 'react'
import { Link, Route, Routes, useLocation, useParams } from 'react-router-dom'
import DocumentList from './DocumentList'
import FormPage from './pages/FormPage'

const documents = [
  { id: '523b', name: 'Articles of Incorporation (Form 532B)', description: 'Form 532B, Initial Articles of Incorporation, is the filing used to legally create a nonprofit corporation in Ohio. It is filed with the Ohio Secretary of State and requires basic organizational information, including the nonprofit’s name, Ohio principal office location, purpose, and incorporator signature. Because the state purpose defines the purposes for which the corporation may legally operate and can affect eligibility for federal-tax exempt status, the purpose provision should be drafted carefully. The Articles may also include information about initial directors or members, membership qualifications, governance provisions, dissolution of assets, and other provisions permitted under Ohio nonprofit law.' },
  { id: 'mock', name: 'Code of Regulation/Bylaws', description: 'A Code of Regulations (often called bylaws) is the nonprofit corporation’s internal governing document. It sets the rules for how the organization will operate, including matters such as the composition and responsibilities of the board, officer roles, voting procedures, meetings, and how the governing rules may be amended. Unlike the Articles of Incorporation, it is generally kept with the organization’s internal corporate records rather than filed with the Ohio Secretary of State.' },
  { id: 'mock', name: 'IRS EIN Application (Form SS-4)', description: 'Form SS-4 is used to apply for an Employer Identification Number (EIN), a nine-digit number assigned by the IRS for federal tax filing and reporting purposes. A nonprofit corporation should generally form the organization with the state before applying for an EIN. The EIN is then used for activities such as filing required tax and information returns, opening financial accounts, hiring employees, and completing other federal tax-related obligations. If certain information later changes, including the organization’s responsible party, address, or location, the organization may need to notify the IRS using Form 8822-B.' },
  { id: 'mock', name: 'IRS Application for Recognition of Exemption (Form 1023)', description: 'Form 1023 and Form 1023-EZ are used to apply to the IRS for recognition of federal tax-exempt status under Section 501(c)(3). Organizations formed and operated exclusively for qualifying purposes, such as charitable, religious, scientific, or educational purposes, generally must file one of these forms unless an exemption applies. 501(c)(3) recognition generally exempts the organization from federal income tax and allows qualifying contributions to be tax deductible, while subjecting the organization to federal rules governing charitable organizations. Form 1023-EZ is a streamlined application available only to eligible organizations, which must complete the IRS Form 1023-EZ Eligibility Worksheet to determine whether they qualify to use it. Organizations that are not eligible to file Form 1023-EZ may file the full Form 1023. Both applicants are filed electronically.' }, 
  { id: 'mock', name: 'Ohio Attorney General Charitable Registration', description: 'Ohio charities generally must complete a one-time charitable registration with the Ohio Attorney General’s Office and then file annual reports. Registration is completed through the Attorney General’s online system and generally must occur within six months of formation and before the organization begins soliciting charitable contributions. The registration requires information about the organization’s tax-exempt status, formation, fiscal year, charitable purpose, organizational structure, and any Ohio chapters, as applicable. The organization must also upload governing documents, including its bylaws or Code of Regulations. After registration, annual reports and any required fees are generally due each year based on the organization’s fiscal year end, typically on the same schedule as its IRS Form 990 filing.' },

  // { id: 'mock', name: 'Mock Nonprofit Document', description: 'Sample document Docassemble form' },
]

function App() {
  return (
    <div className="flex min-h-screen flex-col bg-gray-50 text-gray-800">
      <Header />
      <Routes>
        <Route path="/" element={<DocumentList documents={documents} />} />
        <Route path="/documents/:id" element={<DocumentRoute />} />
      </Routes>
    </div>
  )
}

function Header() {
  const location = useLocation()
  const documentId = location.pathname.match(/^\/documents\/([^/]+)/)?.[1]
  const document = documents.find((item) => item.id === documentId)

  useEffect(() => {
    window.document.title = document ? `AutoDoc - ${document.name}` : 'AutoDoc'
  }, [document])

  return (
    <header className="flex items-center justify-between border-b border-gray-300 bg-white px-4 py-3">
      <h1 className="text-lg font-semibold text-gray-900"><Link to="/">AutoDoc</Link></h1>
      <p className="text-sm text-red-700">Brutus Buckeye</p>
    </header>
  )
}


function DocumentRoute() {
  const { id } = useParams()

  return (
    <main className="mx-auto w-full max-w-xl flex-1 p-4">
      <FormPage formId={id} />
    </main>
  )
}

export default App
