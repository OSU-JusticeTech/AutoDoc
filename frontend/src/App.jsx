import { useEffect } from 'react'
import { Link, Route, Routes, useLocation, useParams } from 'react-router-dom'
import DocumentList from './DocumentList'
import FormPage from './pages/FormPage'

const documents = [
  { id: '532b-v1', name: 'Articles of Incorporation (Form 532B)', description: 'Form 532B, Initial Articles of Incorporation, is the filing used to legally create a nonprofit corporation in Ohio. It is filed with the Ohio Secretary of State and requires basic organizational information, including the nonprofit’s name, Ohio principal office location, purpose, and incorporator signature. Because the state purpose defines the purposes for which the corporation may legally operate and can affect eligibility for federal-tax exempt status, the purpose provision should be drafted carefully. The Articles may also include information about initial directors or members, membership qualifications, governance provisions, dissolution of assets, and other provisions permitted under Ohio nonprofit law.' },
  { id: 'mock-v1', name: 'Code of Regulation/Bylaws', description: 'A Code of Regulations (often called bylaws) is the nonprofit corporation’s internal governing document. It sets the rules for how the organization will operate, including matters such as the composition and responsibilities of the board, officer roles, voting procedures, meetings, and how the governing rules may be amended. Unlike the Articles of Incorporation, it is generally kept with the organization’s internal corporate records rather than filed with the Ohio Secretary of State.' },
  { id: 'mock-v1', name: 'IRS EIN Application (Form SS-4)', description: 'Form SS-4 is used to apply for an Employer Identification Number (EIN), a nine-digit number assigned by the IRS for federal tax filing and reporting purposes. A nonprofit corporation should generally form the organization with the state before applying for an EIN. The EIN is then used for activities such as filing required tax and information returns, opening financial accounts, hiring employees, and completing other federal tax-related obligations. If certain information later changes, including the organization’s responsible party, address, or location, the organization may need to notify the IRS using Form 8822-B.' },
  { id: 'mock-v1', name: 'IRS Application for Recognition of Exemption (Form 1023)', description: 'Form 1023 and Form 1023-EZ are used to apply to the IRS for recognition of federal tax-exempt status under Section 501(c)(3). Organizations formed and operated exclusively for qualifying purposes, such as charitable, religious, scientific, or educational purposes, generally must file one of these forms unless an exemption applies. 501(c)(3) recognition generally exempts the organization from federal income tax and allows qualifying contributions to be tax deductible, while subjecting the organization to federal rules governing charitable organizations. Form 1023-EZ is a streamlined application available only to eligible organizations, which must complete the IRS Form 1023-EZ Eligibility Worksheet to determine whether they qualify to use it. Organizations that are not eligible to file Form 1023-EZ may file the full Form 1023. Both applicants are filed electronically.' }, 
  { id: 'mock-v1', name: 'Ohio Attorney General Charitable Registration', description: 'Ohio charities generally must complete a one-time charitable registration with the Ohio Attorney General’s Office and then file annual reports. Registration is completed through the Attorney General’s online system and generally must occur within six months of formation and before the organization begins soliciting charitable contributions. The registration requires information about the organization’s tax-exempt status, formation, fiscal year, charitable purpose, organizational structure, and any Ohio chapters, as applicable. The organization must also upload governing documents, including its bylaws or Code of Regulations. After registration, annual reports and any required fees are generally due each year based on the organization’s fiscal year end, typically on the same schedule as its IRS Form 990 filing.' },
]

function App() {
  return (
    <div className="autodoc-app">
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
    <header>
      <a className="autodoc-skip-link" href="#main-content">
        Skip to main content
      </a>

      <nav id="osu-navbar" className="bux-osu-navbar bux-osu-nav" aria-label="Ohio State links">
        <div className="bux-osu-nav__overlay"></div>
        <div className="bux-osu-nav__wrapper">
          <div className="bux-container">
            <a className="bux-osu-nav__osu-logo-link" href="https://osu.edu" rel="noopener noreferrer">
              <span className="bux-osu-nav__logos">
                <figure className="bux-image logo-light">
                  <img
                    src="https://bux.osu.edu/images/osu-logos/navbar/osu-navbar.svg"
                    alt="The Ohio State University Homepage"
                    height="50"
                  />
                </figure>
                <figure className="bux-image logo-dark">
                  <img
                    src="https://bux.osu.edu/images/osu-logos/navbar/osu-navbar-white.svg"
                    alt=""
                    height="50"
                  />
                </figure>
              </span>
            </a>
            <div id="osu-navlinks-block">
              <button type="button" id="osu-nav-trigger" aria-controls="osu-navlinks" aria-expanded="false">
                <span className="visually-hidden">Show Links</span>
              </button>
              <ul id="osu-navlinks" aria-labelledby="osu-nav-trigger" className="bux-osu-nav__links">
                <li className="bux-osu-nav__link">
                  <a className="bux-base__link" href="https://maps.osu.edu" rel="noopener noreferrer">
                    <span className="bux-base__link__text">Map</span>
                  </a>
                </li>
                <li className="bux-osu-nav__link">
                  <a className="bux-base__link" href="https://buckeyelink.osu.edu" rel="noopener noreferrer">
                    <span className="bux-base__link__text">Buckeye Link</span>
                  </a>
                </li>
                <li className="bux-osu-nav__link">
                  <a className="bux-base__link" href="https://email.osu.edu" rel="noopener noreferrer">
                    <span className="bux-base__link__text">Webmail</span>
                  </a>
                </li>
                <li className="bux-osu-nav__link">
                  <a className="bux-base__link" href="https://www.osu.edu/search" rel="noopener noreferrer">
                    <span className="bux-base__link__text">Search Ohio State</span>
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </nav>

      <div id="masthead" className="bux-header">
        <div className="bux-container bux-grid">
          <div className="bux-header__col bux-header__col--left bux-grid__cell bux-grid__cell--12 bux-grid__cell--8@md bux-grid__cell--9@xl">
            <div className="bux-header__site-name-container">
              <div className="bux-header__site-name">
                <Link className="bux-header__site-name__link" to="/">
                  <span className="bux-header__site-name__link__text">AutoDoc</span>
                </Link>
                <div className="bux-header__site-name-slogan">Nonprofit document assistant</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}

function DocumentRoute() {
  const { id } = useParams()

  return (
    <main id="main-content" className="autodoc-main autodoc-main--form bux-container">
      <FormPage key={id} formId={id} />
    </main>
  )
}

export default App
